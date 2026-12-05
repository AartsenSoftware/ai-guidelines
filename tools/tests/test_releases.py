"""The release list: releases.json in the repository root, checked and published by `aig release`."""

from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from aig import releases
from aig.cli import main

REPO = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "valid"
TODAY = date(2026, 6, 1)


def _repo(tmp_path: Path, entries: list[dict], version: str | None = None, headings: list[str] | None = None) -> Path:
    """A repository with only what the release list is checked against."""
    (tmp_path / "schema").mkdir(parents=True)
    shutil.copy(REPO / releases.SCHEMA_PATH, tmp_path / releases.SCHEMA_PATH)
    versions = [entry["version"] for entry in entries if isinstance(entry, dict) and "version" in entry]
    (tmp_path / "VERSION").write_text(f"{version or versions[-1]}\n", encoding="utf-8")
    changelog = "# Changelog\n\n## Unreleased\n\nNothing yet.\n\n"
    changelog += "".join(f"## {v}\n\nText.\n\n" for v in reversed(headings if headings is not None else versions))
    (tmp_path / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    (tmp_path / "releases.json").write_text(json.dumps({"releases": entries}), encoding="utf-8")
    return tmp_path


def _load(repo: Path) -> list[releases.Release]:
    return releases.load(repo, (repo / "VERSION").read_text(encoding="utf-8").strip(), TODAY)


def _problems(repo: Path) -> str:
    with pytest.raises(releases.ReleasesError) as caught:
        _load(repo)
    return str(caught.value)


def test_the_release_list_of_this_repository_is_valid() -> None:
    version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
    listed = releases.load(REPO, version, date.today())
    assert listed[-1].version == version


def test_the_release_publishes_the_list_in_both_forms(tmp_path: Path) -> None:
    output = tmp_path / "release"
    assert main(["--repo", str(REPO), "release", "--output", str(output), "--commit", "abc123"]) == 0
    version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
    source = json.loads((REPO / "releases.json").read_text(encoding="utf-8"))["releases"]

    published = json.loads((output / "releases.json").read_text(encoding="utf-8"))
    assert published["format"] == releases.FORMAT and published["latest"] == version
    assert [(r["version"], r["date"]) for r in published["releases"]] == [(r["version"], r["date"]) for r in source]
    for mine, theirs in zip(source, published["releases"], strict=True):
        if "mandatory" in mine:
            grace = mine["mandatory"].get("grace-days", releases.DEFAULT_GRACE_DAYS)
            assert theirs["mandatory"] == {"grace-days": grace, "reason": mine["mandatory"]["reason"]}
        else:
            assert "mandatory" not in theirs

    table = [line.split("\t") for line in (output / "releases.tsv").read_bytes().decode("utf-8").split("\n")[:-1]]
    assert table[:2] == [["format", str(releases.FORMAT)], ["latest", version]]
    rows = table[2:]
    assert [row[1] for row in rows] == [r["version"] for r in source]
    for row, mine in zip(rows, source, strict=True):
        assert row[0] == "release" and row[2] == mine["date"] and len(row) == 5
        if "mandatory" in mine:
            assert row[3] == str(mine["mandatory"].get("grace-days", releases.DEFAULT_GRACE_DAYS))
            assert row[4] == mine["mandatory"]["reason"]
        else:
            assert row[3:] == ["-", "-"]
    # The release list is a release asset, not part of the payload that is copied into projects.
    assert not (output / "ai-guidelines" / "releases.json").exists()


def test_grace_period_defaults_to_seven_days_and_may_be_zero(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        [
            {"version": "1.0.0", "date": "2026-01-01", "mandatory": {"reason": "First."}},
            {"version": "1.1.0", "date": "2026-02-01"},
            {"version": "2.0.0", "date": "2026-03-01", "mandatory": {"grace-days": 0, "reason": "Urgent."}},
        ],
    )
    listed = _load(repo)
    assert [(r.version, r.grace_days, r.reason) for r in listed] == [
        ("1.0.0", 7, "First."),
        ("1.1.0", None, None),
        ("2.0.0", 0, "Urgent."),
    ]
    assert releases.rows(listed) == [
        ("format", "1"),
        ("latest", "2.0.0"),
        ("release", "1.0.0", "2026-01-01", "7", "First."),
        ("release", "1.1.0", "2026-02-01", "-", "-"),
        ("release", "2.0.0", "2026-03-01", "0", "Urgent."),
    ]


def test_mandatory_pilot_releases_are_minor_releases(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        [
            {"version": "0.1.0", "date": "2026-01-01"},
            {"version": "0.2.0", "date": "2026-01-02", "mandatory": {"reason": "Would be major."}},
            {"version": "0.2.1", "date": "2026-01-03"},
        ],
    )
    assert [r.mandatory for r in _load(repo)] == [False, True, False]


A = {"version": "1.0.0", "date": "2026-01-01", "mandatory": {"reason": "First."}}


@pytest.mark.parametrize(
    ("entries", "message"),
    [
        ([{"version": "1.0", "date": "2026-01-01"}], "does not match"),
        ([{"version": "1.0.0"}], "'date' is a required property"),
        ([{**A, "mandatory": {}}], "'reason' is a required property"),
        ([{**A, "mandatory": {"reason": "Two\tparts."}}], "does not match"),
        ([{**A, "mandatory": {"reason": "   "}}], "does not match"),
        ([{**A, "mandatory": {"reason": "Ok.", "grace-days": -1}}], "less than the minimum"),
        ([{**A, "mandatory": {"reason": "Ok.", "grace": 3}}], "Additional properties"),
        ([{**A, "date": "2026-02-30"}], "2026-02-30 is not a date"),
        ([{**A, "date": "2026-06-02"}], "after today (2026-06-01)"),
        ([A, {"version": "1.0.0", "date": "2026-01-02"}], "oldest first, each once"),
        ([A, {"version": "1.0.1", "date": "2025-12-31"}], "1.0.1 is dated 2025-12-31, before 1.0.0"),
        ([A, {"version": "1.1.0", "date": "2026-01-02", "mandatory": {"reason": "No."}}], "exactly when it is a major"),
        ([A, {"version": "2.0.0", "date": "2026-01-02"}], "exactly when it is a major"),
        ([{"version": "0.1.1", "date": "2026-01-01", "mandatory": {"reason": "No."}}], "patch release cannot be mandatory"),
    ],
)
def test_invalid_release_lists_are_refused(tmp_path: Path, entries: list[dict], message: str) -> None:
    repo = _repo(tmp_path, entries)
    assert message in _problems(repo)


def test_the_last_release_must_be_the_version(tmp_path: Path) -> None:
    repo = _repo(tmp_path, [A], version="1.0.1", headings=["1.0.0", "1.0.1"])
    problems = _problems(repo)
    assert "the last release is 1.0.0, but VERSION is 1.0.1" in problems
    assert "1.0.1 has a heading in CHANGELOG.md but is not listed" in problems


def test_each_release_needs_a_changelog_heading(tmp_path: Path) -> None:
    repo = _repo(tmp_path, [A, {"version": "1.0.1", "date": "2026-01-02"}], headings=["1.0.1"])
    assert "1.0.0 is listed but has no `## 1.0.0` heading in CHANGELOG.md" in _problems(repo)


def test_only_standalone_headings_outside_code_count(tmp_path: Path) -> None:
    repo = _repo(tmp_path, [A, {"version": "1.0.1", "date": "2026-01-02"}], headings=["1.0.0"])
    changelog = repo / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8")
    for fake in (
        "## 1.0.1 example only\n",
        "```\n## 1.0.1\n```\n",
        "~~~~md\n~~~\n## 1.0.1\n~~~~\n",
        "```\n```~~~\n## 1.0.1\n```\n",
    ):
        changelog.write_text(text + fake, encoding="utf-8")
        assert "1.0.1 is listed but has no `## 1.0.1` heading" in _problems(repo)
    changelog.write_text(text + "```\ncode\n```\t\n\n## 1.0.1 \n", encoding="utf-8")
    assert [r.version for r in _load(repo)] == ["1.0.0", "1.0.1"]


def test_a_grace_period_written_as_a_whole_float_is_an_integer(tmp_path: Path) -> None:
    repo = _repo(tmp_path, [{**A, "mandatory": {"reason": "Ok.", "grace-days": 3.0}}])
    listed = _load(repo)
    assert listed[0].grace_days == 3 and isinstance(listed[0].grace_days, int)
    assert releases.rows(listed)[-1][3] == "3"
    assert '"grace-days": 3,' in releases.render_json(listed)


def test_unreadable_release_lists_are_refused(tmp_path: Path) -> None:
    repo = _repo(tmp_path, [A])
    (repo / "releases.json").write_text("{", encoding="utf-8")
    assert "not valid JSON" in _problems(repo)
    (repo / "releases.json").unlink()
    assert "releases.json is missing" in _problems(repo)


def test_release_is_refused_when_the_list_is_invalid(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    (tmp_path / "schema").mkdir()
    for schema in ("rule.schema.json", "releases.schema.json"):
        shutil.copy(REPO / "schema" / schema, tmp_path / "schema")
    for installer in ("install.sh", "install.ps1"):
        shutil.copy(REPO / installer, tmp_path / installer)
    source = _repo(tmp_path / "list", [A, {"version": "1.1.0", "date": "2026-01-02"}], headings=["1.0.0"])
    for name in ("VERSION", "CHANGELOG.md", "releases.json"):
        shutil.copy(source / name, tmp_path / name)

    output = tmp_path / "dist" / "release"
    assert main(["--repo", str(tmp_path), "release", "--output", str(output)]) == 1
    assert "1.1.0 is listed but has no `## 1.1.0` heading" in capsys.readouterr().err
    assert not (output / "ai-guidelines").exists()
