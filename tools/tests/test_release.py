"""The release payload and the installer that copies it into a project."""

from __future__ import annotations

import json
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

from aig.cli import main

REPO = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "valid"
PROJECT = REPO / "tests" / "fixtures" / "python-fastapi"
INSTALLER = REPO / "install.sh"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="the installer needs bash")


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A release built from the real rules of this repository."""
    output = tmp_path_factory.mktemp("release")
    assert main(["--repo", str(REPO), "release", "--output", str(output), "--commit", "abc123"]) == 0
    return output


@pytest.fixture
def project(tmp_path: Path) -> Path:
    target = tmp_path / "project"
    shutil.copytree(PROJECT, target)
    return target


def run(project: Path, script: Path | str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", str(script), *args], cwd=project, capture_output=True, text=True)


def install(project: Path, release: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run(project, release / "install.sh", "--from", str(release / "ai-guidelines"), *args)


def apply(project: Path) -> subprocess.CompletedProcess[str]:
    return run(project, ".ai-guidelines/ai-guidelines.sh", "apply")


def set_overrides(project: Path, overrides: str) -> None:
    config = project / ".ai-guidelines" / "config.yml"
    text = config.read_text(encoding="utf-8")
    assert "overrides: []" in text
    config.write_text(text.replace("overrides: []", "overrides:\n" + overrides), encoding="utf-8")


def snapshot(project: Path) -> dict[str, bytes]:
    return {
        path.relative_to(project).as_posix(): path.read_bytes()
        for path in sorted(project.rglob("*"))
        if path.is_file()
    }


# --- release payload ---------------------------------------------------------


def test_payload_contents(release: Path) -> None:
    payload = release / "ai-guidelines"
    assert (payload / "VERSION").read_text() == (REPO / "VERSION").read_text()
    assert (payload / "COMMIT").read_text() == "abc123\n"

    files = [line.split("\t") for line in (payload / "files.tsv").read_text().splitlines()]
    assert [row[0] for row in files] == ["BASE-FLOW", "BASE-SEC", "PY", "PY-FASTAPI"]
    assert files[3] == ["PY-FASTAPI", "framework", "frameworks/python/fastapi.md", "Working with FastAPI (`**/*.py`)", "PY"]

    rules = [line.split("\t") for line in (payload / "rules.tsv").read_text().splitlines()]
    assert ["BASE-SEC-001", "must", "yes", "BASE-SEC"] in rules
    assert ["PY-TOOL-001", "must", "no", "PY"] in rules

    detect = (payload / "detect.tsv").read_text().splitlines()
    assert "PY\tname\t*.py\t-" in detect
    assert "PY-FASTAPI\tcontains-name\tpyproject.toml\tfastapi" in detect

    router = (payload / "router.md").read_text()
    assert "{{routes}}" in router and "{{overrides}}" in router and "{{version}}" not in router
    assert "- **BASE-SEC-001**: Never commit passwords" in router

    python = (payload / "rules/languages/python.md").read_text()
    assert python.startswith("<!-- AI Guidelines ") and "\n# Python\n" in python
    assert "dimension: language" not in python
    assert (payload / "rules/reference/languages/python.md").is_file()
    assert not (payload / "rules/router.md").exists()


def test_archive_matches_checksum_and_payload(release: Path) -> None:
    import hashlib

    archive = release / "ai-guidelines.tar.gz"
    digest, name = (release / "ai-guidelines.tar.gz.sha256").read_text().split()
    assert name == "ai-guidelines.tar.gz"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == digest
    with tarfile.open(archive) as tar:
        names = tar.getnames()
    assert "ai-guidelines/rules.tsv" in names and "ai-guidelines/ai-guidelines.sh" in names
    assert not any(name.endswith(".aig-release") for name in names)
    assert (release / "install.sh").read_bytes() == INSTALLER.read_bytes()


def test_release_is_refused_when_the_rules_do_not_lint(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    (tmp_path / "schema").mkdir()
    shutil.copy(REPO / "schema" / "rule.schema.json", tmp_path / "schema")
    (tmp_path / "VERSION").write_text("1.0.0\n")
    shutil.copy(INSTALLER, tmp_path / "install.sh")
    assert main(["--repo", str(tmp_path), "release", "--output", str(tmp_path / "dist" / "release")]) == 0

    path = tmp_path / "rules/base/security-operations.md"
    path.write_text(path.read_text().replace("(should)", "(shall)"))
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
    router.write_text(router.read_text().replace(old, new))
    assert {finding.code for finding in lint(tmp_path).findings} == {code}


# --- installer ---------------------------------------------------------------


def test_install_detects_python_and_fastapi(project: Path, release: Path) -> None:
    done = install(project, release, "--agents", "claude")
    assert done.returncode == 0, done.stderr

    config = (project / ".ai-guidelines/config.yml").read_text()
    assert "languages: [PY]\n" in config and "frameworks: [PY-FASTAPI]\n" in config and "agents: [claude]\n" in config

    for path in ("base/core-workflow.md", "base/security-operations.md", "languages/python.md",
                 "frameworks/python/fastapi.md", "reference/languages/python.md"):
        assert (project / ".ai-guidelines/rules" / path).is_file(), path

    agents = (project / "AGENTS.md").read_text()
    assert "| Editing Python files (`**/*.py`, `**/*.pyi`) | `.ai-guidelines/rules/languages/python.md` |" in agents
    assert "| Working with FastAPI (`**/*.py`) | `.ai-guidelines/rules/frameworks/python/fastapi.md` |" in agents
    assert "{{" not in agents and agents.rstrip().endswith("<!-- ai-guidelines:end -->")
    assert "\nNone.\n" in agents
    assert (project / "CLAUDE.md").read_text() == "@AGENTS.md\n"

    lock = json.loads((project / ".ai-guidelines/lock.json").read_text())
    assert lock["commit"] == "abc123" and lock["version"] == (REPO / "VERSION").read_text().strip()
    import hashlib

    for rel, digest in lock["files"].items():
        assert hashlib.sha256((project / ".ai-guidelines" / rel).read_bytes()).hexdigest() == digest, rel
    assert "rules/languages/python.md" in lock["files"] and "ai-guidelines.sh" in lock["files"]


def test_install_from_archive_verifies_the_checksum(project: Path, release: Path, tmp_path: Path) -> None:
    copy = tmp_path / "copy"
    copy.mkdir()
    for name in ("ai-guidelines.tar.gz", "ai-guidelines.tar.gz.sha256", "install.sh"):
        shutil.copy(release / name, copy / name)
    assert run(project, copy / "install.sh", "--from", str(copy / "ai-guidelines.tar.gz")).returncode == 0

    with (copy / "ai-guidelines.tar.gz").open("ab") as archive:
        archive.write(b"tampered")
    done = run(project, copy / "install.sh", "--from", str(copy / "ai-guidelines.tar.gz"))
    assert done.returncode == 1 and "checksum mismatch" in done.stderr


def test_install_in_a_project_without_python_installs_only_base(tmp_path: Path, release: Path) -> None:
    (tmp_path / "README.md").write_text("# Empty\n")
    assert install(tmp_path, release).returncode == 0
    config = (tmp_path / ".ai-guidelines/config.yml").read_text()
    assert "languages: []\n" in config and "frameworks: []\n" in config and "agents: []\n" in config
    assert not (tmp_path / ".ai-guidelines/rules/languages").exists()
    assert not (tmp_path / "CLAUDE.md").exists()
    assert "python.md" not in (tmp_path / "AGENTS.md").read_text()


def test_install_twice_changes_nothing(project: Path, release: Path) -> None:
    assert install(project, release, "--agents", "claude").returncode == 0
    before = snapshot(project)
    assert install(project, release).returncode == 0
    assert apply(project).returncode == 0
    assert snapshot(project) == before


def test_existing_instructions_are_kept(project: Path, release: Path) -> None:
    (project / "AGENTS.md").write_text("# Our project\n\nUse tabs.\n")
    (project / "CLAUDE.md").write_text("# Claude notes\n\nBe brief.\n")
    assert install(project, release, "--agents", "claude").returncode == 0
    agents = (project / "AGENTS.md").read_text()
    assert agents.startswith("# Our project\n\nUse tabs.\n\n<!-- ai-guidelines:start -->")
    claude = (project / "CLAUDE.md").read_text()
    assert claude == "# Claude notes\n\nBe brief.\n\n@AGENTS.md\n"

    (project / "AGENTS.md").write_text(agents + "\nAfter the block.\n")
    assert apply(project).returncode == 0
    assert (project / "AGENTS.md").read_text() == agents + "\nAfter the block.\n"


def test_claude_md_that_already_imports_agents_md_is_left_alone(project: Path, release: Path) -> None:
    (project / "CLAUDE.md").write_text("@AGENTS.md\n\nMy own notes.\n")
    assert install(project, release, "--agents", "claude").returncode == 0
    assert (project / "CLAUDE.md").read_text() == "@AGENTS.md\n\nMy own notes.\n"


def test_damaged_markers_are_reported(project: Path, release: Path) -> None:
    (project / "AGENTS.md").write_text("<!-- ai-guidelines:start -->\nhalf a block\n")
    done = install(project, release)
    assert done.returncode == 1 and "markers are damaged" in done.stderr


# --- overrides ---------------------------------------------------------------


def test_overrides_appear_in_the_router(project: Path, release: Path) -> None:
    assert install(project, release).returncode == 0
    set_overrides(
        project,
        "  - rule: PY-TOOL-001\n"
        "    action: replace\n"
        "    with: Format with Black and lint with Flake8.\n"
        '    reason: "The code base predates Ruff."\n'
        "  - rule: PY-DOC-001\n"
        "    action: waive\n"
        "    reason: Generated code that is documented at its source.\n",
    )
    done = apply(project)
    assert done.returncode == 0, done.stderr
    agents = (project / "AGENTS.md").read_text()
    assert "- **PY-TOOL-001** is replaced by: Format with Black and lint with Flake8. Reason: The code base predates Ruff.\n" in agents
    assert "- **PY-DOC-001** does not apply in this project. Reason: Generated code that is documented at its source.\n" in agents
    assert "\nNone.\n" not in agents
    # The vendored rule file itself is untouched.
    assert "**PY-TOOL-001** (must): Format and lint with Ruff" in (project / ".ai-guidelines/rules/languages/python.md").read_text()

    # Installing again keeps the overrides.
    assert install(project, release).returncode == 0
    assert (project / "AGENTS.md").read_text() == agents


REFUSED = [
    ("locked rule", "  - rule: BASE-SEC-001\n    action: waive\n    reason: We keep keys in the repo.\n", "the rule is locked"),
    ("unknown rule", "  - rule: PY-TOOL-999\n    action: waive\n    reason: Because.\n", "has no such rule"),
    ("no reason", "  - rule: PY-TOOL-001\n    action: waive\n", "gives no reason"),
    ("replace without text", "  - rule: PY-TOOL-001\n    action: replace\n    reason: Because.\n", "needs 'with'"),
    ("waive with text", "  - rule: PY-TOOL-001\n    action: waive\n    with: Something.\n    reason: Because.\n", "only for action replace"),
    ("unknown action", "  - rule: PY-TOOL-001\n    action: ignore\n    reason: Because.\n", "must be waive or replace"),
    ("same rule twice", "  - rule: PY-TOOL-001\n    action: waive\n    reason: A.\n  - rule: PY-TOOL-001\n    action: waive\n    reason: B.\n", "overridden twice"),
    ("unknown key", "  - rule: PY-TOOL-001\n    action: waive\n    because: A.\n", "not understood"),
]


@pytest.mark.parametrize(("overrides", "message"), [case[1:] for case in REFUSED], ids=[case[0] for case in REFUSED])
def test_invalid_override_is_refused_and_nothing_changes(project: Path, release: Path, overrides: str, message: str) -> None:
    assert install(project, release).returncode == 0
    set_overrides(project, overrides)
    before = snapshot(project)

    done = apply(project)
    assert done.returncode == 2, done.stderr
    assert message in done.stderr
    assert snapshot(project) == before

    done = install(project, release)
    assert done.returncode == 2 and message in done.stderr
    assert snapshot(project) == before


def test_all_override_problems_are_reported_together(project: Path, release: Path) -> None:
    assert install(project, release).returncode == 0
    set_overrides(project, "  - rule: BASE-SEC-013\n    action: waive\n    reason: A.\n  - rule: NOPE-001\n    action: waive\n    reason: B.\n")
    done = apply(project)
    assert done.returncode == 2
    assert "BASE-SEC-013 refused" in done.stderr and "NOPE-001 refused" in done.stderr and "2 problem(s)" in done.stderr


# --- configuration -----------------------------------------------------------


def test_framework_brings_its_language(project: Path, release: Path) -> None:
    assert install(project, release).returncode == 0
    config = project / ".ai-guidelines/config.yml"
    config.write_text(config.read_text().replace("languages: [PY]", "languages: []"))
    assert apply(project).returncode == 0
    assert "languages/python.md" in (project / "AGENTS.md").read_text()


def test_removing_a_framework_removes_its_route(project: Path, release: Path) -> None:
    assert install(project, release).returncode == 0
    config = project / ".ai-guidelines/config.yml"
    config.write_text(config.read_text().replace("frameworks: [PY-FASTAPI]", "frameworks: []"))
    assert apply(project).returncode == 0
    agents = (project / "AGENTS.md").read_text()
    assert "fastapi.md" not in agents and "languages/python.md" in agents


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("languages: [PY]", "languages: [COBOL]", "does not have"),
        ("languages: [PY]", "languages: PY", "write languages as a list"),
        ("agents: []", "agents: [hal]", "unknown agent"),
        ("overrides: []", "colour: blue", "unknown setting"),
    ],
)
def test_invalid_configuration_is_refused(project: Path, release: Path, old: str, new: str, message: str) -> None:
    assert install(project, release).returncode == 0
    config = project / ".ai-guidelines/config.yml"
    text = config.read_text()
    assert old in text
    config.write_text(text.replace(old, new))
    before = snapshot(project)
    done = apply(project)
    assert done.returncode == 2 and message in done.stderr
    assert snapshot(project) == before


def test_apply_needs_an_installation(tmp_path: Path) -> None:
    done = run(tmp_path, INSTALLER, "apply")
    assert done.returncode == 1 and "run the installer first" in done.stderr


def test_help(tmp_path: Path) -> None:
    done = run(tmp_path, INSTALLER, "help")
    assert done.returncode == 0 and "apply" in done.stdout
