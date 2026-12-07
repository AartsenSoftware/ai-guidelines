"""Read the Markdown files under rules/ into a structure the checks can work on."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

RULE_ID = r"[A-Z][A-Z0-9]*(?:-[A-Z][A-Z0-9]*)+-\d{3}"
RULE_LINE = re.compile(
    rf"^- \*\*(?P<id>{RULE_ID})\*\* \((?P<level>[A-Za-z]+)(?P<locked>, locked)?\): (?P<text>\S.*)$"
)
RULE_REF = re.compile(rf"(?<![A-Za-z0-9-]){RULE_ID}(?![A-Za-z0-9-])")
INLINE_CODE = re.compile(r"`[^`]*`")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
BULLET = re.compile(r"^[-*+] ")

# Kinds of file under rules/.
RULE, ROUTER, REFERENCE = "rule", "router", "reference"


@dataclass
class Rule:
    id: str
    level: str
    text: str
    line: int
    section: str | None
    locked: bool = False


@dataclass
class Section:
    heading: str
    line: int
    rule_count: int = 0
    malformed_count: int = 0


@dataclass
class Document:
    path: Path
    rel: str
    kind: str
    text: str = ""
    decode_error: str | None = None
    meta: dict | None = None
    meta_error: str | None = None
    body_start: int = 1  # 1-based number of the first line after the frontmatter
    h1: list[tuple[str, int]] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)
    malformed: list[tuple[int, str]] = field(default_factory=list)
    prose: list[tuple[int, str]] = field(default_factory=list)  # body lines outside code fences

    @property
    def lines(self) -> list[str]:
        return self.text.split("\n")

    @property
    def id(self) -> str | None:
        value = (self.meta or {}).get("id")
        return value if isinstance(value, str) else None

    @property
    def dimension(self) -> str | None:
        value = (self.meta or {}).get("dimension")
        return value if isinstance(value, str) else None


def classify(rel_to_rules: Path) -> str:
    parts = rel_to_rules.parts
    if parts == ("router.md",):
        return ROUTER
    if parts[0] == "reference":
        return REFERENCE
    return RULE


def load(path: Path, repo: Path, kind: str) -> Document:
    doc = Document(path=path, rel=path.relative_to(repo).as_posix(), kind=kind)
    try:
        doc.text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError as exc:
        doc.decode_error = f"file is not valid UTF-8 ({exc.reason} at byte {exc.start})"
        return doc

    lines = doc.lines
    if kind == RULE:
        _read_frontmatter(doc, lines)
    _read_body(doc, lines)
    return doc


def _read_frontmatter(doc: Document, lines: list[str]) -> None:
    if not lines or lines[0].strip() != "---":
        doc.meta_error = "file must start with a YAML frontmatter block (`---`)"
        return
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        doc.meta_error = "frontmatter block is never closed with `---`"
        return
    doc.body_start = end + 2
    try:
        meta = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError as exc:
        doc.meta_error = f"frontmatter is not valid YAML: {' '.join(str(exc).split())}"
        return
    if not isinstance(meta, dict):
        doc.meta_error = "frontmatter must be a YAML mapping of fields"
        return
    doc.meta = meta


def _read_body(doc: Document, lines: list[str]) -> None:
    in_fence = False
    current: Rule | None = None
    section: Section | None = None

    for number in range(doc.body_start, len(lines) + 1):
        line = lines[number - 1]
        if FENCE.match(line):
            in_fence = not in_fence
            current = None
            continue
        if in_fence:
            continue
        doc.prose.append((number, line))
        if doc.kind != RULE:
            continue

        if not line.strip():
            current = None
        elif line.startswith("# "):
            doc.h1.append((line[2:].strip(), number))
            current = None
        elif line.startswith("## "):
            section = Section(heading=line[3:].strip(), line=number)
            doc.sections.append(section)
            current = None
        elif BULLET.match(line):
            match = RULE_LINE.match(line)
            if match is None:
                doc.malformed.append((number, line))
                if section:
                    section.malformed_count += 1
                current = None
                continue
            current = Rule(
                id=match["id"],
                level=match["level"],
                text=match["text"].strip(),
                line=number,
                section=section.heading if section else None,
                locked=match["locked"] is not None,
            )
            doc.rules.append(current)
            if section:
                section.rule_count += 1
        elif current is not None and line.startswith("  "):
            current.text = f"{current.text} {line.strip()}"
        else:
            current = None


def strip_inline_code(text: str) -> str:
    """Blank out `code spans` so identifiers inside them are not read as rule references or links."""
    return INLINE_CODE.sub(lambda m: " " * len(m.group()), text)
