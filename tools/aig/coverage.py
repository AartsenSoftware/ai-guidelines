"""Coverage matrix: which language covers which section, and what each file contributes."""

from __future__ import annotations

from . import spec
from .model import RULE, Document

_HEADING_TO_CODE = {heading: code for code, heading in spec.SECTIONS}


def render(documents: list[Document]) -> str:
    docs = [d for d in documents if d.kind == RULE and d.id]
    base = sorted((d for d in docs if d.dimension == "base"), key=lambda d: d.id)
    languages = sorted((d for d in docs if d.dimension == "language"), key=lambda d: d.id)
    frameworks = sorted((d for d in docs if d.dimension == "framework"), key=lambda d: d.id)

    out = ["# Coverage", ""]

    out += ["## Base", "", "| File | Rules |", "|---|---|"]
    out += [f"| {d.id} – {_title(d)} | {len(d.rules)} |" for d in base] or ["| – | – |"]

    out += ["", "## Languages", ""]
    if languages:
        out.append("| Section | " + " | ".join(d.id for d in languages) + " |")
        out.append("|---|" + "---|" * len(languages))
        for code, heading in spec.SECTIONS:
            cells = [_cell(d, code) for d in languages]
            out.append(f"| {heading} | " + " | ".join(cells) + " |")
        out += ["", "A number is the count of rules. `=` means the language adds nothing to the rules it builds on. `missing` is a gap."]
    else:
        out.append("No language files yet.")

    out += ["", "## Frameworks", "", "| File | Builds on | Rules |", "|---|---|---|"]
    out += [
        f"| {d.id} – {_title(d)} | {', '.join(_list(d, 'extends'))} | {len(d.rules)} |"
        for d in frameworks
    ] or ["| – | – | – |"]

    return "\n".join(out) + "\n"


def _cell(doc: Document, code: str) -> str:
    count = sum(1 for rule in doc.rules if _HEADING_TO_CODE.get(rule.section or "") == code)
    if count:
        return str(count)
    return "=" if code in _list(doc, "no-additions") else "missing"


def _title(doc: Document) -> str:
    return str((doc.meta or {}).get("title", "?"))


def _list(doc: Document, key: str) -> list[str]:
    value = (doc.meta or {}).get(key)
    return [str(v) for v in value] if isinstance(value, list) else []
