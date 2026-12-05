"""Assemble the sources of the documentation site.

The site is built from a staging directory: the hand-written pages under docs/, copies of a few
files from the repository root, and a rule reference generated from rules/. Generating the
reference at build time means the site cannot drift from what agents load.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

from . import coverage
from .model import FENCE, INLINE_CODE, RULE, RULE_REF, Document, Rule

REPO_URL = "https://github.com/AartsenSoftware/ai-guidelines"

# Files outside docs/ that get a page on the site: source path -> page name.
COPIED = {
    "CHANGELOG.md": "changelog.md",
    "CONTRIBUTING.md": "contributing.md",
    "SECURITY.md": "security.md",
}

# One page per dimension: (dimension, page, title, introduction).
DIMENSION_PAGES = (
    ("base", "base.md", "Base rules", "Rules that apply in every language and framework."),
    ("language", "languages.md", "Language rules", "Rules for one language. Each language adds only what the base rules do not already say."),
    ("framework", "frameworks.md", "Framework rules", "Rules for one framework. Each framework builds on the rules of its language."),
)
# Written into the output directory so a later run knows it may delete it.
MARKER = ".aig-site"

_PAGE_OF = {dimension: page for dimension, page, _, _ in DIMENSION_PAGES}

_LINK_TARGET = re.compile(r"(\]\()([^)\s]+)(\))")
_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def build(repo: Path, output: Path, documents: list[Document]) -> None:
    repo = repo.resolve()
    docs = repo / "docs"

    for source in sorted(docs.rglob("*")):
        target = output / source.relative_to(docs)
        if source.is_dir():
            target.mkdir(exist_ok=True)
        elif source.suffix == ".md":
            text = source.read_text(encoding="utf-8")
            _write(target, rewrite_links(text, source.parent, repo, target.parent, output))
        else:
            shutil.copyfile(source, target)

    for name, page in COPIED.items():
        text = (repo / name).read_text(encoding="utf-8")
        _write(output / page, rewrite_links(text, repo, repo, output, output))

    rules_dir = output / "rules"
    rules_dir.mkdir()
    rule_docs = [d for d in documents if d.kind == RULE and d.id and not d.decode_error]
    page_of_rule = {rule.id: _PAGE_OF.get(doc.dimension or "", "") for doc in rule_docs for rule in doc.rules}
    # Third-party material in the rules comes with its licence notice, which every rule page links to.
    notice = repo / "rules" / "NOTICE"
    notice_line = ""
    if notice.is_file():
        text = notice.read_text(encoding="utf-8").strip("\n")
        _write(rules_dir / "notice.md", f"# Licence notice\n\n```text\n{text}\n```\n")
        notice_line = "The rules contain third-party material; see the [licence notice](notice.md)."
    _write(rules_dir / "index.md", _with_notice(_overview(rule_docs, documents), notice_line))
    for dimension, page, title, intro in DIMENSION_PAGES:
        selected = sorted((d for d in rule_docs if d.dimension == dimension), key=lambda d: d.id)
        page_text = _dimension_page(title, intro, selected, page, page_of_rule, repo)
        _write(rules_dir / page, _with_notice(page_text, notice_line))


def _with_notice(page: str, notice_line: str) -> str:
    """The page with the notice line after its first paragraph, when there is a notice."""
    if not notice_line:
        return page
    heading, _, rest = page.partition("\n\n")
    intro, _, body = rest.partition("\n\n")
    return f"{heading}\n\n{intro}\n\n{notice_line}\n\n{body}"


def build_index(repo: Path, documents: list[Document]) -> str:
    """Machine-readable list of every rule; the installer uses it to validate overrides."""
    version = (repo / "VERSION").read_text(encoding="utf-8").strip()
    rules = [
        {
            "id": rule.id,
            "level": rule.level,
            "locked": rule.locked,
            "dimension": doc.dimension,
            "file": doc.rel,
        }
        for doc in documents
        if doc.kind == RULE
        for rule in doc.rules
    ]
    rules.sort(key=lambda r: r["id"])
    return json.dumps({"version": version, "rules": rules}, indent=2) + "\n"


def rewrite_links(text: str, source_dir: Path, repo: Path, page_dir: Path, output: Path) -> str:
    """Make relative links work from the page's place on the site.

    A link to a page of the site stays relative; a link to any other file in the repository
    becomes a link to that file on GitHub.
    """
    docs = repo / "docs"
    out, in_fence = [], False

    def replace(match: re.Match[str]) -> str:
        target = match[2]
        if target.startswith("#") or _SCHEME.match(target):
            return match[0]
        path, _, anchor = target.partition("#")
        resolved = (source_dir / path).resolve()
        if not resolved.is_relative_to(repo):
            return match[0]
        rel = resolved.relative_to(repo).as_posix()
        if rel in COPIED:
            new = _relative(output / COPIED[rel], page_dir)
        elif resolved.is_relative_to(docs) and resolved.suffix == ".md":
            new = _relative(output / resolved.relative_to(docs), page_dir)
        else:
            new = f"{REPO_URL}/{'tree' if resolved.is_dir() else 'blob'}/main/{rel}"
        return f"{match[1]}{new}{'#' + anchor if anchor else ''}{match[3]}"

    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
        out.append(line if in_fence else _outside_code(line, lambda part: _LINK_TARGET.sub(replace, part)))
    return "\n".join(out)


def _relative(target: Path, start: Path) -> str:
    return Path(os.path.relpath(target, start)).as_posix()


def _outside_code(line: str, transform) -> str:
    """Apply `transform` to the parts of a line that are not inside `code spans`."""
    parts, last = [], 0
    for match in INLINE_CODE.finditer(line):
        parts.append(transform(line[last : match.start()]))
        parts.append(match.group())
        last = match.end()
    parts.append(transform(line[last:]))
    return "".join(parts)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


# --- rule reference ----------------------------------------------------------


def _overview(rule_docs: list[Document], documents: list[Document]) -> str:
    out = [
        "# Rules",
        "",
        "Every rule in the guidelines, generated from the files that agents load.",
        "",
        "| Dimension | Files | Rules | Locked |",
        "|---|---|---|---|",
    ]
    for dimension, page, title, _ in DIMENSION_PAGES:
        selected = [d for d in rule_docs if d.dimension == dimension]
        rules = [r for d in selected for r in d.rules]
        locked = sum(1 for r in rules if r.locked)
        out.append(f"| [{title}]({page}) | {len(selected)} | {len(rules)} | {locked} |")
    out += [
        "",
        "## How to read a rule",
        "",
        "| Part | Meaning |",
        "|---|---|",
        "| ID | Permanent name of the rule, such as `PY-ERR-001`. Use it in reviews and overrides. |",
        "| `must` | Required. A project can override it only with a recorded reason. |",
        "| `should` | Expected. Deviate when there is a reason, and state it in the change. |",
        "| `may` | Permitted. It settles a recurring question. |",
        "| locked | A `must` rule that no project can override. |",
        "",
    ]
    if any(d.dimension == "language" for d in rule_docs):
        matrix = coverage.render(documents).split("## Languages\n", 1)[1].split("\n## ", 1)[0].strip()
        out += ["## Coverage by language", "", matrix, ""]
    return "\n".join(out)


def _dimension_page(
    title: str, intro: str, docs: list[Document], page: str, page_of_rule: dict[str, str], repo: Path
) -> str:
    out = [f"# {title}", "", intro, ""]
    if not docs:
        out += ["No rules have been published in this dimension yet.", ""]
    for doc in docs:
        meta = doc.meta or {}
        out += [f"## {meta.get('title', doc.id)}", "", _facts(doc), ""]
        for section in doc.sections:
            rules = [r for r in doc.rules if r.section == section.heading]
            if not rules:
                continue
            out += [f"### {section.heading}", "", "| ID | Level | Rule |", "|---|---|---|"]
            out += [_row(rule, doc, page, page_of_rule, repo) for rule in rules]
            out.append("")
    return "\n".join(out)


def _facts(doc: Document) -> str:
    meta = doc.meta or {}
    facts = [f"ID prefix `{doc.id}`"]
    if isinstance(meta.get("load-when"), str):
        facts.append(f"loaded when: {meta['load-when'][0].lower()}{meta['load-when'][1:]}")
    if isinstance(meta.get("globs"), list):
        facts.append("loaded for " + ", ".join(f"`{glob}`" for glob in meta["globs"]))
    if isinstance(meta.get("extends"), list):
        facts.append("builds on " + ", ".join(f"`{parent}`" for parent in meta["extends"]))
    facts.append(f"[source]({REPO_URL}/blob/main/{doc.rel})")
    return " · ".join(facts)


def _row(rule: Rule, doc: Document, page: str, page_of_rule: dict[str, str], repo: Path) -> str:
    def link_reference(match: re.Match[str]) -> str:
        target = page_of_rule.get(match[0])
        if target is None or match[0] == rule.id:
            return match[0]
        return f"[{match[0]}]({'' if target == page else target}#{match[0].lower()})"

    def transform(part: str) -> str:
        part = _LINK_TARGET.sub(lambda m: _github_link(m, doc.path.parent, repo), part)
        part = re.sub(rf"(?<!\[){RULE_REF.pattern}", link_reference, part)
        return part.replace("|", "\\|")

    level = f"{rule.level}, locked" if rule.locked else rule.level
    anchor = rule.id.lower()
    return f'| <code id="{anchor}">{rule.id}</code> | {level} | {_outside_code(rule.text, transform)} |'


def _github_link(match: re.Match[str], source_dir: Path, repo: Path) -> str:
    target = match[2]
    if target.startswith("#") or _SCHEME.match(target):
        return match[0]
    path, _, anchor = target.partition("#")
    resolved = (source_dir / path).resolve()
    if not resolved.is_relative_to(repo):
        return match[0]
    rel = resolved.relative_to(repo).as_posix()
    return f"{match[1]}{REPO_URL}/blob/main/{rel}{'#' + anchor if anchor else ''}{match[3]}"
