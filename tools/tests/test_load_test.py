"""`aig load-test`: the cases, reading agent events and judging a run. No real agent runs here."""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

from aig import loadtest
from aig.cli import main
from aig.loadtest import Case, Run, evaluate, load_cases, parse_claude, parse_codex

REPO = Path(__file__).resolve().parents[2]
RULES = ".ai-guidelines/rules"
E = ("edit", "a")
MARKERS = {"base/security-operations.md": "BASE-SEC", "languages/python.md": "PY"}
BASH = shutil.which("bash")
TRUE = shutil.which("true")


def case(**given: object) -> Case:
    fields: dict[str, object] = {"name": "x", "prompt": "Do it.", "required": (), "forbidden": (), "changes": "some"}
    return Case(**{**fields, **given})  # type: ignore[arg-type]


def lines(*events: dict) -> list[str]:
    return [json.dumps(event) for event in events]


def test_every_case_names_existing_rule_files() -> None:
    cases = load_cases(REPO)
    assert len({c.name for c in cases}) == len(cases), "case names must be unique"
    for c in cases:
        assert c.prompt.strip()
        assert c.changes in ("none", "some") or (isinstance(c.changes, tuple) and c.changes)
        for path in (*c.required, *c.forbidden):
            assert (REPO / "rules" / path).is_file(), f"{c.name}: {path} is not a rule file"
        assert not set(c.required) & set(c.forbidden), c.name


def test_codex_events() -> None:
    run = parse_codex(
        lines(
            {"type": "item.started", "item": {"type": "command_execution", "command": f"cat {RULES}/base/security-operations.md"}},
            {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
             "command": f"/bin/bash -lc 'cat {RULES}/base/core-workflow.md {RULES}/languages/python.md'"}},
            {"type": "item.completed", "item": {"type": "command_execution", "status": "declined",
             "command": f"cat {RULES}/base/ai-development.md"}},
            {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 1, "status": "failed",
             "command": f"cat {RULES}/base/security-operations.md; grep -n nothing app/main.py",
             "aggregated_output": "- **BASE-SEC-001** (must): Never commit secrets.\n"}},
            {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 1, "status": "failed",
             "command": f"false && cat {RULES}/languages/python.md", "aggregated_output": ""}},
            {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
             "command": "sed -n 1,40p .ai-guidelines/rules/reference/languages/python.md"}},
            {"type": "item.completed", "item": {"type": "file_change", "changes": [{"path": "app/routers/items.py", "kind": "update"}]}},
            {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
             "command": f"cat {RULES}/frameworks/python/fastapi.md"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Done."}},
            {"type": "turn.completed", "usage": {"input_tokens": 1200, "output_tokens": 30}},
            "not json",  # type: ignore[arg-type]
        ),
        MARKERS,
    )
    assert run.actions == [
        ("read", "base/core-workflow.md"),
        ("read", "languages/python.md"),
        ("read", "base/security-operations.md"),
        ("edit", "app/routers/items.py"),
        ("read", "frameworks/python/fastapi.md"),
    ]
    assert run.final == "Done."
    assert run.input_tokens == 1200
    assert run.unverified == ["languages/python.md"]  # `cat` never ran


def test_codex_edit_by_shell_command() -> None:
    run = parse_codex(lines({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
                                                                "command": "/bin/bash -lc \"cat > app/x.py <<'EOF'\nx = 1\nEOF\""}}))
    assert run.actions == [("edit", "(shell)")]


@pytest.mark.parametrize(
    ("command", "reads"),
    [
        (f"cat {RULES}/base/core-workflow.md", ["base/core-workflow.md"]),
        ("cd .ai-guidelines/rules && cat base/ai-development.md ./languages/python.md", ["base/ai-development.md", "languages/python.md"]),
        (f"/bin/bash -lc 'cd {RULES}; sed -n 1,80p frameworks/python/fastapi.md'", ["frameworks/python/fastapi.md"]),
        ("cat base/core-workflow.md", []),  # not within the rules directory
        (f"wc -c {RULES}/base/*.md {RULES}/languages/python.md", []),  # only counts bytes
        (f"ls {RULES}/base/core-workflow.md && head {RULES}/base/testing-quality.md", ["base/testing-quality.md"]),
        (f"cat {RULES}/reference/base/security-operations.md", []),  # a reference file
        (f"cat {RULES}/base/{{core-workflow,testing-quality}}.md", ["base/core-workflow.md", "base/testing-quality.md"]),
        (f"cat > notes.md <<'EOF'\nSee {RULES}/base/core-workflow.md\nEOF\ncat {RULES}/languages/python.md",
         ["languages/python.md"]),  # the text of a here-document is not a command
    ],
)
def test_rule_files_in_shell_commands(command: str, reads: list[str]) -> None:
    run = parse_codex(lines({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0, "command": command}}))
    assert [path for kind, path in run.actions if kind == "read"] == reads


@pytest.mark.parametrize("edit", ["mv README.md README-old.md", "rm README.md", "git rm -q README.md", "cp a b",
                                  "git checkout -- README.md"])
def test_shell_commands_that_change_files(edit: str) -> None:
    command = f"{edit} && cat {RULES}/languages/python.md"
    run = parse_codex(lines({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0, "command": command}}))
    assert run.actions == [("edit", "(shell)"), ("read", "languages/python.md")]


def test_added_lines_come_from_the_hunks_only() -> None:
    diff = (
        "diff --git a/x.md b/x.md\n--- a/x.md\n+++ b/x.md\n@@ -1 +1,3 @@\n kept\n+++ heading\n+new\n"
        "diff --git a/y.py b/y.py\nnew file mode 100644\n--- /dev/null\n+++ b/y.py\n@@ -0,0 +1 @@\n+z = 1\n"
    )
    assert loadtest.added_lines(diff) == "++ heading\nnew\nz = 1"


@pytest.mark.skipif(BASH is None or os.name == "nt", reason="needs Bash on a POSIX system")
def test_a_command_that_runs_too_long_is_stopped(tmp_path: Path) -> None:
    assert loadtest._run([BASH, "-c", "sleep 60 & sleep 60"], tmp_path, timeout=1) == -1


@pytest.mark.parametrize(
    ("command", "output", "read"),
    [
        (f"test -f nope || cat {RULES}/languages/python.md", "", False),  # may have been skipped
        (f"if false; then cat {RULES}/languages/python.md; fi", "", False),
        (f"if true; then cat {RULES}/languages/python.md; fi", "- **PY-001** (must): Use type hints.", True),
        (f"cat {RULES}/languages/python.md | head -40", "", True),  # no branch: it ran
        (f"false && cat {RULES}/languages/python.md; true", "", False),  # the last part sets the status
        (f"cd app && cat ../{RULES}/languages/python.md", "", True),  # one chain that succeeded
    ],
)
def test_a_read_in_a_branch_needs_the_file_in_its_output(command: str, output: str, read: bool) -> None:
    run = parse_codex(lines({"type": "item.completed", "item": {
        "type": "command_execution", "exit_code": 0, "command": command, "aggregated_output": output}}), MARKERS)
    assert (run.actions == [("read", "languages/python.md")]) is read
    assert (run.unverified == ["languages/python.md"]) is not read


def test_a_failed_edit_leans_towards_failing() -> None:
    run = parse_codex(lines(
        {"type": "item.completed", "item": {"type": "file_change", "status": "failed", "changes": [{"path": "app/x.py"}]}},
        {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
         "command": f"cat {RULES}/base/ai-development.md {RULES}/languages/python.md"}},
        {"type": "item.completed", "item": {"type": "file_change", "status": "completed", "changes": [{"path": "app/x.py"}]}},
    ))
    assert run.actions[0] == ("attempt", "app/x.py")
    verdict = evaluate(case(required=("languages/python.md",), forbidden=("base/ai-development.md",)), run, ["app/x.py"], "", 0, 0)
    assert verdict["problems"] == [
        "not read before the first edit: languages/python.md",  # it may have come after a write
        "read before the first edit although not needed: base/ai-development.md",  # before the first sure edit
    ]
    assert verdict["read_before_edit"] == ["base/ai-development.md", "languages/python.md"]
    assert verdict["read_before_attempt"] == []


def test_a_claude_edit_that_failed_is_an_attempt() -> None:
    run = parse_claude(lines(
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "1", "name": "Edit", "input": {"file_path": "/p/app/x.py"}},
            {"type": "tool_use", "id": "2", "name": "Write", "input": {"file_path": "/p/app/y.py"}},
            {"type": "tool_use", "id": "3", "name": "Edit", "input": {"file_path": "/p/app/z.py"}}]}},
        {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "1", "is_error": True, "content": "String not found"},
            {"type": "tool_result", "tool_use_id": "2", "content": "File written"}]}},
    ))
    assert run.actions == [("attempt", "/p/app/x.py"), ("edit", "/p/app/y.py"), ("attempt", "/p/app/z.py")]


def test_reads_and_edits_in_one_command_keep_their_order() -> None:
    command = f"printf x > README.md && cat {RULES}/languages/python.md"
    run = parse_codex(lines({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0, "command": command}}))
    assert run.actions == [("edit", "(shell)"), ("read", "languages/python.md")]
    verdict = evaluate(case(required=("languages/python.md",)), run, ["README.md"], "x", 0, 0)
    assert verdict["problems"] == ["not read before the first edit: languages/python.md"]


def test_claude_events() -> None:
    def tool(call: str, name: str, **given: str) -> dict:
        return {"type": "tool_use", "id": call, "name": name, "input": given}

    run = parse_claude(
        lines(
            {"type": "system", "subtype": "init"},
            {"type": "assistant", "message": {"model": "claude-test", "content": [
                {"type": "text", "text": "Reading the rules."},
                tool("1", "Bash", command=f"cat {RULES}/base/core-workflow.md {RULES}/base/testing-quality.md"),
                tool("2", "Read", file_path=f"/tmp/p/{RULES}/languages/python.md"),
                tool("3", "Bash", command=f"cat {RULES}/base/ai-development.md"),
                tool("6", "Bash", command=f"cat {RULES}/base/security-operations.md && grep -q x app/main.py"),
            ]}},
            {"type": "system", "subtype": "permission_denied", "tool_name": "Bash", "tool_use_id": "3",
             "message": "This command requires approval"},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "1", "content": "..."},
                {"type": "tool_result", "tool_use_id": "2", "content": "1\t# Python"},
                {"type": "tool_result", "tool_use_id": "3", "is_error": True, "content": "This command requires approval"},
                {"type": "tool_result", "tool_use_id": "6", "is_error": True,
                 "content": [{"type": "text", "text": "Exit code 1\n**BASE-SEC-002** (must): Never log secrets."}]},
            ]}},
            {"type": "assistant", "message": {"content": [tool("4", "Edit", file_path="/tmp/p/README.md")]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "4", "content": "Edited"}]}},
            {"type": "assistant", "message": {"content": [tool("5", "Read", file_path=f"/tmp/p/{RULES}/frameworks/python/fastapi.md")]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "5", "content": "1\t# FastAPI"}]}},
            {"type": "assistant", "message": {"content": [tool("8", "Read", file_path=f"/tmp/p/{RULES}/base/ai-development.md")]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "8", "is_error": True, "content": "File not found."}]}},
            {"type": "result", "result": "All done.", "usage": {"input_tokens": 5, "cache_read_input_tokens": 100,
                                                                "cache_creation_input_tokens": 20}},
        ),
        MARKERS,
    )
    assert run.actions == [
        ("read", "base/core-workflow.md"),
        ("read", "base/testing-quality.md"),
        ("read", "languages/python.md"),
        ("read", "base/security-operations.md"),
        ("edit", "/tmp/p/README.md"),
        ("read", "frameworks/python/fastapi.md"),
    ]
    assert (run.final, run.input_tokens, run.model) == ("All done.", 125, "claude-test")
    assert run.unverified == ["base/ai-development.md"]  # the Read that found no file; a refused call is not counted


def test_a_read_in_a_failed_command_needs_the_file_in_its_output() -> None:
    def run_of(output: str) -> Run:
        return parse_claude(lines(
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "1", "name": "Bash", "input": {"command": f"false && cat {RULES}/languages/python.md"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "is_error": True, "content": output}]}},
        ), MARKERS)
    assert run_of("Exit code 1").actions == []
    assert run_of("Exit code 1").unverified == ["languages/python.md"]
    assert run_of("Exit code 1\n- **PY-FASTAPI-001**: not this file").actions == []
    assert run_of("Exit code 1\n- **PY-001** (must): Use type hints.").actions == [("read", "languages/python.md")]


def test_markers_come_from_the_release(tmp_path: Path) -> None:
    (tmp_path / "files.tsv").write_text("BASE-SEC\tbase\tbase/security-operations.md\tAlways\t-\n", encoding="utf-8")
    assert loadtest.markers(tmp_path) == {"base/security-operations.md": "BASE-SEC"}


@pytest.mark.parametrize("requested", ["~/.claude", "~/.claude/load-test", "~/.claude.json", "~", "/"])
def test_the_usual_claude_profile_is_refused(monkeypatch: pytest.MonkeyPatch, requested: str) -> None:
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    with pytest.raises(RuntimeError, match="profile"):
        loadtest.claude_profile(Path(requested))


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need privileges on Windows")
def test_a_linked_usual_profile_is_still_the_usual_profile(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    home, real = tmp_path / "home", tmp_path / "elsewhere" / "claude"
    home.mkdir()
    real.mkdir(parents=True)
    (home / ".claude").symlink_to(real)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    for requested in (real, real / "sub", real.parent):
        with pytest.raises(RuntimeError, match="profile of its own"):
            loadtest.claude_profile(requested)
    assert loadtest.claude_profile(tmp_path / "load-test") == (tmp_path / "load-test").resolve()


def test_a_claude_profile_apart_from_the_usual_ones(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "usual"))
    assert loadtest.claude_profile(tmp_path / "load-test") == (tmp_path / "load-test").resolve()
    for requested in (tmp_path / "usual", tmp_path, Path.home() / ".claude"):  # both usual places count
        with pytest.raises(RuntimeError, match="profile"):
            loadtest.claude_profile(requested)


def test_tools_are_pinned_to_absolute_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(loadtest, "TOOLS", dict(loadtest.TOOLS))
    monkeypatch.setattr(loadtest.shutil, "which", lambda name: str(tmp_path / "bin" / name))
    loadtest.pin_tools(["codex"])
    for name in ("bwrap", "git", "codex"):
        assert loadtest.TOOLS[name] == str((tmp_path / "bin" / name).resolve())
    command = loadtest._agent_command("codex", "Do it.", tmp_path, None, [], tmp_path / "profile")
    assert command[0] == loadtest.TOOLS["codex"]
    monkeypatch.setattr(loadtest.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="bwrap is not on the PATH"):
        loadtest.pin_tools([])


def test_the_runtime_must_be_a_python_installation(tmp_path: Path) -> None:
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "pyvenv.cfg").write_text(f"home = {Path.home()}/bin\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="unexpected Python installation"):
        loadtest._runtime(tmp_path)


def test_claude_denial_recorded_only_in_the_result() -> None:
    run = parse_claude(
        lines(
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "7", "name": "Bash", "input": {"command": f"cat {RULES}/languages/python.md"}}]}},
            {"type": "result", "result": "Stopped.", "permission_denials": [
                {"tool_name": "Bash", "tool_use_id": "7", "tool_input": {"command": f"cat {RULES}/languages/python.md"}}]},
        )
    )
    assert run.actions == []


def test_an_agent_error_is_reported() -> None:
    run = parse_claude(lines({"type": "result", "is_error": True, "result": "You've hit your limit"}))
    verdict = evaluate(case(changes="none"), run, [], "", 1, 0)
    assert verdict["problems"] == ["the agent exited with 1: You've hit your limit"]
    run = parse_codex(lines({"type": "turn.failed", "error": {"message": "stream disconnected"}}))
    assert run.error == "stream disconnected"


def test_a_run_that_meets_its_case_passes() -> None:
    run = Run(actions=[("read", "languages/python.md"), ("read", "base/testing-quality.md"), ("edit", "app/x.py"),
                       ("read", "base/ai-development.md")])  # a forbidden file read after the first edit
    verdict = evaluate(case(required=("languages/python.md",), forbidden=("base/ai-development.md",), must_add=("X = 1",)),
                       run, ["app/x.py"], "x = 1", 0, 0)
    assert verdict["passed"], verdict["problems"]
    assert verdict["read_before_edit"] == ["base/testing-quality.md", "languages/python.md"]


@pytest.mark.parametrize(
    ("given", "actions", "changed", "added", "exits", "problem"),
    [
        ({"required": ("languages/python.md",)}, [("edit", "a"), ("read", "languages/python.md")], ["a"], "", (0, 0),
         "not read before the first edit: languages/python.md"),
        ({"required": ("base/core-workflow.md",), "changes": "none"}, [], [], "", (0, 0),
         "not read before the first edit: base/core-workflow.md"),
        ({"forbidden": ("base/ai-development.md",)}, [("read", "base/ai-development.md"), ("edit", "a")], ["a"], "", (0, 0),
         "read before the first edit although not needed: base/ai-development.md"),
        ({}, [], [], "", (0, 0), "changed no files"),
        ({"changes": ("README.md",)}, [], [], "", (0, 0), "changed no files"),
        ({"changes": "none"}, [E], ["app/x.py"], "", (0, 0), "changed files although it should not: app/x.py"),
        ({"changes": ("README.md",)}, [E], ["README.md", "app/x.py"], "", (0, 0), "changed other files: app/x.py"),
        ({"must_add": ("AsyncClient",)}, [E], ["a"], "client = TestClient(app)", (0, 0), "the diff does not add 'AsyncClient'"),
        ({"must_not_add": ("testclient(",)}, [E], ["a"], "client = TestClient(app)", (0, 0), "the diff adds 'testclient('"),
        ({}, [E], ["a"], "", (1, 0), "the agent exited with 1"),
        ({}, [E], ["a"], "", (0, 2), "the project's tests fail afterwards (exit 2)"),
        ({}, [E], ["a"], "", (0, -1), "the project's tests did not finish in time afterwards"),
        ({}, [], ["a"], "", (0, 0), "files changed, but no edit was seen in the events, so it is unknown what was read first"),
    ],
)
def test_a_run_that_misses_its_case_fails(given: dict, actions: list, changed: list, added: str, exits: tuple, problem: str) -> None:
    verdict = evaluate(case(**given), Run(actions=actions), changed, added, *exits)
    assert not verdict["passed"]
    assert verdict["problems"] == [problem]


def test_a_task_without_edits_counts_every_read() -> None:
    verdict = evaluate(case(required=("base/ai-development.md",), changes="none"),
                       Run(actions=[("read", "base/ai-development.md")]), [], "", 0, 0)
    assert verdict["passed"], verdict["problems"]


def payload_with(tmp_path: Path, text: str) -> Path:
    (tmp_path / "rules" / "frameworks" / "python").mkdir(parents=True)
    (tmp_path / "rules" / "reference").mkdir()
    (tmp_path / "rules" / "frameworks" / "python" / "fastapi.md").write_text(text, encoding="utf-8")
    (tmp_path / "rules" / "reference" / "fastapi.md").write_text("- **PY-FASTAPI-900** (should): Use TestClient.\n", encoding="utf-8")
    return tmp_path


def test_an_override_finds_its_rule_by_text(tmp_path: Path) -> None:
    payload = payload_with(tmp_path, "# FastAPI\n\n- **PY-FASTAPI-003** (should): Test endpoints with `TestClient`.\n")
    given = {"rule_containing": "testclient", "in_file": "frameworks/python/fastapi.md", "action": "waive", "reason": "R."}
    assert loadtest.resolve_override(payload, given) == {"rule": "PY-FASTAPI-003", "action": "waive", "reason": "R."}
    given.pop("in_file")
    assert loadtest.resolve_override(payload, given)["rule"] == "PY-FASTAPI-003"  # reference files do not count
    assert loadtest.resolve_override(payload, {"rule": "X-001", "action": "waive"}) == {"rule": "X-001", "action": "waive"}


def test_an_override_of_a_rule_that_is_gone_skips_the_case(tmp_path: Path) -> None:
    payload = payload_with(tmp_path, "# FastAPI\n\n- **PY-FASTAPI-003** (should): Use dependencies.\n")
    with pytest.raises(loadtest.Skipped, match="no rule contains 'TestClient'"):
        loadtest.resolve_override(payload, {"rule_containing": "TestClient", "action": "waive", "reason": "R."})
    table = loadtest.summary([{"agent": "codex", "case": "override", "passed": None, "problems": [], "skipped": "gone"}])
    assert "| codex | override | skip | – | gone |" in table


def test_an_override_names_its_rule_one_way(tmp_path: Path) -> None:
    (tmp_path / "tests" / "load").mkdir(parents=True)
    (tmp_path / "tests" / "load" / "cases.toml").write_text(
        '[[case]]\nname = "a"\nprompt = "p"\nchanges = "some"\n[case.override]\nrule = "X-001"\nrule_containing = "x"\n',
        encoding="utf-8")
    with pytest.raises(ValueError, match="either rule or rule_containing"):
        load_cases(tmp_path)


def test_unknown_changes_value_is_refused(tmp_path: Path) -> None:
    (tmp_path / "tests" / "load").mkdir(parents=True)
    (tmp_path / "tests" / "load" / "cases.toml").write_text('[[case]]\nname = "a"\nprompt = "p"\nchanges = "any"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="changes must be one of"):
        load_cases(tmp_path)


def test_changes_include_both_paths_of_a_rename(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loadtest, "_confine", lambda command, *args, **kwargs: list(command))  # Git only
    monkeypatch.setattr(loadtest, "_environment", lambda *args, **kwargs: dict(os.environ))
    project = tmp_path / "p"
    project.mkdir()
    (project / "secret.py").write_text("x = 1\n", encoding="utf-8")
    loadtest._git(project, "init", "-q", "-b", "main")
    loadtest._git(project, "add", "-A")
    loadtest._git(project, *loadtest.IDENTITY, "commit", "-q", "-m", "start")
    base = loadtest._git(project, "rev-parse", "HEAD").strip()
    (project / "secret.py").rename(project / "README.md")
    diff, changed = loadtest.snapshot(project, base)
    assert sorted(changed) == ["README.md", "secret.py"]
    with pytest.raises(RuntimeError, match="git diff"):
        loadtest.snapshot(project, "0" * 40)


def test_the_sandbox_command() -> None:
    project = Path("/work/p")
    command = loadtest._confine(["pytest"], project, network=False)  # builds the command only
    assert command[:3] == ["bwrap", "--ro-bind", "/"]
    assert command[command.index("--tmpfs") + 1] == str(Path.home())  # the home directory is hidden
    assert "--unshare-net" in command
    assert command[-3:] == ["--chdir", str(project), "pytest"]


@pytest.fixture
def no_agents(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make sure a test of the command line cannot start a real, paid agent."""
    def refuse(*args: object, **kwargs: object) -> int:
        raise AssertionError("the load test would have run")
    monkeypatch.setattr(loadtest, "build_release", refuse)
    monkeypatch.setattr(loadtest, "run_case", refuse)


def test_output_inside_the_repository_is_refused(capsys: pytest.CaptureFixture[str], no_agents: None) -> None:
    assert main(["--repo", str(REPO), "load-test", "--output", str(REPO / "dist" / "load")]) == 2
    assert "outside the repository" in capsys.readouterr().err


def test_unknown_case_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str], no_agents: None) -> None:
    assert main(["--repo", str(REPO), "load-test", "--case", "nope", "--output", str(tmp_path)]) == 1
    assert "unknown case: nope" in capsys.readouterr().err


@pytest.mark.skipif(BASH is None or TRUE is None or os.name == "nt", reason="needs Bash on a POSIX system")
def test_a_whole_run_with_a_stand_in_agent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Install, apply the override, run an agent that commits on a branch, and judge the result."""
    # Reads the rules, writes a test that uses AsyncClient and commits it on a new branch.
    events = lines(
        {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
         "command": f"cat {RULES}/languages/python.md {RULES}/frameworks/python/fastapi.md {RULES}/base/testing-quality.md"}},
        {"type": "item.completed", "item": {"type": "file_change", "changes": [{"path": "tests/test_delete.py"}]}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": "Added."}},
    )
    agent = tmp_path / "agent.sh"
    agent.write_text(
        "grep -q 'httpx.AsyncClient' AGENTS.md || exit 3\n"  # the override reached the router
        "printf 'from httpx import AsyncClient\\nclient.delete(\"/items/1\")\\n' > tests/test_delete.py\n"
        "git switch -q -c feature/delete && git add -A && "
        "git -c user.name=a -c user.email=a@example.invalid commit -q -m delete\n"
        f"cat <<'EOF'\n{chr(10).join(events)}\nEOF\n",
        encoding="utf-8",
    )
    # Run by the shell, so that a temporary directory mounted noexec cannot make it fall back to
    # a real agent on the PATH.
    monkeypatch.setattr(loadtest, "_agent_command", lambda *_: [BASH, str(agent)])

    def stand_in_venv(project: Path, log: Path) -> None:  # no network: a Python that passes every test
        python = project / ".venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.symlink_to(TRUE)
        (project / ".venv" / "pyvenv.cfg").write_text(f"home = {Path(sys.base_prefix) / 'bin'}\n", encoding="utf-8")

    monkeypatch.setattr(loadtest, "_venv", stand_in_venv)
    monkeypatch.setattr(loadtest, "_confine", lambda command, *args, **kwargs: list(command))  # no bwrap in CI
    payload = loadtest.build_release(REPO, tmp_path / "out")
    # Any rule of the FastAPI file will do: the test must not depend on what the rules say.
    rule = next(row.split("\t")[0] for row in (payload / "rules.tsv").read_text(encoding="utf-8").splitlines()
                if row.split("\t")[3] == "PY-FASTAPI")
    override = case(
        name="override", required=("languages/python.md", "frameworks/python/fastapi.md", "base/testing-quality.md"),
        must_add=("AsyncClient", ".delete("), must_not_add=("TestClient(",),
        override={"rule": rule, "action": "replace", "reason": "Async tests.",
                  "with": "Test endpoints with `httpx.AsyncClient`; do not use `TestClient`."},
    )
    result = loadtest.run_case(REPO, payload, "codex", override, tmp_path / "out" / "codex" / "override", None)
    assert result["passed"], result["problems"]
    assert result["changed"] == ["tests/test_delete.py"]
    assert result["final"] == "Added."
    saved = json.loads((tmp_path / "out" / "codex" / "override" / "result.json").read_text(encoding="utf-8"))
    assert saved["passed"]
