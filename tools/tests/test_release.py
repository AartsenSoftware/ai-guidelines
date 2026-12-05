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
        return subprocess.run(command, cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace")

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


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A release built from the real rules of this repository."""
    output = tmp_path_factory.mktemp("release")
    assert main(["--repo", str(REPO), "release", "--output", str(output), "--commit", "abc123"]) == 0
    return output


@pytest.fixture(scope="module")
def locked_release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A release built from a copy of the real rules in which the must rule MUST is marked as
    locked: no real rule is locked, but the release must record the lock and the installers must
    refuse an override of a locked rule."""
    if MUST is None:
        pytest.skip("no unlocked must rule to lock")
    repo = tmp_path_factory.mktemp("locked-repo")
    for name in ("VERSION", "CHANGELOG.md", "releases.json", "install.sh", "install.ps1"):
        shutil.copy2(REPO / name, repo / name)
    for name in ("rules", "schema"):
        shutil.copytree(REPO / name, repo / name)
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
    assert "Copyright (c) 2025 Paul Duvall" in get(payload / "rules/NOTICE")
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
    assert "Copyright (c) 2025 Paul Duvall" in get(project / ".ai-guidelines/rules/NOTICE")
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


@pytest.mark.parametrize(
    ("args", "message"),
    [(("--colour", "blue"), "unknown option --colour"), (("--from",), "--from needs a path"), (("upgrade",), "unknown command upgrade")],
)
def test_unknown_arguments_are_refused(sh: Shell, tmp_path: Path, args: tuple[str, ...], message: str) -> None:
    done = sh.run(tmp_path, REPO / sh.installer, *args)
    assert done.returncode == 1 and message in done.stderr
    assert not (tmp_path / ".ai-guidelines").exists()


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
    assert [step[1] for step in reference] == [0, 0, 0, 2, 2, 0, 2], [step[:3] for step in reference]
    for other in others:
        for expected, actual in zip(reference, results[other], strict=True):
            where = f"{other} against {reference_name}, step '{expected[0]}'"
            assert actual[1] == expected[1], f"{where}: exit code\n{actual[2]}"
            assert actual[2] == expected[2], f"{where}: messages"
            assert actual[3].keys() == expected[3].keys(), f"{where}: files"
            for path, content in expected[3].items():
                assert actual[3][path] == content, f"{where}: content of {path}"
