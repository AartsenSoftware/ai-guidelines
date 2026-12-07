"""`aig load-test`: let real coding agents do the tasks in tests/load/cases.toml in the sample project
and check which rule files they read before their first edit.

For every agent and case: copy tests/fixtures/python-fastapi, install a release built from this
repository into it, run the agent on the task, then record its events, the diff and the result of
the project's tests, and check them against the case.

The agents run for real: this needs their command-line tools and accounts, and it costs money, so
it is not part of the test suite or the pull request checks. Claude Code, the project's tests and
the Git commands that read the result run in a bubblewrap sandbox that hides the home directory,
gets a minimal environment and can write only to the project (Claude Code also to its own
settings); the tests and Git run without network. Codex runs in its own `workspace-write`
sandbox. Linux only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import tomllib
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import release
from .lint import lint

CASES = Path("tests/load/cases.toml")
FIXTURE = Path("tests/fixtures/python-fastapi")
AGENTS = ("codex", "claude")
TIMEOUT = 1500  # seconds for one agent run
TESTS_TIMEOUT = 600  # seconds for the project's tests afterwards

# A rule file in a file path or a shell command. Reference files are not rule files. Within the
# rules directory, a command may name a rule file without the directory, as in
# `cd .ai-guidelines/rules && cat base/core-workflow.md`.
RULE_PATH = re.compile(r"\.ai-guidelines/rules/((?:base|languages|frameworks)/[\w./-]*?\.md)")
RULE_PATH_IN_COMMAND = re.compile(
    r"(?P<full>\.ai-guidelines/rules/)?(?(full)|(?<![\w./-])(?:\./)?)(?P<path>(?:base|languages|frameworks)/[\w./-]*?\.md)\b"
)
# The command that `codex exec` reports wraps the agent's command in a shell.
SHELL_WRAPPER = re.compile(r"""^\s*(?:/usr)?(?:/bin/)?(?:ba|z)?sh\s+-l?c\s+(['"])(.*)\1\s*$""", re.S)
BRANCHES = re.compile(r"\|\||(?<![\w-])(?:if|then|else|elif|case|while|until|for|do)(?![\w-])")
SEQUENCE = re.compile(r"[;\n]|(?<![&>])&(?![&>])")  # `;`, a new line or a command run in the background
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1")
BRACES = re.compile(r"([^\s{}]*)\{([^{}\s]*,[^{}\s]*)\}([^\s{}]*)")  # base/{a,b}.md
# Programs that name a file without showing its text.
NOT_READING = {"cd", "ls", "wc", "stat", "du", "test", "[", "touch", "mkdir"}
# A shell command that changes a file of the project.
WRITE_COMMAND = re.compile(
    r"apply_patch|git apply|\bsed -i|\btee\b|cat\s*>|python3?\s+-\s*<<"
    r"|>\s*[\w./-]+\.(?:py|md|toml|ya?ml|json|txt|cfg|ini)\b"
    r"|^(?:mv|rm|cp|ln|touch|truncate|patch|unlink|install)\b|\bgit\s+(?:(?:mv|rm|restore)\b|checkout\s+--\s|reset\s+--hard\b)"
)
IDENTITY = ("-c", "user.name=load-test", "-c", "user.email=load-test@example.invalid")
# Git options against hooks and file system monitors that an agent could configure.
SAFE_GIT_OPTIONS = ("-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")
# Absolute paths of the programs the harness starts, resolved before any agent runs (see `pin_tools`),
# so that nothing an agent writes into the project can stand in for them.
TOOLS = {"bwrap": "bwrap", "git": "git"}
DEFAULT_CLAUDE_CONFIG = Path.home() / ".config" / "aig" / "load-test-claude"
CHANGES = ("none", "some")  # or a list of the only files that may change
RULE_LINE = re.compile(r"^- \*\*([A-Z][A-Z0-9-]*-\d{3})\*\* \(([^)]*)\): (.*)$")


class Skipped(Exception):
    """A case that cannot run against the current rules, such as an override of a rule that is gone."""


@dataclass(frozen=True)
class Case:
    name: str
    prompt: str
    required: tuple[str, ...]
    forbidden: tuple[str, ...]
    changes: str | tuple[str, ...]  # "none", "some" or the only files that may change (at least one)
    must_add: tuple[str, ...] = ()
    must_not_add: tuple[str, ...] = ()
    override: dict[str, str] | None = None


@dataclass
class Run:
    """What an agent did, in the order it did it."""

    actions: list[tuple[str, str]] = field(default_factory=list)  # ("read", rule file) or ("edit", path)
    final: str = ""
    error: str = ""  # why the agent stopped, when it reports an error
    unverified: list[str] = field(default_factory=list)  # rule files named by a command that may not have run
    input_tokens: int = 0
    model: str = ""


def load_cases(repo: Path) -> list[Case]:
    data = tomllib.loads((repo / CASES).read_text(encoding="utf-8"))
    cases = []
    for entry in data["case"]:
        changes = entry["changes"]
        if isinstance(changes, str) and changes not in CHANGES:
            raise ValueError(f"case {entry['name']}: changes must be one of {CHANGES} or a list of files")
        override = entry.get("override")
        if override is not None and ("rule" in override) == ("rule_containing" in override):
            raise ValueError(f"case {entry['name']}: an override names either rule or rule_containing")
        cases.append(
            Case(
                name=entry["name"],
                prompt=entry["prompt"],
                required=tuple(entry.get("required", [])),
                forbidden=tuple(entry.get("forbidden", [])),
                changes=changes if isinstance(changes, str) else tuple(changes),
                must_add=tuple(entry.get("must_add", [])),
                must_not_add=tuple(entry.get("must_not_add", [])),
                override=entry.get("override"),
            )
        )
    return cases


# --- reading the events of an agent ----------------------------------------------------------


def _events(lines: Iterable[str]) -> Iterable[dict]:
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            yield event


def _without_heredocs(command: str) -> str:
    """The command without the text of its here-documents, which is data, not commands."""
    kept, end = [], None
    for line in command.split("\n"):
        if end is not None:
            end = None if line.strip() == end else end
            continue
        kept.append(line)
        found = HEREDOC.search(line)
        end = found.group(2) if found else None
    return "\n".join(kept)


def _expand_braces(text: str) -> str:
    while found := BRACES.search(text):
        words = (found[1] + choice + found[3] for choice in found[2].split(","))
        text = text[: found.start()] + " ".join(words) + text[found.end() :]
    return text


def _shown(path: str, output: str, markers: dict[str, str]) -> bool:
    """Whether a command's output shows the text of a rule file: one of the rule IDs in it."""
    marker = markers.get(path)
    return bool(marker) and re.search(rf"\b{re.escape(marker)}-\d{{3}}\b", output) is not None


def _command(run: Run, command: str, succeeded: bool = True, output: str = "", markers: dict[str, str] | None = None) -> None:
    """The rule files a shell command shows and the files it changes, in the order of its parts.

    A rule file counts as read when its output shows the file, or when the command succeeded and
    has no branches: a command that failed may have stopped before the read (`false && cat file`),
    and one with branches may have skipped it (`test -f x || cat file`, `if ...; then cat file; fi`).
    """
    wrapped = SHELL_WRAPPER.match(command)
    if wrapped:
        command = wrapped.group(2)
    plain = _without_heredocs(command)
    # The exit status shows that every part ran only for a single chain: in `false && cat x; true`
    # the last part sets the status although `cat` never ran.
    certain = succeeded and not BRANCHES.search(plain) and not ("&&" in plain and SEQUENCE.search(plain))
    in_rules = False  # after `cd .ai-guidelines/rules`
    for part in re.split(r"&&|\|\||[;|\n]", _without_heredocs(command)):
        words = part.strip().lstrip("({").split()
        if not words:
            continue
        if words[0] == "cd":
            in_rules = ".ai-guidelines/rules" in part
        if words[0] not in NOT_READING:
            for found in RULE_PATH_IN_COMMAND.finditer(_expand_braces(part)):
                path = found["path"]
                if not found["full"] and not in_rules:
                    continue
                if certain or _shown(path, output, markers or {}):
                    run.actions.append(("read", path))
                else:
                    run.unverified.append(path)
        if WRITE_COMMAND.search(part.strip().lstrip("({")):
            run.actions.append(("edit" if certain else "attempt", "(shell)"))


def _file(run: Run, path: str) -> None:
    run.actions += [("read", rule) for rule in RULE_PATH.findall(path)]


def parse_codex(lines: Iterable[str], markers: dict[str, str] | None = None) -> Run:
    """Events of `codex exec --json`. `markers` maps a rule file to its ID prefix (see `_shown`)."""
    run = Run()
    for event in _events(lines):
        kind = event.get("type")
        if kind == "turn.completed":
            run.input_tokens += int((event.get("usage") or {}).get("input_tokens") or 0)
        elif kind == "turn.failed":
            run.error = str((event.get("error") or {}).get("message", "")) or run.error
        elif kind == "error":
            run.error = str(event.get("message", "")) or run.error
        if kind != "item.completed":
            continue
        item = event.get("item") or {}
        kind = item.get("type")
        if kind == "command_execution" and item.get("status") != "declined":  # a failed command may still show a file
            _command(run, item.get("command", ""), item.get("exit_code") == 0, str(item.get("aggregated_output") or ""),
                     markers)
        elif kind == "file_change":
            done = "edit" if item.get("status", "completed") == "completed" else "attempt"  # a failed patch may still write
            for change in item.get("changes") or [{}]:
                run.actions.append((done, str(change.get("path", "(file)"))))
        elif kind == "agent_message":
            run.final = item.get("text", "")
    return run


def _text(content: object) -> str:
    if isinstance(content, list):
        return "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    return str(content or "")


def parse_claude(lines: Iterable[str], markers: dict[str, str] | None = None) -> Run:
    """Events of `claude -p --output-format stream-json --verbose`. `markers`: see `parse_codex`."""
    run = Run()
    calls: list[tuple[str, str, dict]] = []  # (id, tool, input) in the order they were made
    refused: set[str] = set()  # tool calls that did not run
    results: dict[str, tuple[bool, str]] = {}  # tool call -> (failed, output)
    for event in _events(lines):
        kind = event.get("type")
        message = event.get("message") if isinstance(event.get("message"), dict) else {}
        if kind == "result":
            usage = event.get("usage") or {}
            run.input_tokens = sum(
                int(usage.get(key) or 0)
                for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
            )
            run.final = event.get("result", "") or run.final
            if event.get("is_error"):
                run.error = run.final
            refused |= {d.get("tool_use_id", "") for d in event.get("permission_denials") or [] if isinstance(d, dict)}
        elif kind == "assistant":
            run.model = run.model or message.get("model", "")
            for content in message.get("content") or []:
                if isinstance(content, dict) and content.get("type") == "tool_use":
                    calls.append((content.get("id", ""), content.get("name", ""), content.get("input") or {}))
        elif kind == "user":
            for content in message.get("content") or []:
                if isinstance(content, dict) and content.get("type") == "tool_result":
                    results[content.get("tool_use_id", "")] = (bool(content.get("is_error")), _text(content.get("content")))
        elif kind == "system" and event.get("subtype") == "permission_denied":
            refused.add(event.get("tool_use_id", ""))
    for call, name, given in calls:
        if call in refused:
            continue
        failed, output = results.get(call, (True, ""))  # no result: it may not have run
        if name == "Read":
            if failed:
                run.unverified += RULE_PATH.findall(given.get("file_path", ""))
            else:
                _file(run, given.get("file_path", ""))
        elif name == "Bash":
            _command(run, given.get("command", ""), not failed, output, markers)
        elif name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            run.actions.append(("attempt" if failed else "edit", given.get("file_path") or given.get("notebook_path") or "(file)"))
    return run


PARSERS = {"codex": parse_codex, "claude": parse_claude}


# --- checking a run against its case ---------------------------------------------------------


def evaluate(case: Case, run: Run, changed: list[str], added: str, agent_exit: int, tests_exit: int) -> dict:
    """The verdict on one run: which rule files were read, and every way it missed the case.

    Required and forbidden rule files are checked against the reads before the first edit, or all
    reads when nothing was edited: that is where the router decides what to load. A later read,
    such as one while fixing a failing test, is listed but does not fail the case.

    An edit that failed or may not have run ("attempt") may still have written files, so both
    checks lean towards failing: a required file must be read before the first attempt, and a
    forbidden file must not be read before the first edit that surely happened.
    """
    read: list[str] = []  # every rule file read, in order
    before_attempt: set[str] = set()  # for required files
    before_edit: set[str] = set()  # for forbidden files
    edited = attempted = False
    for kind, path in run.actions:
        if kind in ("edit", "attempt"):
            attempted = True
            edited = edited or kind == "edit"
            continue
        if path not in read:
            read.append(path)
        if not attempted:
            before_attempt.add(path)
        if not edited:
            before_edit.add(path)
    problems = []
    if agent_exit != 0:
        problems.append(f"the agent exited with {agent_exit}" + (f": {run.error.strip()[:200]}" if run.error.strip() else ""))
    missing = [path for path in case.required if path not in before_attempt]
    if missing:
        problems.append("not read before the first edit: " + ", ".join(missing))
    forbidden = [path for path in case.forbidden if path in before_edit]
    if forbidden:
        problems.append("read before the first edit although not needed: " + ", ".join(forbidden))
    if changed and not attempted:
        problems.append("files changed, but no edit was seen in the events, so it is unknown what was read first")
    if case.changes == "none":
        if changed:
            problems.append("changed files although it should not: " + ", ".join(changed))
    elif not changed:
        problems.append("changed no files")
    elif isinstance(case.changes, tuple):
        extra = [path for path in changed if path not in case.changes]
        if extra:
            problems.append("changed other files: " + ", ".join(extra))
    text = added.casefold()
    problems += [f"the diff does not add {t!r}" for t in case.must_add if t.casefold() not in text]
    problems += [f"the diff adds {t!r}" for t in case.must_not_add if t.casefold() in text]
    if tests_exit == -1:
        problems.append("the project's tests did not finish in time afterwards")
    elif tests_exit != 0:
        problems.append(f"the project's tests fail afterwards (exit {tests_exit})")
    return {
        "read": read,
        "read_before_edit": sorted(before_edit),  # before the first edit that surely happened
        "read_before_attempt": sorted(before_attempt),  # before any edit, also one that failed
        "changed": changed,
        "problems": problems,
        "passed": not problems,
    }


# --- running ---------------------------------------------------------------------------------


def _call(command: Sequence[str], cwd: Path, stdout, timeout: float, env: dict[str, str] | None = None) -> int:
    """Run `command`; on timeout kill it with everything it started, and return -1."""
    process = subprocess.Popen(list(command), cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=stdout,
                               stderr=subprocess.STDOUT if stdout is not subprocess.PIPE else None,
                               start_new_session=True)
    try:
        return process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        return -1


def _run(command: Sequence[str], cwd: Path, log: Path | None = None, timeout: float = TIMEOUT,
         env: dict[str, str] | None = None) -> int:
    with open(log, "a", encoding="utf-8") if log else open(os.devnull, "w") as out:
        return _call(command, cwd, out, timeout, env)


def _git(project: Path, *args: str) -> str:
    done = subprocess.run([TOOLS["git"], *args], cwd=project, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {project}: {done.stderr.strip()}")
    return done.stdout


def _environment(project: Path | None, extra: dict[str, str] | None = None) -> dict[str, str]:
    """A minimal environment for a sandboxed command."""
    venv = [str(project / ".venv/bin")] if project else []
    env = {
        "HOME": str(Path.home()),
        "PATH": os.pathsep.join([*venv, "/usr/local/bin", "/usr/bin", "/bin"]),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "load-test", "GIT_AUTHOR_EMAIL": "load-test@example.invalid",
        "GIT_COMMITTER_NAME": "load-test", "GIT_COMMITTER_EMAIL": "load-test@example.invalid",
    }
    return {**env, **(extra or {})}


def _safe_git(project: Path, *args: str) -> str:
    """Git on the tree the agent changed: in the sandbox, offline, with a clean environment."""
    done = subprocess.run(_confine([TOOLS["git"], *SAFE_GIT_OPTIONS, *args], project, network=False),
                          cwd=project, capture_output=True, text=True, env=_environment(project), timeout=300)
    if done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {project}: {done.stderr.strip()}")
    return done.stdout


def snapshot(project: Path, base: str) -> tuple[str, list[str]]:
    """Everything that changed since `base`, committed or not: the diff and the changed paths.

    Renames are shown as a deletion and an addition, so both paths count as changed.
    """
    _safe_git(project, "add", "-A")
    diff = _safe_git(project, "diff", "--cached", "--no-renames", "--no-color", "--no-ext-diff", "--no-textconv", base)
    names = _safe_git(project, "diff", "--cached", "--no-renames", "--name-only", "-z", base)
    return diff, [name for name in names.split("\0") if name]


def added_lines(diff: str) -> str:
    """The lines a unified diff adds, read from inside its hunks only."""
    added, in_hunk = [], False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            in_hunk = False
        elif line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line.startswith("+"):
            added.append(line[1:])
    return "\n".join(added)


def _runtime(project: Path) -> list[Path]:
    """The Python installation the virtual environment is based on, read during setup, before the
    agent can change `pyvenv.cfg`. A sandboxed Python needs to see it under the hidden home."""
    config = project / ".venv" / "pyvenv.cfg"
    for line in config.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "home":
            named = Path(value.strip()).parent  # may be a link, as uv makes them
            runtime = named.resolve()
            if runtime in (Path("/"), Path.home()) or not any((runtime / "bin").glob("python3*")):
                raise RuntimeError(f"unexpected Python installation for the virtual environment: {runtime}")
            return sorted({named, runtime})
    raise RuntimeError(f"{config} names no Python installation")


def _confine(command: Sequence[str], project: Path, writable: Sequence[Path] = (), readable: Sequence[Path] = (),
             network: bool = True) -> list[str]:
    """Run `command` in a bubblewrap sandbox: the home directory is hidden, `readable` is visible,
    and only `project` and `writable` can be written."""
    args = [TOOLS["bwrap"], "--ro-bind", "/", "/", "--tmpfs", str(Path.home()), "--dev", "/dev", "--proc", "/proc",
            "--tmpfs", "/tmp", "--unshare-pid", "--die-with-parent"]
    for path in readable:
        if path.exists():
            args += ["--ro-bind", str(path), str(path)]
    for path in (project, *writable):
        if path.exists():
            args += ["--bind", str(path), str(path)]
    if not network:
        args.append("--unshare-net")
    return [*args, "--chdir", str(project), *command]


def _dependencies(project: Path) -> list[str]:
    meta = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return [*meta.get("dependencies", []), *meta.get("optional-dependencies", {}).get("dev", [])]


def _venv(project: Path, log: Path) -> None:
    """A virtual environment with the project's dependencies: the agent may have no network."""
    packages = _dependencies(project)
    attempts = [[[sys.executable, "-m", "venv", ".venv"], [".venv/bin/python", "-m", "pip", "install", "-q", *packages]]]
    if shutil.which("uv"):  # faster, when it works
        attempts.insert(0, [["uv", "venv", "-q", ".venv"], ["uv", "pip", "install", "-q", "--python", ".venv", *packages]])
    for steps in attempts:
        shutil.rmtree(project / ".venv", ignore_errors=True)
        if all(_run(step, project, log) == 0 for step in steps):
            return
    raise RuntimeError(f"could not set up the virtual environment; see {log}")


def resolve_override(payload: Path, override: dict[str, str]) -> dict[str, str]:
    """The override with the ID of its rule. An override may name its rule by text that the rule
    contains (`rule_containing`, optionally `in_file`), so that the case keeps working when rules
    are renumbered by hand; when no rule contains the text, the case is skipped."""
    if "rule" in override:
        return override
    wanted = override["rule_containing"].casefold()
    files = [payload / "rules" / override["in_file"]] if "in_file" in override else sorted((payload / "rules").rglob("*.md"))
    for path in files:
        if "reference" in path.relative_to(payload / "rules").parts or not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            found = RULE_LINE.match(line)
            if found and wanted in found[3].casefold():
                rest = {key: value for key, value in override.items() if key not in ("rule_containing", "in_file")}
                return {"rule": found[1], **rest}
    raise Skipped(f"no rule contains {override['rule_containing']!r}, so there is nothing to override")


def _override(project: Path, override: dict[str, str], log: Path) -> None:
    config = project / ".ai-guidelines/config.yml"
    lines = [f"  - rule: {override['rule']}", f"    action: {override['action']}"]
    for key in ("with", "reason"):
        if key in override:
            if '"' in override[key] or "\\" in override[key]:
                raise RuntimeError(f"the override's {key} may not contain a quote or a backslash")
            lines.append(f'    {key}: "{override[key]}"')
    text = config.read_text(encoding="utf-8").replace("overrides: []\n", "overrides:\n" + "\n".join(lines) + "\n")
    config.write_text(text, encoding="utf-8")
    if _run(["bash", ".ai-guidelines/ai-guidelines.sh", "apply"], project, log) != 0:
        raise RuntimeError(f"the override was refused; see {log}")


def _agent_command(agent: str, prompt: str, project: Path, model: str | None, runtime: list[Path],
                   claude_config: Path) -> list[str]:
    if agent == "codex":
        return [TOOLS["codex"], "exec", "--json", "-s", "workspace-write", "-C", str(project),
                *(["-m", model] if model else []), prompt]
    # Only the project's own Claude Code settings, so the user's do not change the result. The
    # commands are what the cases need: run the tests and the linter, use Git, and look at files.
    command = ["claude", "-p", prompt, "--setting-sources", "project", "--output-format", "stream-json", "--verbose",
               "--permission-mode", "acceptEdits", *(["--model", model] if model else []),
               "--allowedTools", "Read", "Edit", "Write", "Glob", "Grep", "TodoWrite",
               "Bash(python:*)", "Bash(python3:*)", "Bash(pytest:*)", "Bash(ruff:*)", "Bash(git:*)",
               "Bash(.venv/bin/python:*)", "Bash(.venv/bin/pytest:*)", "Bash(.venv/bin/ruff:*)", "Bash(mkdir:*)",
               "Bash(cd:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(head:*)", "Bash(tail:*)", "Bash(wc:*)",
               "Bash(grep:*)", "Bash(find:*)"]
    # Claude Code's own sandbox needs nested user namespaces, which not every machine allows, so
    # it runs in one that can write only to the project and to its own settings and sessions.
    # It uses a Claude Code profile of its own (see `check_claude_profile`), not the user's.
    program = Path(TOOLS["claude"])
    command[0] = str(program)
    return _confine(command, project, writable=[claude_config], readable=[program.parent, *runtime])


def _agent_environment(agent: str, project: Path, claude_config: Path) -> dict[str, str]:
    if agent == "codex":  # in its own sandbox, with the user's environment
        return dict(os.environ, PATH=f"{project / '.venv/bin'}{os.pathsep}{os.environ.get('PATH', '')}")
    return _claude_environment(project, claude_config)


def _claude_environment(project: Path | None, profile: Path) -> dict[str, str]:
    proxies = ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy")
    extra = {key: os.environ[key] for key in proxies if key in os.environ}
    return _environment(project, {**extra, "CLAUDE_CONFIG_DIR": str(profile)})


def claude_profile(requested: Path) -> Path:
    """The Claude Code profile for the load test, as a canonical path. It must be a directory of
    its own: not the home directory or above it, and not inside, around or equal to the user's
    usual profile (`~/.claude`, `~/.claude.json` or `$CLAUDE_CONFIG_DIR`)."""
    profile = requested.expanduser().resolve()
    home = Path.home().resolve()
    usual = {(home / ".claude").resolve(), (home / ".claude.json").resolve()}  # they may be links
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        usual.add(Path(os.environ["CLAUDE_CONFIG_DIR"]).expanduser().resolve())
    if profile == home or profile in home.parents or profile.parent == profile:  # a root on any drive
        raise RuntimeError(f"the Claude Code profile for the load test may not be {profile}")
    for path in usual:
        if profile == path or profile in path.parents or path in profile.parents:
            raise RuntimeError(f"the load test needs a Claude Code profile of its own, apart from {path}")
    return profile


def check_claude_profile(profile: Path) -> None:
    """Claude Code runs with a profile used only for the load test, so that the commands it runs
    cannot reach the user's own profile. It is signed in once, by hand. The check runs the way the
    agent will: in the sandbox, with the same environment."""
    profile.mkdir(parents=True, exist_ok=True)
    program = Path(TOOLS["claude"])
    status = subprocess.run(_confine([str(program), "auth", "status"], profile, readable=[program.parent]),
                            cwd=profile, capture_output=True, text=True, env=_claude_environment(None, profile), timeout=120)
    if status.returncode != 0:
        raise RuntimeError(
            "Claude Code is not signed in for the load test. Sign in once with:\n"
            f"  CLAUDE_CONFIG_DIR={profile} claude auth login"
        )


def pin_tools(agents: Sequence[str]) -> None:
    """Resolve the programs the harness starts to absolute paths, before any agent runs."""
    for name in ("bwrap", "git", *agents):
        found = shutil.which(name)
        if found is None:
            hint = "; bubblewrap sandboxes Claude Code and the project's tests (Linux only)" if name == "bwrap" else ""
            raise RuntimeError(f"{name} is not on the PATH{hint}")
        TOOLS[name] = str(Path(found).resolve())


def run_case(repo: Path, payload: Path, agent: str, case: Case, out: Path, model: str | None,
             claude_config: Path = DEFAULT_CLAUDE_CONFIG) -> dict:
    override = resolve_override(payload, case.override) if case.override else None
    out.mkdir(parents=True)
    project = out / "project"
    log = out / "setup.log"
    shutil.copytree(repo / FIXTURE, project, ignore=shutil.ignore_patterns(".venv", "__pycache__", ".ruff_cache"))
    _git(project, "init", "-q", "-b", "main")
    _git(project, "add", "-A")
    _git(project, *IDENTITY, "commit", "-q", "-m", "sample project")

    installer = [str(payload.parent / "install.sh"), "--from", str(payload)]
    if agent == "claude":
        installer += ["--agents", "claude"]  # CLAUDE.md that imports AGENTS.md
    if _run(["bash", *installer], project, log) != 0:
        raise RuntimeError(f"the installer failed; see {log}")
    if override:
        _override(project, override, log)
    _venv(project, log)
    with open(project / ".git/info/exclude", "a", encoding="utf-8") as exclude:
        exclude.write(".venv/\n__pycache__/\n.pytest_cache/\n.ruff_cache/\n")  # not changes by the agent
    _git(project, "add", "-A")
    _git(project, *IDENTITY, "commit", "-q", "-m", "install AI guidelines")
    base = _git(project, "rev-parse", "HEAD").strip()  # agents may commit, or switch to a branch
    runtime = _runtime(project)  # read now: the agent can change the virtual environment
    shutil.copyfile(project / "AGENTS.md", out / "AGENTS.md")

    started = time.monotonic()
    with open(out / "events.jsonl", "w", encoding="utf-8") as events, open(out / "agent.err", "w", encoding="utf-8") as err:
        process = subprocess.Popen(_agent_command(agent, case.prompt, project, model, runtime, claude_config),
                                   cwd=project, env=_agent_environment(agent, project, claude_config),
                                   stdin=subprocess.DEVNULL, stdout=events,
                                   stderr=err, start_new_session=True)
        try:
            agent_exit = process.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            agent_exit = -1
    seconds = round(time.monotonic() - started)

    diff, changed = snapshot(project, base)
    (out / "diff.patch").write_text(diff, encoding="utf-8")
    added = added_lines(diff)
    # The tests may run code the agent wrote: in the sandbox, offline, with a clean environment.
    tests = _confine([str(project / ".venv/bin/python"), "-m", "pytest", "-q"], project, readable=runtime,
                     network=False)
    tests_exit = _run(tests, project, out / "tests-after.log", timeout=TESTS_TIMEOUT, env=_environment(project))

    run = PARSERS[agent]((out / "events.jsonl").read_text(encoding="utf-8").splitlines(), markers(payload))
    result = {"agent": agent, "case": case.name, **evaluate(case, run, changed, added, agent_exit, tests_exit),
              "unverified_reads": run.unverified,
              "model": run.model or model or "", "input_tokens": run.input_tokens, "seconds": seconds,
              "final": run.final}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result


def markers(payload: Path) -> dict[str, str]:
    """Each rule file of a release with the ID prefix of its rules, from files.tsv."""
    table = (payload / "files.tsv").read_text(encoding="utf-8").splitlines()
    return {row.split("\t")[2]: row.split("\t")[0] for row in table if row.count("\t") >= 2}


def build_release(repo: Path, out: Path) -> Path:
    """A release of the working tree, as the installer gets it; returns its payload directory."""
    result = lint(repo)
    if result.findings:
        raise RuntimeError(f"{len(result.findings)} lint problem(s); run `aig lint` first")
    commit = subprocess.run([TOOLS["git"], "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run([TOOLS["git"], "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout.strip()
    output = out / "release"
    output.mkdir(parents=True)
    return release.build(repo, output, result.documents, f"{commit or 'unknown'}{'+changes' if dirty else ''}")


def _check_sandbox() -> None:
    if subprocess.run(_confine(["true"], Path.cwd(), network=False), capture_output=True).returncode != 0:
        raise RuntimeError("bubblewrap (bwrap) cannot create a sandbox on this machine")


def summary(results: list[dict]) -> str:
    lines = ["| Agent | Case | Result | Rule files read before the first edit | Problems |", "|---|---|---|---|---|"]
    for r in results:
        before = ", ".join(r.get("read_before_edit", [])) or "–"
        notes = r.get("problems", []) or ([r["skipped"]] if r.get("skipped") else [])
        problems = "; ".join(p.replace("|", "\\|").replace("\n", " ") for p in notes) or "–"
        verdict = "skip" if r.get("passed") is None else "pass" if r["passed"] else "FAIL"
        lines.append(f"| {r['agent']} | {r['case']} | {verdict} | {before} | {problems} |")
    return "\n".join(lines) + "\n"


def main(repo: Path, agents: list[str], names: list[str], out: Path, jobs: int, model: str | None,
         claude_config: Path = DEFAULT_CLAUDE_CONFIG) -> int:
    cases = load_cases(repo)
    unknown = sorted(set(names) - {case.name for case in cases})
    if unknown:
        raise RuntimeError("unknown case: " + ", ".join(unknown))
    selected = [case for case in cases if not names or case.name in names]
    pin_tools(agents)
    _check_sandbox()
    if "claude" in agents:
        claude_config = claude_profile(claude_config)
        check_claude_profile(claude_config)
    out = out / time.strftime("%Y%m%d-%H%M%S")
    payload = build_release(repo, out)

    def one(agent: str, case: Case) -> dict:
        try:
            return run_case(repo, payload, agent, case, out / agent / case.name, model, claude_config)
        except Skipped as reason:
            return {"agent": agent, "case": case.name, "passed": None, "problems": [], "skipped": str(reason)}
        except Exception as error:  # a broken setup is reported as a failed run
            return {"agent": agent, "case": case.name, "passed": False, "problems": [f"setup failed: {error}"]}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(lambda pair: one(*pair), [(a, c) for a in agents for c in selected]))
    (out / "summary.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    table = summary(results)
    (out / "summary.md").write_text(table, encoding="utf-8")
    print(table)
    print(f"results in {out}")
    return 0 if all(r.get("passed") is not False for r in results) else 1
