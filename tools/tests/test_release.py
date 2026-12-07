"""The release payload and the installers that copy it into a project.

Every installer test runs once for each installer that can run on this machine: `install.sh`
under Bash, `install.ps1` under PowerShell 7 (`pwsh`) and under Windows PowerShell 5.1
(`powershell`). The continuous integration names the ones it must not skip in AIG_REQUIRE_SHELLS.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from aig.cli import main
from aig.lint import load_documents

REPO = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "valid"
PROJECT = REPO / "tests" / "fixtures" / "python-fastapi"
INSTALLERS = ("install.sh", "install.ps1")
REQUIRED = {name for name in os.environ.get("AIG_REQUIRE_SHELLS", "").split(",") if name}

# The tests take the rules they need from rules/ instead of naming them, so that rules can be
# added, changed and removed by hand without changing the tests. The override tests need two
# unlocked rules, one of them a must rule, in the files the sample project installs (the base
# files and the Python and FastAPI files); without them those tests are skipped.
_DOCUMENTS = load_documents(REPO)
_RULES = {rule.id: rule for document in _DOCUMENTS for rule in document.rules}
_OWNER = {rule.id: document for document in _DOCUMENTS for rule in document.rules}
_INSTALLED = [d for d in _DOCUMENTS if (d.meta or {}).get("dimension") == "base" or (d.meta or {}).get("id") in ("PY", "PY-FASTAPI")]
MUST = next((r.id for d in _INSTALLED for r in d.rules if r.level == "must" and not r.locked), None)
OTHER = next((r.id for d in _INSTALLED for r in d.rules if r.id != MUST and not r.locked), None)
QUOTED = re.findall(r"\{\{([A-Z][A-Z0-9-]*-\d{3})\}\}", (REPO / "rules/router.md").read_text(encoding="utf-8"))
UNKNOWN = next(f"PY-NOPE-{n:03d}" for n in range(1, 1000) if f"PY-NOPE-{n:03d}" not in _RULES)
needs_targets = pytest.mark.skipif(
    MUST is None or OTHER is None,
    reason="the installed rule files have no unlocked must rule and second unlocked rule to override",
)



@dataclass(frozen=True)
class Shell:
    """One way to run an installer."""

    name: str
    program: str | None  # None when this machine does not have it
    prefix: tuple[str, ...]  # arguments in front of the script
    installer: str  # the installer in the repository and among the release assets
    vendored: str  # the copy inside .ai-guidelines/ of a project

    def path(self, value: Path | str) -> str:
        # Git Bash on Windows wants C:/a/b rather than C:\a\b.
        return value.as_posix() if isinstance(value, Path) and self.name == "bash" else str(value)

    def run(self, project: Path, script: Path | str, *args: str) -> subprocess.CompletedProcess[str]:
        assert self.program is not None
        command = [self.program, *self.prefix, self.path(script), *args]
        # The timeout turns an installer that hangs into a failed test.
        return subprocess.run(
            command, cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300
        )

    def install(self, project: Path, release: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return self.run(project, release / self.installer, "--from", self.path(release / "ai-guidelines"), *args)

    def apply(self, project: Path) -> subprocess.CompletedProcess[str]:
        return self.run(project, f".ai-guidelines/{self.vendored}", "apply")


def _find_bash() -> str | None:
    if os.name != "nt":
        return shutil.which("bash")
    # Git Bash. Not the bash.exe in System32: that one starts WSL and needs a Linux distribution.
    for variable in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA"):
        folder = os.environ.get(variable)
        for parts in (("Git", "bin", "bash.exe"), ("Programs", "Git", "bin", "bash.exe")):
            if folder and Path(folder, *parts).is_file():
                return str(Path(folder, *parts))
    return None


_POWERSHELL = ("-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass")
SHELLS = {
    shell.name: shell
    for shell in (
        Shell("bash", _find_bash(), (), "install.sh", "ai-guidelines.sh"),
        Shell("pwsh", shutil.which("pwsh"), (*_POWERSHELL, "-File"), "install.ps1", "ai-guidelines.ps1"),
        Shell("powershell", shutil.which("powershell"), (*_POWERSHELL, "-File"), "install.ps1", "ai-guidelines.ps1"),
    )
}


def available(name: str) -> Shell:
    shell = SHELLS[name]
    if shell.program is None:
        if name in REQUIRED:
            pytest.fail(f"{name} is required by AIG_REQUIRE_SHELLS but was not found")
        pytest.skip(f"{name} is not on this machine")
    return shell


@pytest.fixture(params=list(SHELLS))
def sh(request: pytest.FixtureRequest) -> Shell:
    return available(request.param)


@pytest.fixture(params=["pwsh", "powershell"])
def posh(request: pytest.FixtureRequest) -> Shell:
    return available(request.param)


# A licence notice and a reference file that the release fixture adds to the real rules, so the
# tests cover copying them whether or not the rules have any.
SAMPLE_NOTICE = "Third-party material in rules/\n\nA sample notice for the tests.\n"
SAMPLE_REFERENCE = "# Python reference\n\nA sample reference file for the tests.\n"


def copy_repo(repo: Path) -> Path:
    """A copy of what `aig release` reads from this repository."""
    for name in ("VERSION", "CHANGELOG.md", "releases.json", "install.sh", "install.ps1"):
        shutil.copy2(REPO / name, repo / name)
    for name in ("rules", "schema"):
        shutil.copytree(REPO / name, repo / name)
    (repo / "tools").mkdir()
    shutil.copy2(REPO / "tools" / "lint-exceptions.toml", repo / "tools")
    return repo


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A release built from the real rules of this repository, with a licence notice and a
    reference file for the Python rules when they have none."""
    repo = copy_repo(tmp_path_factory.mktemp("repo"))
    put(repo / "rules" / "NOTICE", SAMPLE_NOTICE)
    reference = repo / "rules" / "reference" / "languages" / "python.md"
    if not reference.exists():
        reference.parent.mkdir(parents=True, exist_ok=True)
        put(reference, SAMPLE_REFERENCE)
    output = tmp_path_factory.mktemp("release")
    assert main(["--repo", str(repo), "release", "--output", str(output), "--commit", "abc123"]) == 0
    return output


@pytest.fixture(scope="module")
def locked_release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A release built from a copy of the real rules in which the must rule MUST is marked as
    locked: no real rule is locked, but the release must record the lock and the installers must
    refuse an override of a locked rule."""
    if MUST is None:
        pytest.skip("no unlocked must rule to lock")
    repo = copy_repo(tmp_path_factory.mktemp("locked-repo"))
    owner = repo / _OWNER[MUST].rel
    text = get(owner)
    assert f"- **{MUST}** (must):" in text
    put(owner, text.replace(f"- **{MUST}** (must):", f"- **{MUST}** (must, locked):"))
    output = tmp_path_factory.mktemp("locked-release")
    assert main(["--repo", str(repo), "release", "--output", str(output), "--commit", "abc123"]) == 0
    rules = [line.split("\t") for line in get(output / "ai-guidelines/rules.tsv").splitlines()]
    assert [MUST, "must", "yes", _OWNER[MUST].meta["id"]] in rules
    return output


@pytest.fixture
def project(tmp_path: Path) -> Path:
    target = tmp_path / "project"
    shutil.copytree(PROJECT, target)
    return target


@pytest.fixture(scope="module")
def _installs() -> dict[str, Path]:
    return {}


@pytest.fixture
def installed(sh: Shell, project: Path, release: Path, _installs: dict[str, Path], tmp_path_factory: pytest.TempPathFactory) -> None:
    """Puts `project` in the state a plain install with `sh` leaves it in.

    The installer runs once for each shell; the tests after that get a copy of its result. An
    install writes no absolute paths and the same files every time (test_install_twice_changes_nothing).
    """
    if sh.name not in _installs:
        first = tmp_path_factory.mktemp(f"installed-{sh.name}") / "project"
        shutil.copytree(PROJECT, first)
        ok(sh.install(first, release))
        _installs[sh.name] = first
    shutil.rmtree(project)
    shutil.copytree(_installs[sh.name], project)


def ok(done: subprocess.CompletedProcess[str]) -> subprocess.CompletedProcess[str]:
    assert done.returncode == 0, f"exit code {done.returncode}\n{done.stderr}\n{done.stdout}"
    return done


def get(path: Path) -> str:
    """The exact text of a file: no translation of line endings."""
    return path.read_bytes().decode("utf-8")


def put(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def set_overrides(project: Path, overrides: str) -> None:
    config = project / ".ai-guidelines" / "config.yml"
    text = get(config)
    assert "overrides: []" in text
    put(config, text.replace("overrides: []", "overrides:\n" + overrides))


def snapshot(project: Path) -> dict[str, bytes]:
    return {
        path.relative_to(project).as_posix(): path.read_bytes()
        for path in sorted(project.rglob("*"))
        if path.is_file()
    }


# --- release payload ---------------------------------------------------------


def test_payload_contents(release: Path) -> None:
    payload = release / "ai-guidelines"
    assert get(payload / "VERSION") == get(REPO / "VERSION")
    assert get(payload / "COMMIT") == "abc123\n"

    files = [line.split("\t") for line in get(payload / "files.tsv").splitlines()]
    ids = [row[0] for row in files]
    base = [row for row in files if row[1] == "base"]
    assert base and files[: len(base)] == base, "base files come first"
    assert [row[2] for row in base] == sorted(row[2] for row in base)
    assert ids.index("PY") < ids.index("PY-FASTAPI")
    assert files[ids.index("PY-FASTAPI")] == ["PY-FASTAPI", "framework", "frameworks/python/fastapi.md", "Working with FastAPI (`**/*.py`)", "PY"]

    rules = [line.split("\t") for line in get(payload / "rules.tsv").splitlines()]
    for rule in _RULES.values():
        assert [rule.id, rule.level, "yes" if rule.locked else "no", _OWNER[rule.id].meta["id"]] in rules
    assert len(rules) == len(_RULES)

    detect = get(payload / "detect.tsv").splitlines()
    assert "PY\tname\t*.py\t-" in detect
    assert "PY-FASTAPI\tcontains-name\tpyproject.toml\tfastapi" in detect

    router = get(payload / "router.md")
    assert "{{routes}}" in router and "{{overrides}}" in router and "{{version}}" not in router
    for quoted in QUOTED:
        assert f"- **{quoted}**: {_RULES[quoted].text}" in router

    python = get(payload / "rules/languages/python.md")
    assert python.startswith("<!-- AI Guidelines ") and "\n# Python\n" in python
    assert "dimension: language" not in python
    assert (payload / "rules/reference/languages/python.md").is_file()
    assert get(payload / "rules/NOTICE").rstrip("\n") == SAMPLE_NOTICE.rstrip("\n")
    assert not (payload / "rules/router.md").exists()


def test_archive_matches_checksum_and_payload(release: Path) -> None:
    archive = release / "ai-guidelines.tar.gz"
    digest, name = get(release / "ai-guidelines.tar.gz.sha256").split()
    assert name == "ai-guidelines.tar.gz"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == digest
    with tarfile.open(archive) as tar:
        names = tar.getnames()
    assert "ai-guidelines/rules.tsv" in names
    assert "ai-guidelines/ai-guidelines.sh" in names and "ai-guidelines/ai-guidelines.ps1" in names
    assert not any(name.endswith(".aig-release") for name in names)
    for installer in INSTALLERS:
        assert (release / installer).read_bytes() == (REPO / installer).read_bytes()
    assert (release / "ai-guidelines" / "ai-guidelines.ps1").read_bytes() == (REPO / "install.ps1").read_bytes()


def test_release_is_refused_when_the_rules_do_not_lint(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    (tmp_path / "schema").mkdir()
    for schema in ("rule.schema.json", "releases.schema.json"):
        shutil.copy(REPO / "schema" / schema, tmp_path / "schema")
    put(tmp_path / "VERSION", "1.0.0\n")
    put(tmp_path / "CHANGELOG.md", "# Changelog\n\n## 1.0.0\n\nThe first release.\n")
    put(
        tmp_path / "releases.json",
        '{"releases": [{"version": "1.0.0", "date": "2026-01-01", "mandatory": {"reason": "The first release."}}]}\n',
    )
    for installer in INSTALLERS:
        shutil.copy(REPO / installer, tmp_path / installer)
    assert main(["--repo", str(tmp_path), "release", "--output", str(tmp_path / "dist" / "release")]) == 0

    path = tmp_path / "rules/base/security-operations.md"
    put(path, get(path).replace("(should)", "(shall)"))
    assert main(["--repo", str(tmp_path), "release", "--output", str(tmp_path / "dist" / "release")]) == 1
    assert "lint problem" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("{{routes}}", "{{routs}}", "E023"),
        ("{{overrides}}", "Overrides: {{overrides}}", "E023"),
        ("{{routes}}", "{{routes}}\n{{routes}}", "E023"),
        ("{{BASE-SEC-001}}", "{{BASE-SEC-999}}", "E040"),
    ],
)
def test_router_placeholders_are_linted(tmp_path: Path, old: str, new: str, code: str) -> None:
    from aig.lint import lint

    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    (tmp_path / "schema").mkdir()
    shutil.copy(REPO / "schema" / "rule.schema.json", tmp_path / "schema")
    router = tmp_path / "rules" / "router.md"
    put(router, get(router).replace(old, new))
    assert {finding.code for finding in lint(tmp_path).findings} == {code}


def test_the_powershell_installer_is_ascii() -> None:
    # Windows PowerShell reads a script without a byte order mark in the ANSI code page.
    text = (REPO / "install.ps1").read_bytes()
    assert text.isascii() and b"\r" not in text


# --- installer ---------------------------------------------------------------


def test_install_detects_python_and_fastapi(sh: Shell, project: Path, release: Path) -> None:
    ok(sh.install(project, release, "--agents", "claude"))

    config = get(project / ".ai-guidelines/config.yml")
    assert "languages: [PY]\n" in config and "frameworks: [PY-FASTAPI]\n" in config and "agents: [claude]\n" in config

    for path in ("base/core-workflow.md", "base/security-operations.md", "languages/python.md",
                 "frameworks/python/fastapi.md", "reference/languages/python.md"):
        assert (project / ".ai-guidelines/rules" / path).is_file(), path
    assert get(project / ".ai-guidelines/.gitattributes").endswith("\n* -text\n")

    agents = get(project / "AGENTS.md")
    assert "| Editing Python files (`**/*.py`, `**/*.pyi`) | `.ai-guidelines/rules/languages/python.md` |" in agents
    assert "| Working with FastAPI (`**/*.py`) | `.ai-guidelines/rules/frameworks/python/fastapi.md` |" in agents
    assert "{{" not in agents and agents.endswith("<!-- ai-guidelines:end -->\n") and "\r" not in agents
    assert "\nNone.\n" in agents
    assert get(project / "CLAUDE.md") == "@AGENTS.md\n"

    lock = json.loads(get(project / ".ai-guidelines/lock.json"))
    assert lock["commit"] == "abc123" and lock["version"] == get(REPO / "VERSION").strip()
    for rel, digest in lock["files"].items():
        assert hashlib.sha256((project / ".ai-guidelines" / rel).read_bytes()).hexdigest() == digest, rel
    assert "rules/languages/python.md" in lock["files"]
    assert "rules/NOTICE" in lock["files"]
    assert get(project / ".ai-guidelines/rules/NOTICE").rstrip("\n") == SAMPLE_NOTICE.rstrip("\n")
    assert "ai-guidelines.sh" in lock["files"] and "ai-guidelines.ps1" in lock["files"]
    # Both scripts are installed, whichever installer ran, so that everyone on the team can apply.
    for installer, vendored in (("install.sh", "ai-guidelines.sh"), ("install.ps1", "ai-guidelines.ps1")):
        assert (project / ".ai-guidelines" / vendored).read_bytes() == (REPO / installer).read_bytes()


def test_install_from_archive_verifies_the_checksum(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    copy = tmp_path / "copy"
    copy.mkdir()
    for name in ("ai-guidelines.tar.gz", "ai-guidelines.tar.gz.sha256", sh.installer):
        shutil.copy(release / name, copy / name)
    archive = sh.path(copy / "ai-guidelines.tar.gz")
    ok(sh.run(project, copy / sh.installer, "--from", archive))
    assert (project / ".ai-guidelines/rules/languages/python.md").is_file()

    with (copy / "ai-guidelines.tar.gz").open("ab") as file:
        file.write(b"tampered")
    done = sh.run(project, copy / sh.installer, "--from", archive)
    assert done.returncode == 1 and "checksum mismatch" in done.stderr


def test_archive_path_with_a_backslash(project: Path, release: Path, tmp_path: Path) -> None:
    # sha256sum puts a backslash in front of the checksum of such a file. In Git Bash on Windows,
    # a user may well type the path as C:\...
    bash = available("bash")
    name = "ai-guidelines.tar.gz" if os.name == "nt" else "back\\slash.tar.gz"
    shutil.copy(release / "ai-guidelines.tar.gz", tmp_path / name)
    shutil.copy(release / "ai-guidelines.tar.gz.sha256", tmp_path / f"{name}.sha256")
    archive = str(tmp_path / name)
    assert "\\" in archive
    ok(bash.run(project, release / "install.sh", "--from", archive))
    assert (project / ".ai-guidelines/lock.json").is_file()


def test_install_in_a_project_without_python_installs_only_base(sh: Shell, tmp_path: Path, release: Path) -> None:
    put(tmp_path / "README.md", "# Empty\n")
    ok(sh.install(tmp_path, release))
    config = get(tmp_path / ".ai-guidelines/config.yml")
    assert "languages: []\n" in config and "frameworks: []\n" in config and "agents: []\n" in config
    assert not (tmp_path / ".ai-guidelines/rules/languages").exists()
    assert not (tmp_path / "CLAUDE.md").exists()
    assert "python.md" not in get(tmp_path / "AGENTS.md")


def test_detection_skips_dependencies_and_build_output(sh: Shell, tmp_path: Path, release: Path) -> None:
    for folder in ("node_modules/pkg", ".venv/lib", "build", "dist", "vendor/x"):
        (tmp_path / folder).mkdir(parents=True)
        put(tmp_path / folder / "module.py", "import fastapi\n")
    ok(sh.install(tmp_path, release))
    assert "languages: []\n" in get(tmp_path / ".ai-guidelines/config.yml")

    (tmp_path / "src" / "deep").mkdir(parents=True)
    put(tmp_path / "src" / "deep" / "tool.py", "print('found')\n")
    done = ok(sh.install(tmp_path, release))
    assert "PY was detected in this project but is not listed" in done.stderr


def test_install_twice_changes_nothing(sh: Shell, project: Path, release: Path) -> None:
    ok(sh.install(project, release, "--agents", "claude"))
    before = snapshot(project)
    ok(sh.install(project, release))
    ok(sh.apply(project))
    assert snapshot(project) == before


def test_existing_instructions_are_kept(sh: Shell, project: Path, release: Path) -> None:
    put(project / "AGENTS.md", "# Our project\n\nUse tabs.\n")
    put(project / "CLAUDE.md", "# Claude notes\n\nBe brief.\n")
    ok(sh.install(project, release, "--agents", "claude"))
    agents = get(project / "AGENTS.md")
    assert agents.startswith("# Our project\n\nUse tabs.\n\n<!-- ai-guidelines:start -->")
    assert get(project / "CLAUDE.md") == "# Claude notes\n\nBe brief.\n\n@AGENTS.md\n"

    put(project / "AGENTS.md", agents + "\nAfter the block.\n")
    ok(sh.apply(project))
    assert get(project / "AGENTS.md") == agents + "\nAfter the block.\n"


def test_windows_line_endings_are_kept(sh: Shell, project: Path, release: Path) -> None:
    put(project / "AGENTS.md", "# Our project\r\n\r\nUse tabs.\r\n")
    put(project / "CLAUDE.md", "# Claude notes\r\n")
    ok(sh.install(project, release, "--agents", "claude"))
    agents = get(project / "AGENTS.md")
    assert agents.startswith("# Our project\r\n\r\nUse tabs.\r\n\r\n<!-- ai-guidelines:start -->\r\n")
    assert agents.endswith("<!-- ai-guidelines:end -->\r\n") and "\n" not in agents.replace("\r\n", "")
    assert get(project / "CLAUDE.md") == "# Claude notes\r\n\r\n@AGENTS.md\r\n"

    # The block is found again and replaced, not added a second time.
    put(project / "AGENTS.md", agents + "After the block.\r\n")
    config = project / ".ai-guidelines/config.yml"
    put(config, get(config).replace("\n", "\r\n"))
    ok(sh.apply(project))
    ok(sh.install(project, release))
    assert get(project / "AGENTS.md") == agents + "After the block.\r\n"
    assert get(project / "CLAUDE.md") == "# Claude notes\r\n\r\n@AGENTS.md\r\n"


def test_other_bytes_in_agents_md_survive(sh: Shell, project: Path, release: Path) -> None:
    # Not valid UTF-8, and a last line without a line ending.
    (project / "AGENTS.md").write_bytes(b"# Caf\xe9 \xff\xfe\n\nna\xc3\xafve \xe2\x86\x92 text")
    ok(sh.install(project, release))
    assert (project / "AGENTS.md").read_bytes().startswith(b"# Caf\xe9 \xff\xfe\n\nna\xc3\xafve \xe2\x86\x92 text\n\n<!-- ai-guidelines:start -->\n")


def test_claude_md_that_already_imports_agents_md_is_left_alone(sh: Shell, project: Path, release: Path) -> None:
    put(project / "CLAUDE.md", "@AGENTS.md\n\nMy own notes.\n")
    ok(sh.install(project, release, "--agents", "claude"))
    assert get(project / "CLAUDE.md") == "@AGENTS.md\n\nMy own notes.\n"


@pytest.mark.parametrize(
    "text",
    [
        "<!-- ai-guidelines:start -->\nhalf a block\n",
        "<!-- ai-guidelines:end -->\n<!-- ai-guidelines:start -->\n",
        "<!-- ai-guidelines:start -->\n<!-- ai-guidelines:end -->\n<!-- ai-guidelines:start -->\n<!-- ai-guidelines:end -->\n",
    ],
    ids=["no end", "end before start", "two blocks"],
)
def test_damaged_markers_are_reported(sh: Shell, project: Path, release: Path, text: str) -> None:
    put(project / "AGENTS.md", text)
    done = sh.install(project, release)
    assert done.returncode == 1 and "markers are damaged" in done.stderr
    assert get(project / "AGENTS.md") == text


@pytest.mark.usefixtures("installed")
def test_update_with_the_installed_script(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    # The installed script replaces itself while it runs. Bash reads a script as it goes, so a
    # longer new version must not have its tail executed by the old one.
    newer = tmp_path / "newer"
    shutil.copytree(release / "ai-guidelines", newer)
    for vendored, tail in (("ai-guidelines.sh", "\necho LEAKED\n"), ("ai-guidelines.ps1", "\n'LEAKED'\n")):
        put(newer / vendored, get(newer / vendored) + tail)
    done = ok(sh.run(project, f".ai-guidelines/{sh.vendored}", "install", "--from", sh.path(newer)))
    assert "LEAKED" not in done.stdout
    assert "LEAKED" in get(project / ".ai-guidelines" / sh.vendored)
    assert not (project / ".ai-guidelines/ai-guidelines.sh.new").exists()


# --- overrides ---------------------------------------------------------------


@needs_targets
@pytest.mark.usefixtures("installed")
def test_overrides_appear_in_the_router(sh: Shell, project: Path, release: Path) -> None:
    set_overrides(
        project,
        f"  - rule: {MUST}\n"
        "    action: replace\n"
        "    with: Lint the code with Flake8.\n"
        '    reason: "The code base predates Ruff."\n'
        f"  - rule: {OTHER}\n"
        "    action: waive\n"
        "    reason: Generated code that is documented at its source.\n",
    )
    done = ok(sh.apply(project))
    assert "2 override(s) written to AGENTS.md" in done.stderr
    agents = get(project / "AGENTS.md")
    assert f"- **{MUST}** is replaced by: Lint the code with Flake8. Reason: The code base predates Ruff.\n" in agents
    assert f"- **{OTHER}** does not apply in this project. Reason: Generated code that is documented at its source.\n" in agents
    assert "\nNone.\n" not in agents
    # The vendored rule file itself is untouched.
    vendored = ".ai-guidelines/" + _OWNER[MUST].rel
    assert get(project / vendored) == get(release / "ai-guidelines" / _OWNER[MUST].rel)
    assert f"- **{MUST}** (must): " in get(project / vendored)

    # Installing again keeps the overrides.
    ok(sh.install(project, release))
    assert get(project / "AGENTS.md") == agents


@needs_targets
@pytest.mark.usefixtures("installed")
def test_override_text_is_copied_byte_for_byte(sh: Shell, project: Path, release: Path) -> None:
    set_overrides(project, f"  - rule: {OTHER}\n    action: waive\n    reason: 'Na\u00efve caf\u00e9 \u2192 \u65e5\u672c\u8a9e, 100% $HOME `x` \\n'\n")
    ok(sh.apply(project))
    assert f"- **{OTHER}** does not apply in this project. Reason: Na\u00efve caf\u00e9 \u2192 \u65e5\u672c\u8a9e, 100% $HOME `x` \\n\n" in get(project / "AGENTS.md")


@needs_targets
@pytest.mark.usefixtures("installed")
def test_configuration_saved_by_a_windows_editor_is_read(sh: Shell, project: Path, release: Path) -> None:
    set_overrides(project, f"  - rule: {OTHER}\n    action: waive\n    reason: Generated code.\n")
    config = project / ".ai-guidelines/config.yml"
    # A byte order mark and CRLF line endings, as Notepad and Windows PowerShell write them.
    config.write_bytes(b"\xef\xbb\xbf" + get(config).replace("\n", "\r\n").encode("utf-8"))
    ok(sh.apply(project))
    assert f"- **{OTHER}** does not apply in this project. Reason: Generated code.\n" in get(project / "AGENTS.md")


REFUSED = [
    ("unknown rule", f"  - rule: {UNKNOWN}\n    action: waive\n    reason: Because.\n", "has no such rule"),
    ("no reason", f"  - rule: {MUST}\n    action: waive\n", "gives no reason"),
    ("replace without text", f"  - rule: {MUST}\n    action: replace\n    reason: Because.\n", "needs 'with'"),
    ("waive with text", f"  - rule: {MUST}\n    action: waive\n    with: Something.\n    reason: Because.\n", "only for action replace"),
    ("unknown action", f"  - rule: {MUST}\n    action: ignore\n    reason: Because.\n", "must be waive or replace"),
    ("same rule twice", f"  - rule: {MUST}\n    action: waive\n    reason: A.\n  - rule: {MUST}\n    action: waive\n    reason: B.\n", "overridden twice"),
    ("unknown key", f"  - rule: {MUST}\n    action: waive\n    because: A.\n", "not understood"),
    ("no rule", "  - rule:\n    action: waive\n    reason: A.\n", "names no rule"),
]


@pytest.mark.usefixtures("installed")
@needs_targets
@pytest.mark.parametrize(("overrides", "message"), [case[1:] for case in REFUSED], ids=[case[0] for case in REFUSED])
def test_invalid_override_is_refused_and_nothing_changes(sh: Shell, project: Path, release: Path, overrides: str, message: str) -> None:
    set_overrides(project, overrides)
    before = snapshot(project)

    done = sh.apply(project)
    assert done.returncode == 2, done.stderr
    assert message in done.stderr
    assert snapshot(project) == before

    done = sh.install(project, release)
    assert done.returncode == 2 and message in done.stderr
    assert snapshot(project) == before


@needs_targets
def test_override_of_a_locked_rule_is_refused_and_nothing_changes(sh: Shell, project: Path, locked_release: Path) -> None:
    ok(sh.install(project, locked_release))
    set_overrides(project, f"  - rule: {MUST}\n    action: waive\n    reason: We use another linter.\n")
    before = snapshot(project)

    done = sh.apply(project)
    assert done.returncode == 2, done.stderr
    assert f"override of {MUST} refused: the rule is locked" in done.stderr
    assert snapshot(project) == before

    done = sh.install(project, locked_release)
    assert done.returncode == 2 and "the rule is locked" in done.stderr
    assert snapshot(project) == before


@needs_targets
def test_all_override_problems_are_reported_together(sh: Shell, project: Path, locked_release: Path) -> None:
    ok(sh.install(project, locked_release))
    set_overrides(project, f"  - rule: {MUST}\n    action: waive\n    reason: A.\n  - rule: NOPE-001\n    action: waive\n    reason: B.\n")
    done = sh.apply(project)
    assert done.returncode == 2
    assert f"{MUST} refused" in done.stderr and "NOPE-001 refused" in done.stderr and "2 problem(s)" in done.stderr


# --- configuration -----------------------------------------------------------


@pytest.mark.usefixtures("installed")
def test_framework_brings_its_language(sh: Shell, project: Path, release: Path) -> None:
    config = project / ".ai-guidelines/config.yml"
    put(config, get(config).replace("languages: [PY]", "languages: []"))
    ok(sh.apply(project))
    assert "languages/python.md" in get(project / "AGENTS.md")


@pytest.mark.usefixtures("installed")
def test_removing_a_framework_removes_its_route(sh: Shell, project: Path, release: Path) -> None:
    config = project / ".ai-guidelines/config.yml"
    put(config, get(config).replace("frameworks: [PY-FASTAPI]", "frameworks: []"))
    ok(sh.apply(project))
    agents = get(project / "AGENTS.md")
    assert "fastapi.md" not in agents and "languages/python.md" in agents


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("languages: [PY]", "languages: [COBOL]", "does not have: language:COBOL"),
        ("languages: [PY]", "languages: PY", "write languages as a list"),
        ("agents: []", "agents: [hal]", "unknown agent 'hal'"),
        ("overrides: []", "colour: blue", "unknown setting 'colour'"),
        ("overrides: []", "overrides: none", "write overrides as a list of items"),
        pytest.param("overrides: []", f"  - rule: {OTHER}", "an override outside the overrides list", marks=needs_targets),
        ("overrides: []", "    reason: Because.", "'reason' does not belong to an override"),
    ],
)
def test_invalid_configuration_is_refused(sh: Shell, project: Path, release: Path, old: str, new: str, message: str) -> None:
    config = project / ".ai-guidelines/config.yml"
    text = get(config)
    assert old in text
    put(config, text.replace(old, new))
    before = snapshot(project)
    done = sh.apply(project)
    assert done.returncode == 2 and message in done.stderr, done.stderr
    assert snapshot(project) == before


@pytest.mark.usefixtures("installed")
def test_agents_option_is_ignored_once_configured(sh: Shell, project: Path, release: Path) -> None:
    done = ok(sh.install(project, release, "--agents", "claude"))
    assert "--agents is ignored" in done.stderr
    assert not (project / "CLAUDE.md").exists()


def test_apply_needs_an_installation(sh: Shell, tmp_path: Path) -> None:
    done = sh.run(tmp_path, REPO / sh.installer, "apply")
    assert done.returncode == 1 and "run the installer first" in done.stderr


def test_help(sh: Shell, tmp_path: Path) -> None:
    done = ok(sh.run(tmp_path, REPO / sh.installer, "help"))
    assert "apply" in done.stdout and sh.vendored in done.stdout
    assert f"{sh.vendored} update" in done.stdout and f"{sh.vendored} check" in done.stdout
    assert f"{sh.vendored} hook [--remove]" in done.stdout


@pytest.mark.parametrize(
    ("args", "message"),
    [(("--colour", "blue"), "unknown option --colour"), (("--from",), "--from needs a path"), (("upgrade",), "unknown command upgrade")],
)
def test_unknown_arguments_are_refused(sh: Shell, tmp_path: Path, args: tuple[str, ...], message: str) -> None:
    done = sh.run(tmp_path, REPO / sh.installer, *args)
    assert done.returncode == 1 and message in done.stderr
    assert not (tmp_path / ".ai-guidelines").exists()


# --- check -------------------------------------------------------------------

VERSION = (REPO / "VERSION").read_text(encoding="utf-8").strip()
_MAJOR, _MINOR, _PATCH = (int(part) for part in VERSION.split("."))
NEXT_MINOR = f"{_MAJOR}.{_MINOR + 1}.0"
NEXT_MAJOR = f"{_MAJOR + 1}.0.0"  # from 1.0.0 on, so check enforces it
RUN = "update with: bash .ai-guidelines/ai-guidelines.sh update (PowerShell: .ai-guidelines/ai-guidelines.ps1 update)"


def day(offset: int) -> str:
    """The UTC date `offset` days from today, as check counts days."""
    return (datetime.now(UTC).date() + timedelta(days=offset)).isoformat()


def release_list(path: Path, latest: str, *rows: tuple[str, str, str, str]) -> Path:
    lines = ["format\t1", f"latest\t{latest}", *("\t".join(("release", *row)) for row in rows)]
    put(path, "\n".join(lines) + "\n")
    return path


def check(sh: Shell, project: Path, releases: Path | None) -> subprocess.CompletedProcess[str]:
    args = ("--releases", sh.path(releases)) if releases else ()
    return sh.run(project, f".ai-guidelines/{sh.vendored}", "check", *args)


def messages(done: subprocess.CompletedProcess[str]) -> list[str]:
    return [line.removeprefix("ai-guidelines: ") for line in done.stderr.splitlines()]


@pytest.mark.usefixtures("installed")
def test_check_passes_on_the_latest_release(sh: Shell, project: Path, release: Path) -> None:
    before = snapshot(project)
    done = ok(check(sh, project, release / "releases.tsv"))
    assert messages(done) == [f"version {VERSION} is the latest release", "check passed"]
    assert snapshot(project) == before


@pytest.mark.usefixtures("installed")
def test_check_warns_when_behind_on_a_minor_release(sh: Shell, project: Path, tmp_path: Path) -> None:
    listed = release_list(tmp_path / "r.tsv", NEXT_MINOR, (VERSION, day(-12), "-", "-"), (NEXT_MINOR, day(-1), "-", "-"))
    done = ok(check(sh, project, listed))
    assert messages(done) == [
        f"warning: version {VERSION} is behind the latest release, {NEXT_MINOR}; it was released 12 day(s) ago",
        RUN,
        "check passed",
    ]


@pytest.mark.usefixtures("installed")
def test_check_warns_inside_the_grace_period(sh: Shell, project: Path, tmp_path: Path) -> None:
    listed = release_list(tmp_path / "r.tsv", NEXT_MAJOR, (NEXT_MAJOR, day(-3), "7", "Safer rules."))
    done = ok(check(sh, project, listed))
    assert messages(done) == [
        f"warning: version {VERSION} is behind the latest release, {NEXT_MAJOR}",
        f"warning: version {NEXT_MAJOR} or later is required from {day(4)}: Safer rules.",
        RUN,
        "check passed",
    ]


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(("released", "grace"), [(-7, "7"), (-30, "7"), (0, "0")])
def test_check_fails_after_the_grace_period(sh: Shell, project: Path, tmp_path: Path, released: int, grace: str) -> None:
    later = f"{_MAJOR + 1}.1.0"
    listed = release_list(
        tmp_path / "r.tsv",
        later,
        (VERSION, day(-40), "-", "-"),
        (NEXT_MAJOR, day(released), grace, "Safer rules."),
        (later, day(0), "-", "-"),
    )
    done = check(sh, project, listed)
    assert done.returncode == 1, done.stderr
    assert messages(done) == [
        f"warning: version {VERSION} is behind the latest release, {later}; it was released 40 day(s) ago",
        f"error: version {NEXT_MAJOR} or later has been required since {day(released + int(grace))}: Safer rules.",
        RUN,
        "check failed: a required update is overdue",
    ]


@pytest.mark.usefixtures("installed")
def test_check_reports_the_overdue_release_among_several(sh: Shell, project: Path, tmp_path: Path) -> None:
    third = f"{_MAJOR + 2}.0.0"
    listed = release_list(
        tmp_path / "r.tsv", third, (NEXT_MAJOR, day(-20), "30", "Later deadline."), (third, day(-10), "0", "Urgent fix.")
    )
    done = check(sh, project, listed)
    assert done.returncode == 1
    assert f"error: version {third} or later has been required since {day(-10)}: Urgent fix." in messages(done)


@pytest.mark.skipif(_MAJOR != 0, reason="the installed version is not a pilot version")
@pytest.mark.usefixtures("installed")
def test_check_only_warns_about_pilot_versions(sh: Shell, project: Path, tmp_path: Path) -> None:
    listed = release_list(tmp_path / "r.tsv", NEXT_MINOR, (NEXT_MINOR, day(-30), "7", "Would be major."))
    done = ok(check(sh, project, listed))
    assert messages(done) == [
        f"warning: version {VERSION} is behind the latest release, {NEXT_MINOR}",
        f"warning: version {NEXT_MINOR} or later has been required since {day(-23)}: Would be major.",
        "warning: before version 1.0.0 of the guidelines this is a warning; from 1.0.0 on, check fails",
        RUN,
        "check passed",
    ]


@pytest.mark.skipif(_MAJOR != 0, reason="the installed version is not a pilot version")
@pytest.mark.usefixtures("installed")
def test_check_shows_when_it_starts_to_fail_after_a_pilot_deadline(sh: Shell, project: Path, tmp_path: Path) -> None:
    listed = release_list(
        tmp_path / "r.tsv",
        NEXT_MAJOR,
        (NEXT_MINOR, day(-30), "7", "Would be major."),
        (NEXT_MAJOR, day(-2), "7", "Safer rules."),
    )
    done = ok(check(sh, project, listed))
    assert messages(done) == [
        f"warning: version {VERSION} is behind the latest release, {NEXT_MAJOR}",
        f"warning: version {NEXT_MINOR} or later has been required since {day(-23)}: Would be major.",
        "warning: before version 1.0.0 of the guidelines this is a warning; from 1.0.0 on, check fails",
        f"warning: version {NEXT_MAJOR} or later is required from {day(5)}: Safer rules.",
        RUN,
        "check passed",
    ]


@pytest.mark.skipif(_MAJOR != 0, reason="the installed version is not a pilot version")
@pytest.mark.usefixtures("installed")
def test_check_shows_when_it_starts_to_fail_before_a_pilot_deadline(sh: Shell, project: Path, tmp_path: Path) -> None:
    listed = release_list(
        tmp_path / "r.tsv",
        NEXT_MAJOR,
        (NEXT_MINOR, day(-1), "7", "Would be major."),
        (NEXT_MAJOR, day(0), "14", "Safer rules."),
    )
    assert messages(ok(check(sh, project, listed)))[1:4] == [
        f"warning: version {NEXT_MINOR} or later is required from {day(6)}: Would be major.",
        "warning: before version 1.0.0 of the guidelines this is a warning; from 1.0.0 on, check fails",
        f"warning: version {NEXT_MAJOR} or later is required from {day(14)}: Safer rules.",
    ]


@pytest.mark.usefixtures("installed")
def test_check_ignores_required_releases_that_are_installed(sh: Shell, project: Path, tmp_path: Path) -> None:
    listed = release_list(tmp_path / "r.tsv", VERSION, (VERSION, day(-100), "0", "Installed already."))
    assert messages(ok(check(sh, project, listed))) == [f"version {VERSION} is the latest release", "check passed"]
    newer_install = release_list(tmp_path / "old.tsv", "0.0.1", ("0.0.1", day(-100), "0", "Old."))
    if VERSION != "0.0.1":
        assert messages(ok(check(sh, project, newer_install)))[0] == f"version {VERSION} is newer than the latest release, 0.0.1"


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    "text",
    [
        "format\t2\nlatest\t9.0.0\n",
        "format\t1\nlatest\tnine\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-02-30\t7\tNo such day.\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-01-01\tseven\tBad grace.\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-01-01\t0\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-01-01\t0\t\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-01-01\t0\t-\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-01-01\t0\tUrgent.\textra\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t2026-01-01\t-\tA reason without a grace period.\n",
        "format\t1\nlatest\t9.0.0\nrelease\t9.0.0\t\t0\tNo date.\n",
        "format\t1\textra\nlatest\t9.0.0\n",
        "format\t1\nlatest\t0.0.1\nrelease\t0.0.1\t2026-01-01\t-\t-\nrelease\t9.0.0\t2026-01-01\t0\tNewer than latest.\n",
        "<html>Not found</html>\n",
    ],
)
def test_check_cannot_read_a_strange_release_list(sh: Shell, project: Path, tmp_path: Path, text: str) -> None:
    put(tmp_path / "r.tsv", text)
    done = ok(check(sh, project, tmp_path / "r.tsv"))
    assert messages(done) == [
        "warning: could not check for a newer release: the release list is not in a form this version understands",
        "check passed",
    ]


@pytest.mark.usefixtures("installed")
def test_check_skips_rows_of_later_formats(sh: Shell, project: Path, tmp_path: Path) -> None:
    put(tmp_path / "r.tsv", f"format\t1\nlatest\t{VERSION}\nnews\tsomething new\nrelease\t{VERSION}\t{day(-1)}\t-\t-\n")
    assert messages(ok(check(sh, project, tmp_path / "r.tsv")))[0] == f"version {VERSION} is the latest release"


@pytest.mark.usefixtures("installed")
def test_check_reports_changed_missing_and_added_files(sh: Shell, project: Path, release: Path) -> None:
    rules = project / ".ai-guidelines" / "rules"
    installed_rules = sorted(rules.rglob("*.md"))
    changed, missing = installed_rules[0], installed_rules[-1]
    put(changed, get(changed) + "- Also do this.\n")
    missing.unlink()
    put(rules / "local.md", "# Our own rules\n")
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    shown = messages(done)
    # In the order of lock.json, which sorts the paths byte by byte.
    assert sorted(shown[:2]) == sorted([
        f"{changed.relative_to(project).as_posix()} was changed after it was installed",
        f"{missing.relative_to(project).as_posix()} is missing",
    ])
    assert shown[2:4] == [
        ".ai-guidelines/rules/local.md was not installed by the guidelines",
        f"put project-specific changes in .ai-guidelines/config.yml, and restore the installed files with: bash .ai-guidelines/ai-guidelines.sh update --version {VERSION} (PowerShell: .ai-guidelines/ai-guidelines.ps1 update --version {VERSION})",
    ]
    assert shown[-2:] == [f"version {VERSION} is the latest release", "check failed: 3 problem(s) in the installation"]


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("name", ["VERSION", "rules.tsv"])
def test_check_reports_a_missing_release_table(sh: Shell, project: Path, release: Path, name: str) -> None:
    (project / ".ai-guidelines" / "release" / name).unlink()
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    shown = messages(done)
    assert shown[0] == f".ai-guidelines/release/{name} is missing"
    assert shown[-1] == "check failed: 1 problem(s) in the installation"
    (project / ".ai-guidelines" / "lock.json").unlink()
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2
    assert messages(done)[-2:] == [f".ai-guidelines/release/{name} is missing", "check failed: 2 problem(s) in the installation"]


def _symlink(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("this machine does not allow symbolic links")


@pytest.mark.usefixtures("installed")
def test_check_does_not_follow_links(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    rules = project / ".ai-guidelines" / "rules"
    put(tmp_path / "outside.md", "# Elsewhere\n")
    _symlink(rules / "linked.md", tmp_path / "outside.md")
    (tmp_path / "folder").mkdir()
    put(tmp_path / "folder" / "more.md", "# More\n")
    _symlink(rules / "folder", tmp_path / "folder")
    replaced = sorted(rules.rglob("*.md"))[0]
    copy = tmp_path / "copy.md"
    copy.write_bytes(replaced.read_bytes())
    replaced.unlink()
    _symlink(replaced, copy)
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    shown = messages(done)
    assert f"{replaced.relative_to(project).as_posix()} was changed after it was installed" in shown
    assert ".ai-guidelines/rules/folder was not installed by the guidelines" in shown
    assert ".ai-guidelines/rules/linked.md was not installed by the guidelines" in shown
    assert shown[-1] == "check failed: 3 problem(s) in the installation"


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes on this machine")
@pytest.mark.usefixtures("installed")
def test_check_does_not_read_a_named_pipe(sh: Shell, project: Path, release: Path) -> None:
    pipe = project / ".ai-guidelines" / "rules" / "languages" / "python.md"
    pipe.unlink()
    os.mkfifo(pipe)
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    assert messages(done)[0] == ".ai-guidelines/rules/languages/python.md was changed after it was installed"


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes on this machine")
@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("name", ["config.yml", "AGENTS.md", "releases.tsv"])
def test_check_does_not_read_other_named_pipes(sh: Shell, project: Path, tmp_path: Path, name: str) -> None:
    path = {"config.yml": project / ".ai-guidelines" / "config.yml", "AGENTS.md": project / "AGENTS.md"}.get(name, tmp_path / name)
    if path.exists():
        path.unlink()
    os.mkfifo(path)
    done = check(sh, project, tmp_path / "releases.tsv")
    shown = messages(done)
    if name == "config.yml":
        assert done.returncode == 2 and shown == [
            ".ai-guidelines/config.yml is missing; restore it, or run the installer to write a new one"
        ]
    elif name == "AGENTS.md":
        assert done.returncode == 2 and shown[0].startswith("AGENTS.md: the managed block is not what")
    else:
        assert done.returncode == 0 and shown[0] == f"warning: could not check for a newer release: could not read {sh.path(path)}"


@pytest.mark.skipif(os.name == "nt", reason="PowerShell on Windows does not need find")
@pytest.mark.usefixtures("installed")
def test_check_needs_find(sh: Shell, project: Path, tmp_path: Path) -> None:
    # Everything check runs, except find. A named pipe it could not recognise without find is
    # there too, so check must stop before it reads anything.
    tools = tmp_path / "bin"
    tools.mkdir()
    for name in ("mktemp", "rm", "sort", "date", "sha256sum", "shasum", "curl"):
        found = shutil.which(name)
        if found:
            (tools / name).symlink_to(found)
    config = project / ".ai-guidelines" / "config.yml"
    config.unlink()
    os.mkfifo(config)
    assert sh.program is not None
    command = [sh.program, *sh.prefix, f".ai-guidelines/{sh.vendored}", "check"]
    done = subprocess.run(
        command, cwd=project, capture_output=True, text=True, env={**os.environ, "PATH": str(tools)}, timeout=300
    )
    assert done.returncode == 1, done.stderr
    assert messages(done) == ["find is needed and is not on the path"]


@pytest.mark.skipif(os.name == "nt", reason="PowerShell on Windows does not need find")
@pytest.mark.usefixtures("installed")
def test_check_stops_when_find_fails(sh: Shell, project: Path, tmp_path: Path) -> None:
    tools = tmp_path / "bin"
    tools.mkdir()
    for name in ("mktemp", "rm", "sort", "date", "sha256sum", "shasum", "curl"):
        found = shutil.which(name)
        if found:
            (tools / name).symlink_to(found)
    # A find that fails: `false`, linked rather than a script, which /tmp may not let run.
    failing = shutil.which("false")
    assert failing is not None
    (tools / "find").symlink_to(failing)
    pipe = project / ".ai-guidelines" / "rules" / "languages" / "python.md"
    pipe.unlink()
    os.mkfifo(pipe)
    assert sh.program is not None
    command = [sh.program, *sh.prefix, f".ai-guidelines/{sh.vendored}", "check"]
    done = subprocess.run(
        command, cwd=project, capture_output=True, text=True, env={**os.environ, "PATH": str(tools)}, timeout=300
    )
    assert done.returncode == 1, done.stderr
    # The failing find may print something of its own first.
    assert messages(done)[-1] == "could not tell which files are regular: find failed"


@pytest.mark.skipif(os.name == "nt", reason="PowerShell on Windows does not need find")
@pytest.mark.usefixtures("installed")
def test_check_passes_when_find_fails_only_for_the_release_list(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    # A find that fails only when asked about the release list; the installed files and the
    # configuration are still classified.
    real = shutil.which("find")
    assert real is not None
    tools = tmp_path / "bin"
    tools.mkdir()
    put(tools / "find", f'#!/bin/sh\ncase "$*" in *releases-list.tsv*) exit 1 ;; esac\nexec {real} "$@"\n')
    (tools / "find").chmod(0o755)
    try:
        runs = subprocess.run([str(tools / "find"), str(tmp_path), "-prune"], capture_output=True).returncode == 0
    except OSError:
        runs = False
    if not runs:
        pytest.skip("the temporary directory does not let scripts run")
    listed = release_list(tmp_path / "releases-list.tsv", VERSION, (VERSION, day(-1), "-", "-"))
    assert sh.program is not None
    command = [sh.program, *sh.prefix, f".ai-guidelines/{sh.vendored}", "check", "--releases", sh.path(listed)]
    path = os.pathsep.join([str(tools), os.environ.get("PATH", "")])
    done = subprocess.run(command, cwd=project, capture_output=True, text=True, env={**os.environ, "PATH": path}, timeout=300)
    assert done.returncode == 0, done.stderr
    assert messages(done)[-1] == "check passed"


@pytest.mark.usefixtures("installed")
def test_check_wants_a_real_lock_file(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    lock = project / ".ai-guidelines" / "lock.json"
    moved = tmp_path / "lock.json"
    moved.write_bytes(lock.read_bytes())
    lock.unlink()
    _symlink(lock, moved)
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    assert messages(done)[0] == ".ai-guidelines/lock.json is not a regular file"


@pytest.mark.usefixtures("installed")
def test_check_wants_the_configuration_of_an_installation(sh: Shell, project: Path, release: Path) -> None:
    (project / ".ai-guidelines" / "config.yml").unlink()
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2
    assert messages(done) == [".ai-guidelines/config.yml is missing; restore it, or run the installer to write a new one"]


@pytest.mark.usefixtures("installed")
def test_check_tells_line_endings_apart(sh: Shell, project: Path, release: Path) -> None:
    # A checkout that converted the line endings of the installed files has changed them.
    path = project / ".ai-guidelines" / "release" / "VERSION"
    put(path, get(path).replace("\n", "\r\n"))
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2 and ".ai-guidelines/release/VERSION was changed after it was installed" in messages(done)


@pytest.mark.usefixtures("installed")
def test_check_needs_the_lock_file(sh: Shell, project: Path, release: Path) -> None:
    (project / ".ai-guidelines" / "lock.json").unlink()
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2 and messages(done)[0] == ".ai-guidelines/lock.json is missing"


@needs_targets
@pytest.mark.usefixtures("installed")
def test_check_refuses_invalid_overrides(sh: Shell, project: Path, release: Path) -> None:
    set_overrides(project, f"  - rule: {UNKNOWN}\n    action: waive\n    reason: Old code.\n  - rule: {MUST}\n    action: waive\n")
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    shown = messages(done)
    assert f".ai-guidelines/config.yml line 23: override of {UNKNOWN} refused: version {VERSION} has no such rule" in shown
    assert f".ai-guidelines/config.yml line 26: override of {MUST} refused: it gives no reason" in shown
    assert shown[-1] == "check failed: 3 problem(s) in the installation"


def test_check_refuses_an_override_of_a_locked_rule(sh: Shell, project: Path, locked_release: Path) -> None:
    ok(sh.install(project, locked_release))
    set_overrides(project, f"  - rule: {MUST}\n    action: waive\n    reason: Not for us.\n")
    done = check(sh, project, locked_release / "releases.tsv")
    assert done.returncode == 2
    assert f"override of {MUST} refused: the rule is locked and cannot be overridden" in done.stderr


@needs_targets
@pytest.mark.usefixtures("installed")
def test_check_wants_the_configuration_applied(sh: Shell, project: Path, release: Path) -> None:
    set_overrides(project, f"  - rule: {OTHER}\n    action: waive\n    reason: Not for us.\n")
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2
    assert messages(done)[0] == (
        "AGENTS.md: the managed block is not what .ai-guidelines/config.yml gives; apply it with: "
        "bash .ai-guidelines/ai-guidelines.sh apply (PowerShell: .ai-guidelines/ai-guidelines.ps1 apply)"
    )
    ok(sh.apply(project))
    ok(check(sh, project, release / "releases.tsv"))
    # Line endings of AGENTS.md do not matter, edits inside the block do.
    agents = project / "AGENTS.md"
    put(agents, get(agents).replace("\n", "\r\n"))
    ok(check(sh, project, release / "releases.tsv"))
    put(agents, get(agents).replace("<!-- ai-guidelines:start -->\r\n", "<!-- ai-guidelines:start -->\r\nAlso this.\r\n"))
    assert check(sh, project, release / "releases.tsv").returncode == 2


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("damage", ["twice", "no end", "end first"])
def test_check_reports_damaged_markers(sh: Shell, project: Path, release: Path, damage: str) -> None:
    agents = project / "AGENTS.md"
    text = get(agents)
    block = text[text.index("<!-- ai-guidelines:start -->") :]
    if damage == "twice":
        put(agents, text + "\n" + block)
    elif damage == "no end":
        put(agents, text.replace("<!-- ai-guidelines:end -->\n", ""))
    else:
        put(agents, "<!-- ai-guidelines:end -->\n" + text)
    done = check(sh, project, release / "releases.tsv")
    assert done.returncode == 2, done.stderr
    assert messages(done)[0] == (
        "AGENTS.md: the ai-guidelines markers are damaged; repair or remove them, then apply .ai-guidelines/config.yml "
        "with: bash .ai-guidelines/ai-guidelines.sh apply (PowerShell: .ai-guidelines/ai-guidelines.ps1 apply)"
    )


def test_check_needs_an_installation(sh: Shell, tmp_path: Path) -> None:
    done = sh.run(tmp_path, REPO / sh.installer, "check")
    assert done.returncode == 1 and ".ai-guidelines/config.yml not found; run the installer first" in done.stderr


@pytest.mark.usefixtures("installed")
def test_check_options(sh: Shell, project: Path, tmp_path: Path) -> None:
    done = ok(check(sh, project, tmp_path / "absent.tsv"))
    assert messages(done) == [
        f"warning: could not check for a newer release: could not read {sh.path(tmp_path / 'absent.tsv')}",
        "check passed",
    ]
    done = sh.run(project, f".ai-guidelines/{sh.vendored}", "check", "--version", "1.0.0")
    assert done.returncode == 1 and messages(done) == ["unknown option --version for check"]

# --- update ------------------------------------------------------------------


def newer_release(release: Path, folder: Path, version: str) -> Path:
    """The payload of `release` under another version number."""
    payload = folder / "ai-guidelines"
    shutil.copytree(release / "ai-guidelines", payload)
    put(payload / "VERSION", version + "\n")
    return payload


def update(sh: Shell, project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return sh.run(project, f".ai-guidelines/{sh.vendored}", "update", *args)


@pytest.mark.usefixtures("installed")
def test_update_moves_to_the_newer_release(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    config = get(project / ".ai-guidelines" / "config.yml")
    payload = newer_release(release, tmp_path / "newer", NEXT_MINOR)
    done = ok(update(sh, project, "--from", sh.path(payload)))
    shown = messages(done)
    assert shown[0] == f"version {NEXT_MINOR} is in place"
    assert shown[-1] == f"updated from version {VERSION} to {NEXT_MINOR}"
    assert json.loads(get(project / ".ai-guidelines" / "lock.json"))["version"] == NEXT_MINOR
    assert get(project / ".ai-guidelines" / "config.yml") == config
    listed = release_list(tmp_path / "r.tsv", NEXT_MINOR, (VERSION, day(-9), "-", "-"), (NEXT_MINOR, day(-1), "-", "-"))
    assert messages(ok(check(sh, project, listed)))[-2:] == [f"version {NEXT_MINOR} is the latest release", "check passed"]


@pytest.mark.usefixtures("installed")
def test_update_to_the_installed_version(sh: Shell, project: Path, release: Path) -> None:
    before = snapshot(project)
    done = ok(update(sh, project, "--from", sh.path(release / "ai-guidelines")))
    assert messages(done)[-1] == f"version {VERSION} was installed already"
    assert snapshot(project) == before


@pytest.mark.usefixtures("installed")
def test_update_restores_edited_files(sh: Shell, project: Path, release: Path) -> None:
    before = snapshot(project)
    edited = sorted((project / ".ai-guidelines" / "rules").rglob("*.md"))[0]
    put(edited, get(edited) + "- Our own rule.\n")
    ok(update(sh, project, "--from", sh.path(release / "ai-guidelines")))
    assert snapshot(project) == before


@needs_targets
@pytest.mark.usefixtures("installed")
def test_update_refuses_overrides_the_new_release_does_not_allow(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    set_overrides(project, f"  - rule: {OTHER}\n    action: waive\n    reason: Not for us.\n")
    ok(sh.apply(project))
    before = snapshot(project)
    payload = newer_release(release, tmp_path / "newer", NEXT_MINOR)
    rules = get(payload / "rules.tsv").splitlines(keepends=True)
    put(payload / "rules.tsv", "".join(line for line in rules if not line.startswith(f"{OTHER}\t")))
    done = update(sh, project, "--from", sh.path(payload))
    assert done.returncode == 2, done.stderr
    assert f"override of {OTHER} refused: version {NEXT_MINOR} has no such rule" in done.stderr
    assert snapshot(project) == before


def test_update_needs_an_installation(sh: Shell, tmp_path: Path, release: Path) -> None:
    done = sh.run(tmp_path, REPO / sh.installer, "update", "--from", sh.path(release / "ai-guidelines"))
    assert done.returncode == 1 and ".ai-guidelines/config.yml not found; run the installer first" in done.stderr
    assert not (tmp_path / ".ai-guidelines").exists()


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--agents", "claude"), "update keeps the agents in .ai-guidelines/config.yml; edit that file to change them"),
        (("--colour", "blue"), "unknown option --colour for update"),
        (("--from",), "--from needs a value"),
    ],
)
def test_update_options(sh: Shell, project: Path, args: tuple[str, ...], message: str) -> None:
    before = snapshot(project)
    done = update(sh, project, *args)
    assert done.returncode == 1 and messages(done) == [message]
    assert snapshot(project) == before


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("damage", ["missing", "crlf", "pipe", "corrupted", "unreadable"])
def test_update_reports_the_version_of_a_damaged_installation(
    sh: Shell, project: Path, release: Path, damage: str
) -> None:
    version = project / ".ai-guidelines" / "release" / "VERSION"
    version.unlink()
    if damage == "crlf":
        put(version, VERSION + "\r\n")
    elif damage == "corrupted":
        put(version, "corrupted\n")
    elif damage == "unreadable":
        put(version, VERSION + "\n")
        version.chmod(0)
        if os.access(version, os.R_OK):
            version.chmod(0o644)
            pytest.skip("this machine lets the file be read anyway")
    elif damage == "pipe":
        if not hasattr(os, "mkfifo"):
            pytest.skip("no named pipes on this machine")
        os.mkfifo(version)
    done = ok(update(sh, project, "--from", sh.path(release / "ai-guidelines")))
    assert messages(done)[-1] == f"version {VERSION} was installed already"
    ok(check(sh, project, release / "releases.tsv"))


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes on this machine")
@pytest.mark.usefixtures("installed")
def test_update_does_not_read_a_named_pipe_as_configuration(sh: Shell, project: Path, release: Path) -> None:
    config = project / ".ai-guidelines" / "config.yml"
    config.unlink()
    os.mkfifo(config)
    done = update(sh, project, "--from", sh.path(release / "ai-guidelines"))
    assert done.returncode == 1
    assert messages(done) == [".ai-guidelines/config.yml not found; run the installer first"]


# --- pre-push hook -----------------------------------------------------------

GIT = shutil.which("git")
needs_git = pytest.mark.skipif(GIT is None, reason="git is not on this machine")
HOOK_HEAD = (
    "#!/bin/sh\n"
    "# Written by AI Guidelines: runs its check before every push.\n"
    "# Remove it with: bash .ai-guidelines/ai-guidelines.sh hook --remove"
    " (PowerShell: .ai-guidelines/ai-guidelines.ps1 hook --remove)\n"
    "# Skip it once with: git push --no-verify\n"
)


def git(where: Path, *args: str) -> subprocess.CompletedProcess[str]:
    assert GIT is not None
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
        "GIT_CEILING_DIRECTORIES": str(where.parent),
    }
    return subprocess.run([GIT, *args], cwd=where, capture_output=True, text=True, env=env, timeout=300)


def hook(sh: Shell, project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    assert sh.program is not None
    command = [sh.program, *sh.prefix, f".ai-guidelines/{sh.vendored}", "hook", *args]
    # Keep git from finding a repository above the temporary folder.
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(project.parent.parent)}
    return subprocess.run(command, cwd=project, capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_blocks_a_push_that_check_refuses(sh: Shell, project: Path, release: Path, tmp_path: Path) -> None:
    repository = project.parent
    ok(git(repository, "init", "-q"))
    done = ok(hook(sh, project))
    assert messages(done) == [
        "wrote the pre-push hook ../.git/hooks/pre-push: it runs check before every push",
        "skip it once with: git push --no-verify",
    ]
    written = repository / ".git" / "hooks" / "pre-push"
    assert get(written) == HOOK_HEAD + "cd './project' || exit 1\nexec bash .ai-guidelines/ai-guidelines.sh check\n"
    if os.name != "nt":
        assert written.stat().st_mode & 0o111 == 0o111

    remote = tmp_path / "remote.git"
    ok(git(tmp_path, "init", "-q", "--bare", str(remote)))
    ok(git(repository, "add", "-A"))
    ok(git(repository, "commit", "-q", "-m", "Install the guidelines"))
    edited = sorted((project / ".ai-guidelines" / "rules").rglob("*.md"))[0]
    put(edited, get(edited) + "- Our own rule.\n")
    pushed = git(repository, "push", "-q", str(remote), "HEAD:refs/heads/main")
    assert pushed.returncode != 0, pushed.stderr
    assert "was changed after it was installed" in pushed.stderr
    ok(update(sh, project, "--from", sh.path(release / "ai-guidelines")))
    pushed = ok(git(repository, "push", "-q", str(remote), "HEAD:refs/heads/main"))
    assert "check passed" in pushed.stderr


@needs_git
@pytest.mark.parametrize(
    ("folder", "line"),
    [
        ("-it's here", "cd './-it'\\''s here' || exit 1"),
        pytest.param("two\nlines", "cd './two\nlines' || exit 1", marks=pytest.mark.skipif(os.name == "nt", reason="no line breaks in Windows names")),
    ],
    ids=["dash-and-quote", "line-break"],
)
def test_hook_goes_to_the_project_folder(sh: Shell, release: Path, tmp_path: Path, folder: str, line: str) -> None:
    repository = tmp_path / "repository"
    project = repository / folder
    shutil.copytree(PROJECT, project)
    ok(git(repository, "init", "-q"))
    ok(sh.install(project, release))
    ok(hook(sh, project))
    written = repository / ".git" / "hooks" / "pre-push"
    assert get(written) == HOOK_HEAD + line + "\nexec bash .ai-guidelines/ai-guidelines.sh check\n"
    # The hook runs from the top folder, as git starts it, and reaches check in the project, also
    # when CDPATH names a folder of the same name.
    decoy = tmp_path / "decoy"
    (decoy / folder).mkdir(parents=True)
    bash = SHELLS["bash"].program or shutil.which("sh")
    assert bash is not None
    env = {**os.environ, "CDPATH": str(decoy)}
    done = subprocess.run([bash, str(written)], cwd=repository, capture_output=True, text=True, env=env, timeout=300)
    assert done.returncode == 0, done.stderr
    assert "check passed" in done.stderr


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_at_the_top_of_the_repository_and_in_a_hooks_path(sh: Shell, project: Path) -> None:
    ok(git(project, "init", "-q"))
    ok(git(project, "config", "core.hooksPath", "-our hooks"))
    done = ok(hook(sh, project))
    assert messages(done)[0] == "wrote the pre-push hook -our hooks/pre-push: it runs check before every push"
    written = project / "-our hooks" / "pre-push"
    assert get(written) == HOOK_HEAD + "exec bash .ai-guidelines/ai-guidelines.sh check\n"
    again = ok(hook(sh, project))
    assert messages(again) == messages(done)
    assert sorted(path.name for path in written.parent.iterdir()) == ["pre-push"]
    done = ok(hook(sh, project, "--remove"))
    assert messages(done) == ["removed the pre-push hook -our hooks/pre-push"]
    assert not written.exists()
    # A folder named - is a folder, not the previous one.
    ok(git(project, "config", "core.hooksPath", "-"))
    done = ok(hook(sh, project))
    assert messages(done)[0] == "wrote the pre-push hook -/pre-push: it runs check before every push"
    assert get(project / "-" / "pre-push").startswith(HOOK_HEAD)
    done = ok(hook(sh, project, "--remove"))
    assert messages(done) == ["removed the pre-push hook -/pre-push"]
    assert not (project / "-" / "pre-push").exists()


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("link/../../hooks/pre-push", "../hooks/pre-push"),
        ("-/pre-push", "-/pre-push"),
        (".git/./hooks/pre-push", ".git/hooks/pre-push"),
        ("../../x/pre-push", "../../x/pre-push"),
        ("a/..", "."),
        ("/a/b/../c/pre-push", "/a/c/pre-push"),
        ("/../hooks/pre-push", "/hooks/pre-push"),
        ("C:/a/./b/../pre-push", "C:/a/pre-push"),
        ("C:/../hooks/pre-push", "C:/hooks/pre-push"),
        ("//server/share/../hooks/pre-push", "//server/share/hooks/pre-push"),
        ("//server/share/a/../../hooks/pre-push", "//server/share/hooks/pre-push"),
    ],
)
def test_bash_takes_dots_away_by_name_as_windows_does(path: str, expected: str) -> None:
    # On Windows the Bash installer resolves the hook's path the way Git for Windows does.
    bash = SHELLS["bash"].program
    if bash is None:
        pytest.skip("bash is not on this machine")
    text = (REPO / "install.sh").read_text(encoding="utf-8")
    function = re.search(r"^by_name\(\) \{.*?^\}$", text, re.MULTILINE | re.DOTALL)
    assert function is not None
    script = f'set -euo pipefail\n{function[0]}\nby_name "$1"\nprintf %s "$BY_NAME"\n'
    done = subprocess.run([bash, "-c", script, "by_name", path], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert done.stdout == expected


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_goes_where_git_looks_through_links(sh: Shell, project: Path, tmp_path: Path) -> None:
    # link -> alias/deeper, alias -> external/nested. Git follows the links before the .. after
    # them, so it looks in external/hooks; Git for Windows takes .. away by name first.
    (tmp_path / "external" / "nested" / "deeper").mkdir(parents=True)
    _symlink(project / "alias", tmp_path / "external" / "nested")
    _symlink(project / "link", Path("alias") / "deeper")
    put(project / "file", "not a folder\n")
    ok(git(project, "init", "-q"))
    ok(git(project, "config", "core.hooksPath", "link/../../hooks"))
    by_name = Path(os.path.normpath(project / "link" / ".." / ".." / "hooks"))
    through_links = tmp_path / "external" / "hooks"
    expected, other = (by_name, through_links) if os.name == "nt" else (through_links, by_name)
    done = ok(hook(sh, project))
    assert messages(done)[0] == "wrote the pre-push hook link/../../hooks/pre-push: it runs check before every push"
    assert get(expected / "pre-push").startswith(HOOK_HEAD)
    assert not other.exists()
    # Git finds the hook there and runs it. Git for Windows then starts it through sh, which
    # follows the link and does not reach it, so a push fails instead of skipping the check.
    ran = git(project, "hook", "run", "pre-push")
    if "is not a git command" not in ran.stderr:
        assert "cannot find a hook" not in ran.stderr, ran.stderr
        if os.name == "nt":
            assert ran.returncode == 127, ran.stderr
            assert "pre-push: No such file or directory" in ran.stderr, ran.stderr
        else:
            assert ran.returncode == 0 and "check passed" in ran.stderr, ran.stderr
    ok(hook(sh, project, "--remove"))
    assert not (expected / "pre-push").exists()
    # A path through a file leads nowhere, except on Windows, where file/.. is taken away first.
    ok(git(project, "config", "core.hooksPath", "file/../hooks"))
    done = hook(sh, project)
    if os.name == "nt":
        assert done.returncode == 0, done.stderr
        assert get(project / "hooks" / "pre-push").startswith(HOOK_HEAD)
        ok(hook(sh, project, "--remove"))
    else:
        assert done.returncode == 1 and messages(done)[-1] == "could not write the pre-push hook file/../hooks/pre-push"
        assert not (project / "hooks").exists()
        done = ok(hook(sh, project, "--remove"))
        assert messages(done) == ["there is no pre-push hook to remove"]


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_leaves_another_hook_alone(sh: Shell, project: Path) -> None:
    ok(git(project, "init", "-q"))
    theirs = project / ".git" / "hooks" / "pre-push"
    put(theirs, "#!/bin/sh\nexec make lint\n")
    done = hook(sh, project)
    assert done.returncode == 1
    assert messages(done) == [
        ".git/hooks/pre-push exists and was not written by AI Guidelines; "
        "call bash .ai-guidelines/ai-guidelines.sh check from it, or remove it first"
    ]
    done = hook(sh, project, "--remove")
    assert done.returncode == 1
    assert messages(done) == [".git/hooks/pre-push was not written by AI Guidelines; it is left as it is"]
    assert get(theirs) == "#!/bin/sh\nexec make lint\n"


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_does_not_follow_links(sh: Shell, project: Path, tmp_path: Path) -> None:
    ok(git(project, "init", "-q"))
    hooks = project / ".git" / "hooks"
    # A link where the hook is staged before it is moved into place is not written through.
    victim = tmp_path / "victim"
    put(victim, "untouched\n")
    _symlink(hooks / "pre-push.new", victim)
    ok(hook(sh, project))
    assert get(victim) == "untouched\n"
    # A link to a hook AI Guidelines wrote is not one AI Guidelines wrote.
    elsewhere = tmp_path / "elsewhere"
    (hooks / "pre-push").rename(elsewhere)
    _symlink(hooks / "pre-push", elsewhere)
    done = hook(sh, project)
    assert done.returncode == 1 and "exists and was not written by AI Guidelines" in messages(done)[0]
    done = hook(sh, project, "--remove")
    assert done.returncode == 1 and messages(done) == [".git/hooks/pre-push was not written by AI Guidelines; it is left as it is"]
    assert (hooks / "pre-push").is_symlink() and get(elsewhere).startswith(HOOK_HEAD)


@needs_git
@pytest.mark.skipif(os.name == "nt", reason="PowerShell does not run chmod on Windows")
@pytest.mark.parametrize(("tool", "change"), [("chmod", "swapped"), ("chmod", "folder"), ("ln", "folder")])
@pytest.mark.usefixtures("installed")
def test_hook_looks_again_before_it_writes(sh: Shell, project: Path, tmp_path: Path, tool: str, change: str) -> None:
    # A chmod or ln that changes what is at the hook's place while the new hook is staged or linked.
    if tool == "ln" and sh.name != "bash":
        pytest.skip("only the Bash installer runs ln")
    ok(git(project, "init", "-q"))
    hooks = project / ".git" / "hooks"
    if change == "swapped":
        ok(hook(sh, project))
        meanwhile = f"printf '#!/bin/sh\\nexec make lint\\n' > '{hooks / 'pre-push'}'"
    else:
        meanwhile = f"mkdir '{hooks / 'pre-push'}'"
    real = shutil.which(tool)
    assert real is not None and sh.program is not None
    tools = tmp_path / "bin"
    tools.mkdir()
    for name, text in (("probe", "#!/bin/sh\nexit 0\n"), (tool, f'#!/bin/sh\n{meanwhile}\nexec {real} "$@"\n')):
        put(tools / name, text)
        (tools / name).chmod(0o755)
    try:
        runs = subprocess.run([str(tools / "probe")], capture_output=True).returncode == 0
    except OSError:
        runs = False
    if not runs:
        pytest.skip("the temporary directory does not let scripts run")
    command = [sh.program, *sh.prefix, f".ai-guidelines/{sh.vendored}", "hook"]
    path = os.pathsep.join([str(tools), os.environ.get("PATH", "")])
    env = {**os.environ, "PATH": path, "GIT_CEILING_DIRECTORIES": str(project.parent.parent)}
    done = subprocess.run(command, cwd=project, capture_output=True, text=True, env=env, timeout=300)
    assert done.returncode == 1
    assert messages(done)[-1].startswith(".git/hooks/pre-push exists and was not written by AI Guidelines")
    if change == "swapped":
        assert get(hooks / "pre-push") == "#!/bin/sh\nexec make lint\n"
    else:
        assert (hooks / "pre-push").is_dir() and list((hooks / "pre-push").iterdir()) == []
    assert sorted(entry.name for entry in hooks.iterdir() if entry.name.startswith("pre-push.") and entry.suffix != ".sample") == []


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_with_a_nul_in_its_mark_is_not_ours(sh: Shell, project: Path) -> None:
    ok(git(project, "init", "-q"))
    ok(hook(sh, project))
    written = project / ".git" / "hooks" / "pre-push"
    data = written.read_bytes()
    written.write_bytes(data.replace(b"AI Guidelines", b"AI\x00Guidelines", 1))
    done = hook(sh, project, "--remove")
    assert done.returncode == 1 and messages(done) == [".git/hooks/pre-push was not written by AI Guidelines; it is left as it is"]


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_remove(sh: Shell, project: Path) -> None:
    ok(git(project, "init", "-q"))
    ok(hook(sh, project))
    done = ok(hook(sh, project, "--remove"))
    assert messages(done) == ["removed the pre-push hook .git/hooks/pre-push"]
    assert not (project / ".git" / "hooks" / "pre-push").exists()
    done = ok(hook(sh, project, "--remove"))
    assert messages(done) == ["there is no pre-push hook to remove"]


@needs_git
@pytest.mark.usefixtures("installed")
def test_hook_needs_a_repository_and_an_installation(sh: Shell, project: Path, tmp_path: Path) -> None:
    done = hook(sh, project)
    assert done.returncode == 1 and messages(done) == ["this project is not in a Git repository"]
    done = hook(sh, project, "--force")
    assert done.returncode == 1 and messages(done) == ["unknown option --force for hook"]
    (project / ".ai-guidelines" / "config.yml").unlink()
    ok(git(project, "init", "-q"))
    done = hook(sh, project)
    assert done.returncode == 1 and messages(done) == [".ai-guidelines/config.yml not found; run the installer first"]


# --- PowerShell only ---------------------------------------------------------


def test_powershell_spelling_of_the_options(posh: Shell, project: Path, release: Path) -> None:
    ok(posh.run(project, release / "install.ps1", "-From", str(release / "ai-guidelines"), "-Agents", "claude"))
    assert "agents: [claude]\n" in get(project / ".ai-guidelines/config.yml")


def _as_expression(posh: Shell, project: Path, release: Path) -> subprocess.CompletedProcess[str]:
    """Run the installer the way `irm ... | iex` does: as text, not as a file."""
    script = (
        f"& ([scriptblock]::Create((Get-Content -Raw -LiteralPath '{release / 'install.ps1'}'))) "
        f"--from '{release / 'ai-guidelines'}'; 'the session is still open'"
    )
    command = [posh.program, *_POWERSHELL, "-Command", script]
    return subprocess.run(command, cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace")


def test_powershell_installer_run_as_an_expression(posh: Shell, project: Path, release: Path) -> None:
    done = ok(_as_expression(posh, project, release))
    assert "the session is still open" in done.stdout
    assert (project / ".ai-guidelines/lock.json").is_file()

    # A failure raises an error. It must not call `exit`: that would close the user's session.
    put(project / "AGENTS.md", "<!-- ai-guidelines:start -->\n")
    done = _as_expression(posh, project, release)
    assert done.returncode != 0 and "markers are damaged" in done.stderr
    assert "failed (exit code 1)" in done.stderr


# --- the installers agree ----------------------------------------------------


def _scenario(shell: Shell, project: Path, release: Path) -> list[tuple[str, int, str, dict[str, bytes]]]:
    """A session with the installer: every step with its exit code, messages and resulting files."""
    steps: list[tuple[str, int, str, dict[str, bytes]]] = []

    def record(name: str, done: subprocess.CompletedProcess[str]) -> None:
        steps.append((name, done.returncode, done.stderr, snapshot(project)))

    put(project / "AGENTS.md", "# Our project\r\n\r\nUse tabs.\r\n")
    put(project / "CLAUDE.md", "# Claude notes\n")
    (project / "node_modules").mkdir()
    put(project / "node_modules" / "ignored.py", "import fastapi\n")
    record("install", shell.install(project, release, "--agents", "claude"))
    record("install again", shell.install(project, release, "--agents", "claude"))
    listed = release_list(
        project.parent / "releases.tsv",
        NEXT_MAJOR,
        (VERSION, day(-9), "-", "-"),
        (NEXT_MINOR, day(-8), "3", "Caf\u00e9 \u2192 safer."),
        (NEXT_MAJOR, day(-2), "1", "Na\u00efve endpoints \u2192 authenticated."),
    )
    record("check", check(shell, project, listed))
    record("update", update(shell, project, "--from", shell.path(newer_release(release, project.parent / "newer", NEXT_MINOR))))

    # Without rules to override, the installers must still agree on refusing the overrides.
    first, second = MUST or UNKNOWN, OTHER or UNKNOWN
    set_overrides(
        project,
        f"  - rule: {first}\n    action: replace\n    with: \"Format with Black.\"\n    reason: 'Caf\u00e9 \u2192 legacy'\n"
        f"  - rule: {second}\n    action: waive\n    reason:   Generated code.  \n",
    )
    record("apply overrides", shell.apply(project))

    config = project / ".ai-guidelines/config.yml"
    valid = get(config)
    put(config, valid.replace("action: waive", "action: skip").replace(f"rule: {first}", f"rule: {UNKNOWN}"))
    record("refused overrides", shell.apply(project))
    put(config, valid.replace("frameworks: [PY-FASTAPI]", "frameworks: [PY-FASTAPI, PY-NOPE]"))
    record("unknown framework", shell.apply(project))
    put(config, valid.replace("frameworks: [PY-FASTAPI]", "frameworks: []").replace("languages: [PY]", "languages: []"))
    record("base only", shell.install(project, release))
    put(config, valid + "\nnonsense here\n")
    record("not understood", shell.install(project, release))
    return steps


def test_installers_agree(release: Path, tmp_path: Path) -> None:
    shells = [shell for shell in SHELLS.values() if shell.program is not None]
    missing = REQUIRED - {shell.name for shell in shells}
    assert not missing, f"required by AIG_REQUIRE_SHELLS but not found: {sorted(missing)}"
    if len(shells) < 2:
        pytest.skip("only one installer can run on this machine")

    results = {}
    for shell in shells:
        project = tmp_path / shell.name / "project"
        shutil.copytree(PROJECT, project)
        results[shell.name] = _scenario(shell, project, release)

    reference_name, *others = results
    reference = results[reference_name]
    assert [step[1] for step in reference] == [0, 0, 1, 0, 0, 2, 2, 0, 2], [step[:3] for step in reference]
    for other in others:
        for expected, actual in zip(reference, results[other], strict=True):
            where = f"{other} against {reference_name}, step '{expected[0]}'"
            assert actual[1] == expected[1], f"{where}: exit code\n{actual[2]}"
            assert actual[2] == expected[2], f"{where}: messages"
            assert actual[3].keys() == expected[3].keys(), f"{where}: files"
            for path, content in expected[3].items():
                assert actual[3][path] == content, f"{where}: content of {path}"
