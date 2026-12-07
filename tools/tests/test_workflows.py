"""The reusable workflows that projects call: check.yml and update.yml.

The tests run the scripts of their steps as the runner does, in a project with the guidelines
installed, with stand-ins for `gh` and `curl` and a local repository as the remote.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest
import yaml

from aig.cli import main

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO / ".github" / "workflows"
PROJECT = REPO / "tests" / "fixtures" / "python-fastapi"
VERSION = (REPO / "VERSION").read_text(encoding="utf-8").strip()
BASH = shutil.which("bash")
GIT = shutil.which("git")

pytestmark = pytest.mark.skipif(
    os.name == "nt" or BASH is None or GIT is None, reason="the workflows run on Linux runners, with bash and git"
)


def load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def script(name: str, step: str) -> str:
    """The `run` script of a step of the workflow's only job."""
    (job,) = load(name)["jobs"].values()
    return next(s["run"] for s in job["steps"] if s.get("name") == step)


def git(where: Path, *args: str) -> str:
    assert GIT is not None
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    done = subprocess.run([GIT, *args], cwd=where, capture_output=True, text=True, env=env, timeout=300)
    assert done.returncode == 0, done.stderr
    return done.stdout


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    output = tmp_path_factory.mktemp("release")
    assert main(["--repo", str(REPO), "release", "--output", str(output), "--commit", "abc123"]) == 0
    return output


def install(project: Path, payload: Path) -> None:
    assert BASH is not None
    done = subprocess.run([BASH, str(REPO / "install.sh"), "--from", str(payload)], cwd=project, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr


@pytest.fixture
def tools(tmp_path: Path) -> Path:
    """A folder for stand-ins of gh and curl, put in front of PATH; skips where scripts cannot run."""
    folder = tmp_path / "bin"
    folder.mkdir()
    probe = folder / "probe"
    probe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    probe.chmod(0o755)
    try:
        runs = subprocess.run([str(probe)], capture_output=True).returncode == 0
    except OSError:
        runs = False
    if not runs:
        pytest.skip("the temporary directory does not let scripts run")
    return folder


def fake(folder: Path, name: str, body: str) -> None:
    path = folder / name
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)


def run(text: str, cwd: Path, tools: Path, temp: Path, **env: str) -> subprocess.CompletedProcess[str]:
    """Runs a step's script the way a Linux runner does."""
    assert BASH is not None
    temp.mkdir(exist_ok=True)
    (temp / "script.sh").write_text(text, encoding="utf-8")
    variables = {
        **os.environ,
        "PATH": os.pathsep.join([str(tools), os.environ.get("PATH", "")]),
        "RUNNER_TEMP": str(temp),
        "GITHUB_OUTPUT": str(temp / "output"),
        "GITHUB_STEP_SUMMARY": str(temp / "summary"),
        **env,
    }
    return subprocess.run(
        [BASH, "--noprofile", "--norc", "-eo", "pipefail", str(temp / "script.sh")],
        cwd=cwd, capture_output=True, text=True, env=variables, timeout=300,
    )


# --- both workflows -----------------------------------------------------------


@pytest.mark.parametrize("name", ["check.yml", "update.yml"])
def test_the_workflow_is_reusable_and_pins_its_actions(name: str) -> None:
    data = load(name)
    triggers = data.get("on", data.get(True))
    assert list(triggers) == ["workflow_call"]
    assert data["permissions"] == {"contents": "read"}
    for job in data["jobs"].values():
        for step in job["steps"]:
            if "uses" in step:
                assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", step["uses"]), step["uses"]
                assert step["with"]["persist-credentials"] is False


# --- check.yml -----------------------------------------------------------------


@pytest.fixture
def installed(tmp_path: Path, release: Path) -> Path:
    project = tmp_path / "project"
    shutil.copytree(PROJECT, project)
    install(project, release / "ai-guidelines")
    return project


def test_check_passes_and_shows_its_warnings(installed: Path, tools: Path, tmp_path: Path) -> None:
    fake(tools, "curl", "exit 6\n")  # no release list: check warns and passes
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "::warning title=AI guidelines::could not check for a newer release: could not download" in done.stdout
    assert "::error" not in done.stdout
    summary = (tmp_path / "temp" / "summary").read_text(encoding="utf-8")
    assert "Passed." in summary and "ai-guidelines: check passed" in summary


def test_check_fails_with_an_error_for_each_problem(installed: Path, tools: Path, tmp_path: Path) -> None:
    fake(tools, "curl", "exit 6\n")
    rules = installed / ".ai-guidelines" / "rules"
    edited = sorted(rules.rglob("*.md"))[0]
    edited.write_text(edited.read_text(encoding="utf-8") + "- Our own rule.\n", encoding="utf-8")
    (rules / "100% ours.md").write_text("# Ours\n", encoding="utf-8")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 2
    errors = [line for line in done.stdout.splitlines() if line.startswith("::error title=AI guidelines::")]
    assert any("was changed after it was installed" in line for line in errors), done.stdout
    # Workflow command data escapes %.
    assert any("100%25 ours.md" in line for line in errors), errors
    assert "Failed with exit code 2." in (tmp_path / "temp" / "summary").read_text(encoding="utf-8")


def serve_list(tools: Path, folder: Path, *rows: str) -> None:
    """A stand-in for curl that serves a release list with `rows` after the installed version."""
    listed = (f"release\t{VERSION}\t2026-01-01\t-\t-", *rows)
    latest = listed[-1].split("\t")[1]
    (folder / "releases.tsv").write_text("format\t1\nlatest\t" + latest + "\n" + "\n".join(listed) + "\n", encoding="utf-8")
    fake(tools, "curl", f"""out=""
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2 ;; *) shift ;; esac; done
cp '{folder / "releases.tsv"}' "$out"
""")


def annotations(done: subprocess.CompletedProcess[str]) -> list[tuple[str, str]]:
    found = re.findall(r"^::(\w+) title=AI guidelines::(.*)$", done.stdout, re.MULTILINE)
    return [(level, text) for level, text in found]


def test_check_annotates_problems_but_not_information(installed: Path, tools: Path, tmp_path: Path) -> None:
    serve_list(tools, tmp_path)  # the installed version is the latest
    rules = installed / ".ai-guidelines" / "rules"
    edited = sorted(rules.rglob("*.md"))[0]
    edited.write_text(edited.read_text(encoding="utf-8") + "- Our own rule.\n", encoding="utf-8")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 2
    assert f"ai-guidelines: version {VERSION} is the latest release" in done.stdout
    shown = annotations(done)
    assert [level for level, _ in shown] == ["error", "notice", "error"], shown
    assert shown[0][1].endswith("was changed after it was installed")
    assert shown[1][1].startswith("put project-specific changes in .ai-guidelines/config.yml")
    assert shown[2][1] == "check failed: 1 problem(s) in the installation"


def test_check_takes_the_version_of_the_hint_from_lock_json(installed: Path, tools: Path, tmp_path: Path) -> None:
    serve_list(tools, tmp_path)
    lock = installed / ".ai-guidelines" / "lock.json"
    lock.write_text(lock.read_text(encoding="utf-8").replace(f'"version": "{VERSION}"', f'"version": "v{VERSION} (ours)"', 1), encoding="utf-8")
    edited = sorted((installed / ".ai-guidelines" / "rules").rglob("*.md"))[0]
    edited.write_text(edited.read_text(encoding="utf-8") + "- Our own rule.\n", encoding="utf-8")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 2
    shown = annotations(done)
    assert [level for level, _ in shown] == ["error", "notice", "error"], shown
    assert f"update --version v{VERSION} (ours) (PowerShell:" in shown[1][1]


def test_check_annotates_an_overdue_update(installed: Path, tools: Path, tmp_path: Path) -> None:
    serve_list(tools, tmp_path, "release\t99.0.0\t2026-01-02\t0\tEvery project must update.")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 1
    shown = annotations(done)
    assert [level for level, _ in shown] == ["warning", "error", "notice", "error"], shown
    assert shown[0][1].startswith(f"version {VERSION} is behind the latest release, 99.0.0")
    assert shown[1][1] == "version 99.0.0 or later has been required since 2026-01-02: Every project must update."
    assert shown[2][1] == "update with: bash .ai-guidelines/ai-guidelines.sh update (PowerShell: .ai-guidelines/ai-guidelines.ps1 update)"
    assert shown[3][1] == "check failed: a required update is overdue"


def test_check_shows_a_newer_release_without_errors(installed: Path, tools: Path, tmp_path: Path) -> None:
    serve_list(tools, tmp_path, "release\t99.1.0\t2026-01-02\t-\t-")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 0
    shown = annotations(done)
    assert [level for level, _ in shown] == ["warning", "notice"], shown
    assert shown[0][1].startswith(f"version {VERSION} is behind the latest release, 99.1.0")
    assert shown[1][1] == "update with: bash .ai-guidelines/ai-guidelines.sh update (PowerShell: .ai-guidelines/ai-guidelines.ps1 update)"


def test_check_leaves_out_a_version_newer_than_the_list(installed: Path, tools: Path, tmp_path: Path) -> None:
    # The list only knows 0.0.1, so the installed version is newer; the check fails on a missing file.
    (tmp_path / "releases.tsv").write_text("format\t1\nlatest\t0.0.1\nrelease\t0.0.1\t2026-01-01\t-\t-\n", encoding="utf-8")
    fake(tools, "curl", f"""out=""
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2 ;; *) shift ;; esac; done
cp '{tmp_path / "releases.tsv"}' "$out"
""")
    sorted((installed / ".ai-guidelines" / "rules").rglob("*.md"))[0].unlink()
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 2
    assert f"ai-guidelines: version {VERSION} is newer than the latest release, 0.0.1" in done.stdout
    shown = annotations(done)
    assert [level for level, _ in shown] == ["error", "notice", "error"], shown
    assert shown[0][1].endswith(" is missing")


def test_check_annotates_only_whole_messages_as_information(installed: Path, tools: Path, tmp_path: Path) -> None:
    # A file whose name has a line break makes check print parts of messages on their own lines.
    serve_list(tools, tmp_path)
    rules = installed / ".ai-guidelines" / "rules"
    (rules / f"x\nversion {VERSION} is the latest release").write_text("# Ours\n", encoding="utf-8")
    (rules / "y\nupdate with: bash it").write_text("# Ours\n", encoding="utf-8")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    assert done.returncode == 2
    errors = [text for level, text in annotations(done) if level == "error"]
    assert f"version {VERSION} is the latest release was not installed by the guidelines" in errors
    assert "update with: bash it was not installed by the guidelines" in errors


def test_check_output_cannot_give_workflow_commands(installed: Path, tools: Path, tmp_path: Path) -> None:
    fake(tools, "curl", "exit 6\n")
    done = run(script("check.yml", "Check"), installed, tools, tmp_path / "temp")
    lines = done.stdout.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("::stop-commands::"))
    token = lines[start].removeprefix("::stop-commands::")
    assert re.fullmatch(r"[0-9a-f]{32}", token)
    end = lines.index(f"::{token}::")
    assert "ai-guidelines: check passed" in lines[start + 1 : end]


# --- update.yml ----------------------------------------------------------------

NEWER = "0.99.0"
CHANGELOG = f"""# Changelog

## Unreleased

Nothing yet.

## {NEWER}

### Added

- The newest change.

## 0.98.0 (a pilot release)

- A change in between.

## {VERSION}

- What is installed already.
"""


def serve_release(tools: Path, folder: Path, release: Path, version: str) -> Path:
    """A stand-in for curl that serves `release` as published version `version`, the latest one,
    and logs the addresses asked for; returns the log."""
    folder.mkdir(parents=True)
    payload = folder / "ai-guidelines"
    shutil.copytree(release / "ai-guidelines", payload)
    (payload / "VERSION").write_text(version + "\n", encoding="utf-8")
    with tarfile.open(folder / "ai-guidelines.tar.gz", "w:gz") as archive:
        archive.add(payload, arcname="ai-guidelines")
    digest = hashlib.sha256((folder / "ai-guidelines.tar.gz").read_bytes()).hexdigest()
    (folder / "ai-guidelines.tar.gz.sha256").write_text(f"{digest}  ai-guidelines.tar.gz\n", encoding="utf-8")
    (folder / "releases.tsv").write_text(
        f"format\t1\nlatest\t{version}\nrelease\t{VERSION}\t2026-01-01\t-\t-\nrelease\t{version}\t2026-01-02\t-\t-\n", encoding="utf-8"
    )
    log = folder / "urls"
    base = "https://github.com/AartsenSoftware/ai-guidelines/releases"
    fake(
        tools,
        "curl",
        f"""out=""; url=""
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2 ;; -*) shift ;; *) url="$1"; shift ;; esac; done
printf '%s\\n' "$url" >> '{log}'
case "$url" in
  {base}/latest/download/* | {base}/download/v{version}/*) ;;
  *) exit 22 ;;
esac
file='{folder}'/"${{url##*/}}"
[ -f "$file" ] || exit 22
if [ -n "$out" ]; then cp "$file" "$out"; else cat "$file"; fi
""",
    )
    return log


@pytest.mark.parametrize("version", ["", NEWER])
def test_update_step_updates_the_project(installed: Path, release: Path, tools: Path, tmp_path: Path, version: str) -> None:
    urls = serve_release(tools, tmp_path / "served", release, NEWER)
    temp = tmp_path / "temp"
    done = run(script("update.yml", "Update"), installed, tools, temp, VERSION=version)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (temp / "output").read_text(encoding="utf-8") == f"previous={VERSION}\n"
    assert (installed / ".ai-guidelines" / "release" / "VERSION").read_text(encoding="utf-8").strip() == NEWER
    before = (temp / "ai-guidelines-check.txt").read_text(encoding="utf-8")
    assert f"warning: version {VERSION} is behind the latest release, {NEWER}" in before
    asked = (urls).read_text(encoding="utf-8")
    where = f"download/v{NEWER}/" if version else "latest/download/"
    assert f"{where}ai-guidelines.tar.gz\n" in asked


@pytest.fixture
def repository(tmp_path: Path, release: Path) -> Path:
    """A repository with the guidelines installed in a folder, pushed to a local remote, and the
    project updated to a newer release in the working tree, as the Update step leaves it."""
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    repository = tmp_path / "repository"
    project = repository / "service"
    shutil.copytree(PROJECT, project)
    install(project, release / "ai-guidelines")
    git(repository, "init", "-q", "-b", "main")
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "Install the guidelines")
    git(repository, "remote", "add", "origin", str(remote))
    git(repository, "push", "-q", "origin", "main")
    newer = tmp_path / "newer" / "ai-guidelines"
    shutil.copytree(release / "ai-guidelines", newer)
    (newer / "VERSION").write_text(NEWER + "\n", encoding="utf-8")
    assert BASH is not None
    done = subprocess.run([BASH, ".ai-guidelines/ai-guidelines.sh", "update", "--from", str(newer)], cwd=project, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    # Something outside the project that the pull request must leave out.
    (repository / "notes.txt").write_text("not the project's\n", encoding="utf-8")
    return repository


@pytest.fixture
def gh(tools: Path, tmp_path: Path) -> Path:
    """A stand-in for gh: logs its arguments, keeps the body it is given, names `main` as the
    default branch, and lists the pull requests in the file `prs.json` through jq."""
    if shutil.which("jq") is None:
        pytest.skip("jq is not on this machine")
    log = tmp_path / "gh"
    log.mkdir()
    (log / "prs.json").write_text("[]", encoding="utf-8")
    fake(
        tools,
        "gh",
        f"""log='{log}'
printf '%s\\n' "$*" >> "$log/calls"
case "$1 $2" in
  "repo view") echo main; exit 0 ;;
  "pr list")
    while [ $# -gt 0 ]; do if [ "$1" = --jq ]; then jq -r "$2" "$log/prs.json"; exit; fi; shift; done
    exit 1 ;;
esac
while [ $# -gt 0 ]; do
  if [ "$1" = --body-file ]; then cp "$2" "$log/body"; fi
  shift
done
""",
    )
    return log


def pr_calls(gh: Path) -> list[str]:
    calls = gh / "calls"
    lines = calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []
    return [line for line in lines if line.startswith("pr ")]


def serve_changelog(tools: Path, tmp_path: Path, text: str | None) -> None:
    """A stand-in for curl that serves `text` as the changelog of the new version, or fails."""
    if text is None:
        fake(tools, "curl", "exit 22\n")
        return
    (tmp_path / "CHANGELOG.md").write_text(text, encoding="utf-8")
    fake(
        tools,
        "curl",
        f"""out=""; url=""
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2 ;; -*) shift ;; *) url="$1"; shift ;; esac; done
[ "$url" = "https://raw.githubusercontent.com/AartsenSoftware/ai-guidelines/v{NEWER}/CHANGELOG.md" ] || exit 22
cp '{tmp_path / "CHANGELOG.md"}' "$out"
""",
    )


def open_pull_request(
    repository: Path, tools: Path, tmp_path: Path, previous: str = VERSION, checked: str | None = None, **extra: str
) -> subprocess.CompletedProcess[str]:
    temp = tmp_path / "temp"
    temp.mkdir(exist_ok=True)
    if checked is None:
        checked = f"ai-guidelines: warning: version {previous} is behind the latest release, {NEWER}\nai-guidelines: check passed\n"
    (temp / "ai-guidelines-check.txt").write_text(checked, encoding="utf-8")
    env = {"GH_TOKEN": "token", "GH_REPO": "example/service", "BASE": "main", "BRANCH": "ai-guidelines/update",
           "PREVIOUS": previous, "CHANGELOG_URL": "https://raw.githubusercontent.com/AartsenSoftware/ai-guidelines", **extra}
    step = script("update.yml", "Open or update the pull request")
    return run(step, repository / "service", tools, temp, **env)


def test_update_opens_a_pull_request_with_the_changes(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    done = open_pull_request(repository, tools, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr

    remote = tmp_path / "remote.git"
    assert git(remote, "log", "-1", "--format=%s", "ai-guidelines/update").strip() == f"Update the AI guidelines to version {NEWER}"
    assert git(remote, "rev-parse", "ai-guidelines/update~1") == git(remote, "rev-parse", "main")
    changed = git(remote, "diff", "--name-only", "main", "ai-guidelines/update").split()
    assert changed and all(name.startswith("service/") for name in changed)

    calls = pr_calls(gh)
    assert calls[0].startswith("pr list --head ai-guidelines/update --base main --state open")
    assert calls[1].startswith(f"pr create --base main --head ai-guidelines/update --title Update the AI guidelines to version {NEWER}")
    body = (gh / "body").read_text(encoding="utf-8")
    assert f"from version {VERSION} to {NEWER}" in body
    assert f"warning: version {VERSION} is behind the latest release" in body
    assert f"### {NEWER}" in body and "- The newest change." in body
    assert "### 0.98.0 (a pilot release)" in body and "- A change in between." in body
    assert f"### {VERSION}" not in body and "What is installed already" not in body


def test_update_updates_the_open_pull_request(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    # A fork's pull request from a branch of the same name comes first; it is not the one.
    (gh / "prs.json").write_text('[{"number": 5, "isCrossRepository": true}, {"number": 7, "isCrossRepository": false}]', encoding="utf-8")
    done = open_pull_request(repository, tools, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    calls = pr_calls(gh)
    assert calls[1].startswith(f"pr edit 7 --title Update the AI guidelines to version {NEWER}")
    assert "Updated pull request #7." in done.stdout


def test_update_leaves_a_forks_pull_request_alone(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    (gh / "prs.json").write_text('[{"number": 5, "isCrossRepository": true}]', encoding="utf-8")
    done = open_pull_request(repository, tools, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert pr_calls(gh)[1].startswith("pr create --base main --head ai-guidelines/update")


def test_update_links_the_changelog_when_it_cannot_be_read(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, None)
    done = open_pull_request(repository, tools, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    body = (gh / "body").read_text(encoding="utf-8")
    assert f"https://github.com/AartsenSoftware/ai-guidelines/blob/v{NEWER}/CHANGELOG.md" in body


def test_update_restores_edited_files_of_the_same_version(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    done = open_pull_request(repository, tools, tmp_path, previous=NEWER)
    assert done.returncode == 0, done.stdout + done.stderr
    calls = pr_calls(gh)
    assert f"--title Restore the AI guidelines of version {NEWER}" in calls[1]
    assert f"restores the files of version {NEWER}" in (gh / "body").read_text(encoding="utf-8")


def test_update_does_nothing_when_nothing_changed(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    git(repository, "add", "-A", "service")
    git(repository, "commit", "-q", "-m", "Updated by hand")
    done = open_pull_request(repository, tools, tmp_path, previous=NEWER)
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"Nothing to update: version {NEWER} is installed" in done.stdout
    assert not (gh / "calls").exists()


@pytest.mark.parametrize(("branch", "base"), [("main", "main"), ("main", "release"), ("release", "release"), ("", "main")])
def test_update_refuses_to_replace_the_base_or_default_branch(
    repository: Path, tools: Path, gh: Path, tmp_path: Path, branch: str, base: str
) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    remote = tmp_path / "remote.git"
    before = git(remote, "for-each-ref")
    done = open_pull_request(repository, tools, tmp_path, BRANCH=branch, BASE=base)
    assert done.returncode == 1
    assert f"::error title=AI guidelines::the update branch must be one of its own, not '{branch}'" in done.stdout
    assert git(remote, "for-each-ref") == before
    assert pr_calls(gh) == []


def test_update_without_the_previous_version(repository: Path, tools: Path, gh: Path, tmp_path: Path) -> None:
    serve_changelog(tools, tmp_path, CHANGELOG)
    done = open_pull_request(repository, tools, tmp_path, previous="")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"--title Update the AI guidelines to version {NEWER}" in pr_calls(gh)[1]
    body = (gh / "body").read_text(encoding="utf-8")
    assert f"updates the AI guidelines to version {NEWER}. The version installed before is not known." in body
    assert f"### {NEWER}" in body and "0.98.0" not in body and "for the versions after" not in body


@pytest.mark.parametrize("previous", ["0.0.1", NEWER.replace("0.99", "1.99")])
def test_update_shows_one_entry_without_the_previous_heading_below(
    repository: Path, tools: Path, gh: Path, tmp_path: Path, previous: str
) -> None:
    # 0.0.1 has no heading in this changelog; 1.99.0 has one above the new version's.
    text = CHANGELOG.replace("## Unreleased", "## Unreleased\n\n## 1.99.0\n\n- Not this one.")
    serve_changelog(tools, tmp_path, text)
    done = open_pull_request(repository, tools, tmp_path, previous=previous)
    assert done.returncode == 0, done.stdout + done.stderr
    body = (gh / "body").read_text(encoding="utf-8")
    assert f"### {NEWER}" in body and "- The newest change." in body
    assert "0.98.0" not in body and "What is installed already" not in body and "Not this one" not in body
    assert f"This is the entry of version {NEWER} only" in body and f"for the versions after {previous}." in body


@pytest.mark.parametrize("line", ["- Another change, with some words in it.", "#"], ids=["text", "headings"])
def test_update_keeps_the_pull_request_body_within_its_limit(repository: Path, tools: Path, gh: Path, tmp_path: Path, line: str) -> None:
    # Headings grow by one character each when they are moved a level down.
    big = CHANGELOG.replace("- The newest change.", "- The newest change.\n" + (line + "\n") * 30000)
    serve_changelog(tools, tmp_path, big)
    checked = "ai-guidelines: .ai-guidelines/rules/some/file.md was changed after it was installed\n" * 5000
    done = open_pull_request(repository, tools, tmp_path, checked=checked)
    assert done.returncode == 0, done.stdout + done.stderr
    body = (gh / "body").read_text(encoding="utf-8")
    assert len(body) <= 65536
    assert body.count("[shortened]") == 2
    assert pr_calls(gh)[1].startswith("pr create")
