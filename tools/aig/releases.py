"""The release list: `releases.json` in the repository root, checked and published with each release.

The source file lists every release, oldest first, with its date, and marks the releases that every
project must update to with a reason and a grace period. `aig release` checks it against VERSION and
CHANGELOG.md and writes two copies next to the release archive, which become release assets:

    releases.json   for people and other tools; the grace period is always filled in
    releases.tsv    for the installers, which read it without a JSON parser:

        format  1
        latest  <version>
        release <version> <date> <grace days or -> <reason or ->

Unknown kinds of rows are for later formats; a reader skips them.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator

SOURCE = "releases.json"
SCHEMA_PATH = "schema/releases.schema.json"
FORMAT = 1
DEFAULT_GRACE_DAYS = 7
_HEADING = re.compile(r"## (\d+\.\d+\.\d+)[ \t]*")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


class ReleasesError(Exception):
    pass


@dataclass(frozen=True)
class Release:
    version: str
    date: str
    grace_days: int | None = None  # None: not mandatory
    reason: str | None = None

    @property
    def mandatory(self) -> bool:
        return self.grace_days is not None

    @property
    def key(self) -> tuple[int, int, int]:
        major, minor, patch = (int(part) for part in self.version.split("."))
        return major, minor, patch


def load(repo: Path, version: str, today: date) -> list[Release]:
    """Read and check the release list; raise ReleasesError with every problem found."""
    path = repo / SOURCE
    if not path.is_file():
        raise ReleasesError(f"{SOURCE} is missing")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReleasesError(f"{SOURCE} is not valid JSON: {error}") from None
    schema = json.loads((repo / SCHEMA_PATH).read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.absolute_path))
    if errors:
        raise ReleasesError(
            "\n".join(f"{SOURCE}: {'/'.join(map(str, e.absolute_path)) or '(top)'}: {e.message}" for e in errors)
        )

    releases = [
        Release(
            entry["version"],
            entry["date"],
            # The schema also accepts 7.0 as an integer; the installers need 7.
            int(entry["mandatory"].get("grace-days", DEFAULT_GRACE_DAYS)) if "mandatory" in entry else None,
            entry["mandatory"]["reason"].strip() if "mandatory" in entry else None,
        )
        for entry in data["releases"]
    ]
    problems = _problems(releases, version, today, _changelog_versions(repo))
    if problems:
        raise ReleasesError("\n".join(f"{SOURCE}: {problem}" for problem in problems))
    return releases


def _problems(releases: list[Release], version: str, today: date, changelog: list[str]) -> list[str]:
    problems: list[str] = []
    previous: Release | None = None
    for release in releases:
        try:
            day = date.fromisoformat(release.date)
        except ValueError:
            problems.append(f"{release.version}: {release.date} is not a date")
            day = None
        if day and day > today:
            problems.append(f"{release.version}: the date {release.date} is after today ({today.isoformat()})")
        if previous:
            if release.key <= previous.key:
                problems.append(f"{release.version} comes after {previous.version}; list the releases oldest first, each once")
            elif release.date < previous.date:
                problems.append(f"{release.version} is dated {release.date}, before {previous.version} ({previous.date})")
        major, minor, patch = release.key
        if major >= 1 and release.mandatory != (minor == 0 and patch == 0):
            problems.append(
                f"{release.version}: from 1.0.0 on, a release is mandatory exactly when it is a major release (X.0.0)"
            )
        if major == 0 and release.mandatory and patch != 0:
            problems.append(f"{release.version}: a patch release cannot be mandatory")
        previous = release

    if releases[-1].version != version:
        problems.append(f"the last release is {releases[-1].version}, but VERSION is {version}")
    listed = [release.version for release in releases]
    for missing in sorted(set(changelog) - set(listed), key=_key):
        problems.append(f"{missing} has a heading in CHANGELOG.md but is not listed")
    for missing in sorted(set(listed) - set(changelog), key=_key):
        problems.append(f"{missing} is listed but has no `## {missing}` heading in CHANGELOG.md")
    return problems


def _changelog_versions(repo: Path) -> list[str]:
    path = repo / "CHANGELOG.md"
    if not path.is_file():
        raise ReleasesError("CHANGELOG.md is missing")
    versions: list[str] = []
    fence: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        opening = _FENCE.match(line)
        if fence:
            closing = opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence)
            if closing and not line[opening.end() :].strip(" \t"):
                fence = None
        elif opening:
            fence = opening[1]
        elif heading := _HEADING.fullmatch(line):
            versions.append(heading[1])
    return versions


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def render_json(releases: list[Release]) -> str:
    entries = []
    for release in releases:
        entry: dict[str, object] = {"version": release.version, "date": release.date}
        if release.mandatory:
            entry["mandatory"] = {"grace-days": release.grace_days, "reason": release.reason}
        entries.append(entry)
    return json.dumps({"format": FORMAT, "latest": releases[-1].version, "releases": entries}, indent=2, ensure_ascii=False)


def rows(releases: list[Release]) -> list[tuple[str, ...]]:
    """The rows of releases.tsv."""
    table: list[tuple[str, ...]] = [("format", str(FORMAT)), ("latest", releases[-1].version)]
    for release in releases:
        grace = str(release.grace_days) if release.mandatory else "-"
        table.append(("release", release.version, release.date, grace, release.reason or "-"))
    return table
