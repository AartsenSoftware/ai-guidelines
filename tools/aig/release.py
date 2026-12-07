"""Build the release payload that the installer copies into a project.

Everything that needs the rule files to be understood is done here, at release time, so the
installer can stay a thin script: it only selects files, fills in two placeholders and copies.

Payload layout (inside `ai-guidelines/`):

    VERSION, COMMIT   what this is
    router.md         always-loaded block, with {{routes}} and {{overrides}} left for the installer
    files.tsv         id, dimension, path, router condition, extends
    detect.tsv        id, kind, pattern, regular expression
    rules.tsv         rule id, level, locked, file id
    rules/            rule files without frontmatter, and their reference files
    ai-guidelines.sh  the Bash installer itself, kept in the project for `apply`
    ai-guidelines.ps1 the PowerShell installer, likewise

Next to the archive, outside the payload, go releases.json and releases.tsv: the release list that
`check` reads (see releases.py).
"""

from __future__ import annotations

import hashlib
import re
import shutil
import tarfile
from datetime import UTC, date, datetime
from pathlib import Path

from . import releases
from .model import LINK, ROUTER, RULE, RULE_REF, Document, strip_inline_code

MARKER = ".aig-release"
PAYLOAD = "ai-guidelines"
ARCHIVE = "ai-guidelines.tar.gz"
PLACEHOLDER = re.compile(r"\{\{([^{}]*)\}\}")
INSTALL_TIME = ("routes", "overrides")
# Installer in the repository -> its name in the payload. Both are also release assets.
INSTALLERS = {"install.sh": "ai-guidelines.sh", "install.ps1": "ai-guidelines.ps1"}
_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


class ReleaseError(Exception):
    pass


def build(repo: Path, output: Path, documents: list[Document], commit: str, today: date | None = None) -> Path:
    """Write the payload, its archive and checksum, the installers and the release list into `output`."""
    repo = repo.resolve()
    version = (repo / "VERSION").read_text(encoding="utf-8").strip()
    try:
        release_list = releases.load(repo, version, today or datetime.now(UTC).date())
    except releases.ReleasesError as error:
        raise ReleaseError(str(error)) from None
    rule_docs = sorted(
        (d for d in documents if d.kind == RULE and d.id), key=lambda d: (_ORDER[d.dimension], d.id)
    )
    router = next((d for d in documents if d.kind == ROUTER), None)
    if router is None:
        raise ReleaseError("rules/router.md is missing")

    payload = output / PAYLOAD
    payload.mkdir()
    _write(payload / "VERSION", version)
    _write(payload / "COMMIT", commit)
    _write(payload / "router.md", render_router(router, rule_docs, version))
    _write(payload / "files.tsv", _table(_file_row(d) for d in rule_docs))
    _write(payload / "detect.tsv", _table(row for d in rule_docs for row in _detect_rows(d)))
    _write(
        payload / "rules.tsv",
        _table((r.id, r.level, "yes" if r.locked else "no", d.id) for d in rule_docs for r in d.rules),
    )

    rules_dir = repo / "rules"
    for doc in documents:
        if doc.kind == ROUTER:
            continue
        rel = doc.path.relative_to(rules_dir)
        body = "\n".join(doc.lines[doc.body_start - 1 :]).strip("\n") if doc.kind == RULE else doc.text.strip("\n")
        header = (
            f"<!-- AI Guidelines {version}. Do not edit: this file is overwritten on update. "
            "To change a rule for this project, add an override to .ai-guidelines/config.yml. -->"
        )
        _write(payload / "rules" / rel, f"{header}\n\n{body}")

    # The licence notice of third-party material in the rules travels with them.
    notice = rules_dir / "NOTICE"
    if notice.is_file():
        _write(payload / "rules" / "NOTICE", notice.read_text(encoding="utf-8").strip("\n"))

    for installer, vendored in INSTALLERS.items():
        source = repo / installer
        if not source.is_file():
            raise ReleaseError(f"{installer} is missing")
        for copy in (payload / vendored, output / installer):
            shutil.copyfile(source, copy)
            copy.chmod(0o755)

    archive = output / ARCHIVE
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(payload, arcname=PAYLOAD, filter=_normalise)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    _write(output / f"{ARCHIVE}.sha256", f"{digest}  {ARCHIVE}")
    _write(output / releases.SOURCE, releases.render_json(release_list))
    _write(output / "releases.tsv", _table(releases.rows(release_list)))
    return payload


_ORDER = {"base": 0, "language": 1, "framework": 2, None: 3}


def render_router(router: Document, rule_docs: list[Document], version: str) -> str:
    """Fill in the version and the quoted rules; leave the install-time placeholders."""
    rules = {rule.id: rule for doc in rule_docs for rule in doc.rules}

    def expand(match: re.Match[str]) -> str:
        name = match[1].strip()
        if name == "version":
            return version
        if name in INSTALL_TIME:
            return match[0]
        rule = rules.get(name)
        if rule is None:
            raise ReleaseError(f"rules/router.md: unknown placeholder {match[0]}")
        if any(not _SCHEME.match(t) and not t.startswith("#") for t in LINK.findall(strip_inline_code(rule.text))):
            raise ReleaseError(f"rules/router.md: {name} contains a relative link and cannot be quoted in the router")
        return f"**{rule.id}**: {rule.text}"

    return PLACEHOLDER.sub(expand, router.text.strip("\n"))


def router_problems(router: Document, known_rule_ids: set[str]) -> list[tuple[int, str]]:
    """Placeholder mistakes in the router template, as (line, message)."""
    problems: list[tuple[int, str]] = []
    seen = {name: 0 for name in INSTALL_TIME}
    for number, line in enumerate(router.lines, start=1):
        for match in PLACEHOLDER.finditer(line):
            name = match[1].strip()
            if name in INSTALL_TIME:
                seen[name] += 1
                if line.strip() != match[0]:
                    problems.append((number, f"{match[0]} must stand alone on its line"))
            elif name != "version" and name not in known_rule_ids and not RULE_REF.fullmatch(name):
                # A well-formed but unknown rule ID is reported by the reference check instead.
                problems.append((number, f"unknown placeholder {match[0]}; use version, routes, overrides or a rule ID"))
    for name, count in seen.items():
        if count != 1:
            problems.append((1, f"{{{{{name}}}}} must appear exactly once, found {count}"))
    return problems


# --- tables ------------------------------------------------------------------


def _file_row(doc: Document) -> tuple[str, ...]:
    meta = doc.meta or {}
    rel = Path(doc.rel).relative_to("rules").as_posix()
    return (doc.id, doc.dimension or "-", rel, _condition(doc), ",".join(meta.get("extends") or []) or "-")


def _condition(doc: Document) -> str:
    meta = doc.meta or {}
    if doc.dimension == "base":
        return str(meta["load-when"])
    globs = ", ".join(f"`{glob}`" for glob in meta["globs"])
    if doc.dimension == "language":
        return f"Editing {meta['title']} files ({globs})"
    return f"Working with {meta['title']} ({globs})"


def _detect_rows(doc: Document):
    meta = doc.meta or {}
    if doc.dimension == "base":
        return
    detect = meta.get("detect") or {"files": meta["globs"]}
    for pattern in detect.get("files", []):
        yield (doc.id, *_find_test(pattern), "-")
    for entry in detect.get("contains", []):
        kind, pattern = _find_test(entry["file"])
        yield (doc.id, f"contains-{kind}", pattern, entry["pattern"])


def _find_test(pattern: str) -> tuple[str, str]:
    """Translate a detect pattern to a `find` test: by file name anywhere, or by path from the root."""
    if pattern.startswith("**/") and "/" not in pattern[3:]:
        return "name", pattern[3:]
    if "/" not in pattern:
        return "name", pattern
    return "path", pattern.replace("**/", "*")


def _table(rows) -> str:
    lines = []
    for row in rows:
        for cell in row:
            if not cell or "\t" in cell or "\n" in cell:
                raise ReleaseError(f"cannot write {row!r}: a value is empty or contains a tab or newline")
        lines.append("\t".join(row))
    return "\n".join(lines)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def _normalise(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
    if info.name.endswith(MARKER):
        return None
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    return info
