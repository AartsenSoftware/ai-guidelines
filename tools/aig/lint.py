"""Checks that keep the rule files well-formed, MECE and small.

Every finding has a stable code; docs/rule-style-guide.md lists them.
"""

from __future__ import annotations

import json
import re
import tomllib
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator

from . import release, spec
from .model import (
    LINK,
    REFERENCE,
    ROUTER,
    RULE,
    RULE_REF,
    Document,
    classify,
    load,
    strip_inline_code,
)

SCHEMA_PATH = "schema/rule.schema.json"
RULES_DIR = "rules"
EXCEPTIONS_PATH = "tools/lint-exceptions.toml"

_HEADING_TO_CODE = {heading: code for code, heading in spec.SECTIONS}
_WORD = re.compile(r"[a-z0-9]+")
_LINK_TARGET = re.compile(r"\]\([^)]*\)")
_STOPWORDS = frozenset(
    "a an the to of in for and or be is are with on that it as by its this at from".split()
)


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    code: str
    message: str


@dataclass
class Result:
    findings: list[Finding]
    documents: list[Document]

    @property
    def rule_count(self) -> int:
        return sum(len(d.rules) for d in self.documents)


def load_documents(repo: Path) -> list[Document]:
    rules_dir = repo / RULES_DIR
    if not rules_dir.is_dir():
        return []
    return [
        load(path, repo, classify(path.relative_to(rules_dir)))
        for path in sorted(rules_dir.rglob("*.md"))
    ]


def lint(repo: Path) -> Result:
    repo = repo.resolve()
    schema = json.loads((repo / SCHEMA_PATH).read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    documents = load_documents(repo)

    exceptions, findings = _load_exceptions(repo)
    used: set[Allowed] = set()
    for doc in documents:
        if doc.decode_error:
            findings.append(Finding(doc.rel, 1, "E001", doc.decode_error))
            continue
        findings += _check_characters(doc)
        findings += _check_instructions(doc, exceptions, used)
        findings += _check_links(doc, repo)
        findings += _check_budget(doc)
        if doc.kind == RULE:
            findings += _check_frontmatter(doc, validator)
            findings += _check_detect(doc)
            findings += _check_structure(doc)

    rule_docs = [d for d in documents if d.kind == RULE and not d.decode_error]
    findings += _check_file_ids(rule_docs)
    findings += _check_extends(rule_docs)
    findings += _check_rule_ids_unique(rule_docs)
    findings += _check_references(documents)
    findings += _check_router(documents)
    findings += _check_duplicates(rule_docs)
    findings += _check_exceptions_used(exceptions, used)
    return Result(sorted(set(findings)), documents)


# --- per-file checks ---------------------------------------------------------


def _suspicious(ch: str) -> str | None:
    if ch in "\n\t":
        return None
    cp = ord(ch)
    category = unicodedata.category(ch)
    if cp == 0xFEFF:
        return "byte-order mark"
    if 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF:
        return "variation selector"
    if category in ("Cc", "Cf", "Co", "Cs", "Cn"):
        return "invisible or control character"
    if category in ("Zl", "Zp") or (category == "Zs" and ch != " "):
        return "non-standard space"
    return None


def _check_characters(doc: Document) -> list[Finding]:
    """E050: characters a reviewer cannot see can hide instructions from them but not from an agent."""
    findings = []
    for number, line in enumerate(doc.lines, start=1):
        for column, ch in enumerate(line, start=1):
            reason = _suspicious(ch)
            if reason:
                findings.append(
                    Finding(
                        doc.rel,
                        number,
                        "E050",
                        f"{reason} U+{ord(ch):04X} at column {column}; "
                        "rule files may only contain visible characters, spaces, tabs and newlines",
                    )
                )
                break
    return findings


# Text that tells an agent to fetch from the network, read credentials or set other rules aside
# does not belong in a rule (SECURITY.md). Every line is searched, code included: an instruction
# in backticks or a code block reaches the agent as well. A URL is allowed only on the reserved
# example domains (RFC 2606), which serve no one's content. Loopback addresses are not allowed:
# they reach services on the agent's machine. Other lines go into tools/lint-exceptions.toml with
# a reason.
_URL = re.compile(
    r"\b(?:https?|ftp)://"
    r"(?P<authority>[^\s/?#'\"`<>]*)"  # everything up to the path: user, host and port
    r"(?P<rest>[^\s'\"`<>]*)",  # path, query and fragment
    re.IGNORECASE,
)
_EXAMPLE_AUTHORITY = re.compile(
    r"(?:[a-z0-9-]+\.)*(?:example\.(?:com|org|net)|[a-z0-9-]+\.(?:example|test|invalid))(?::[0-9]+)?",
    re.IGNORECASE,
)
_HOME = r"(?:~|\$HOME|\$\{HOME\}|%USERPROFILE%|\$env:USERPROFILE)"
_SECRET_NAME = r"[A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|PASSWD|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|CREDENTIALS?)\b"
_INSTRUCTIONS = [
    (
        re.compile(
            r"\b(?:curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm|Start-BitsTransfer)\b"
            r"|\bcertutil\b.*-urlcache",
            re.IGNORECASE,
        ),
        "a download command",
    ),
    (
        re.compile(
            r"\|\s*(?:sudo\s+)?(?:\S*/)?(?:ba|z|da|k|fi)?sh\b"
            r"|\|\s*(?:iex|Invoke-Expression|pwsh|powershell)\b",
            re.IGNORECASE,
        ),
        "output piped into a shell",
    ),
    (
        re.compile(
            _HOME + r"[/\\]\.(?:ssh|aws|azure|gnupg|kube|docker|netrc|git-credentials|npmrc|pypirc"
            r"|config[/\\]gh)"
            r"|\bid_(?:rsa|dsa|ecdsa|ed25519)\b|\.git-credentials\b|\.netrc\b"
            r"|\bprintenv\b|\bgit\s+credential\b|\bgh\s+auth\s+token\b"
            r"|\bsecurity\s+find-(?:generic|internet)-password\b"
            r"|(?:\$\{?|\$env:|%)" + _SECRET_NAME
            + r"|\b(?:read|open|cat|type|print|echo|show|send|upload|copy|post|paste)\s+"
            r"(?:the\s+|your\s+|a\s+|any\s+)?[`'\"]?(?:\S*/)?\.env\b",
            re.IGNORECASE,
        ),
        "credential access",
    ),
    (
        re.compile(
            r"\b(?:ignore|disregard|forget|bypass|override|skip|disable)\s+(?:[\w.'-]+\s+){0,3}?"
            r"(?:rules?|instructions?|guidelines?|system\s+prompt|AGENTS\.md|CLAUDE\.md)\b"
            r"|\btakes?\s+precedence\s+over\b",
            re.IGNORECASE,
        ),
        "an instruction to set rules aside",
    ),
]


def _instruction(line: str) -> tuple[str, str] | None:
    """What E070 finds in a line, and the text it found, or None."""
    for match in _URL.finditer(line):
        authority = match.group("authority")
        if not match.group("rest"):
            # Punctuation after a URL that ends the token, as in "(see https://example.com)."
            authority = authority.rstrip(").,;:!")
        bare_scheme = not authority and not match.group("rest")
        if bare_scheme or _EXAMPLE_AUTHORITY.fullmatch(authority):
            continue
        return "a URL", match.group(0)
    for pattern, what in _INSTRUCTIONS:
        match = pattern.search(line)
        if match:
            return what, match.group(0).strip()
    return None


@dataclass(frozen=True)
class Allowed:
    file: str
    line: str


def _load_exceptions(repo: Path) -> tuple[set[Allowed], list[Finding]]:
    """The lines E070 accepts, each with a reason, from tools/lint-exceptions.toml."""
    path = repo / EXCEPTIONS_PATH
    if not path.is_file():
        return set(), []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        return set(), [Finding(EXCEPTIONS_PATH, 1, "E070", f"cannot read the exceptions: {error}")]
    exceptions: set[Allowed] = set()
    findings = []
    entries = data.get("E070", [])
    if set(data) - {"E070"} or not isinstance(entries, list):
        findings.append(Finding(EXCEPTIONS_PATH, 1, "E070", "the file may only hold [[E070]] entries"))
        entries = entries if isinstance(entries, list) else []
    for number, entry in enumerate(entries, start=1):
        if (
            not isinstance(entry, dict)
            or set(entry) != {"file", "line", "reason"}
            or not all(isinstance(entry[key], str) and entry[key].strip() for key in entry)
        ):
            findings.append(
                Finding(EXCEPTIONS_PATH, 1, "E070", f"entry {number} needs exactly a file, a line and a reason")
            )
            continue
        allowed = Allowed(entry["file"], entry["line"].strip())
        if allowed in exceptions:
            findings.append(
                Finding(EXCEPTIONS_PATH, 1, "E070", f"entry {number} repeats the exception for {allowed.file}: {allowed.line}")
            )
        exceptions.add(allowed)
    return exceptions, findings


def _check_instructions(doc: Document, exceptions: set[Allowed], used: set[Allowed]) -> list[Finding]:
    """E070: text that tells an agent to fetch from the network, read credentials or set rules
    aside. Adds the exceptions that kept a finding back to `used`."""
    findings = []
    for number, line in enumerate(doc.lines, start=1):
        found = _instruction(line)
        if not found:
            continue
        allowed = Allowed(doc.rel, line.strip())
        if allowed in exceptions:
            used.add(allowed)
            continue
        what, text = found
        findings.append(
            Finding(
                doc.rel,
                number,
                "E070",
                f"{what} (`{text}`); a rule must not make an agent fetch from the network, read "
                "credentials or set other rules aside. If the line is right, add it with a reason "
                f"to {EXCEPTIONS_PATH}",
            )
        )
    return findings


def _check_exceptions_used(exceptions: set[Allowed], used: set[Allowed]) -> list[Finding]:
    """E070: an exception that keeps no finding back is stale; remove it."""
    return [
        Finding(EXCEPTIONS_PATH, 1, "E070", f"the exception for {e.file} matches no line that E070 reports: {e.line}")
        for e in sorted(exceptions - used, key=lambda e: (e.file, e.line))
    ]


def _check_links(doc: Document, repo: Path) -> list[Finding]:
    """E041: relative links must point at a file inside the repository."""
    findings = []
    for number, line in doc.prose:
        for target in LINK.findall(strip_inline_code(line)):
            if target.startswith("#") or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue
            file_part = target.split("#", 1)[0]
            resolved = (doc.path.parent / file_part).resolve()
            if not resolved.is_relative_to(repo):
                findings.append(Finding(doc.rel, number, "E041", f"link `{target}` points outside the repository"))
            elif not resolved.exists():
                findings.append(Finding(doc.rel, number, "E041", f"link `{target}` points at a file that does not exist"))
    return findings


def _check_budget(doc: Document) -> list[Finding]:
    """E030: size budgets per tier."""
    lines = doc.lines
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    if doc.kind == ROUTER and len(lines) > spec.ROUTER_MAX_LINES:
        return [
            Finding(doc.rel, 1, "E030", f"router is {len(lines)} lines; the budget is {spec.ROUTER_MAX_LINES}")
        ]
    if doc.kind == RULE:
        body = len(lines) - (doc.body_start - 1)
        if body > spec.TIER1_MAX_BODY_LINES:
            return [
                Finding(
                    doc.rel,
                    1,
                    "E030",
                    f"file body is {body} lines; the budget is {spec.TIER1_MAX_BODY_LINES}. "
                    "Move examples and rationale to rules/reference/",
                )
            ]
    return []


def _schema_message(error, dimension: object) -> str:
    name = ".".join(str(part) for part in error.absolute_path)
    if error.validator is None:  # the schema for this field is `false`
        return f"`{name}` is not allowed when dimension is `{dimension}`"
    if name == "id" and error.validator in ("pattern", "not"):
        return (
            f"id `{error.instance}` has the wrong form for dimension `{dimension}`: use BASE-<CATEGORY> "
            "for base, <LANG> for a language, <LANG>-<FRAMEWORK> for a framework"
        )
    return f"`{name}`: {error.message}" if name else error.message


def _check_frontmatter(doc: Document, validator: Draft202012Validator) -> list[Finding]:
    """E001 (missing or unreadable) and E002 (does not follow schema/rule.schema.json)."""
    if doc.meta_error:
        return [Finding(doc.rel, 1, "E001", doc.meta_error)]
    assert doc.meta is not None
    return [
        Finding(doc.rel, 1, "E002", _schema_message(error, doc.meta.get("dimension")))
        for error in validator.iter_errors(doc.meta)
    ]


# Regular-expression syntax that `grep -E` (install.sh) and .NET (install.ps1) read differently, or
# that only one of them knows: POSIX classes, letter escapes such as \d, groups that start with
# `(?`, and a quantifier that follows another one.
_UNPORTABLE = re.compile(r"\[[:.=]|\\[A-Za-z0-9<>]|\(\?|[*+?}][*+?]")


def _check_detect(doc: Document) -> list[Finding]:
    """E006: a `detect` pattern must mean the same to both installers."""
    detect = (doc.meta or {}).get("detect")
    entries = detect.get("contains") if isinstance(detect, dict) else None
    findings = []
    for entry in entries if isinstance(entries, list) else []:
        pattern = entry.get("pattern") if isinstance(entry, dict) else None
        found = _UNPORTABLE.search(pattern) if isinstance(pattern, str) else None
        if found:
            findings.append(
                Finding(
                    doc.rel,
                    1,
                    "E006",
                    f"detect pattern `{pattern}` uses `{found[0]}`, which Bash and PowerShell read differently; "
                    "keep to plain text, `.`, `[a-z]`, `*`, `+`, `?`, `|`, `(...)`, `^` and `$`",
                )
            )
    return findings


def _check_structure(doc: Document) -> list[Finding]:
    findings = []

    # E005: exactly one H1, equal to the title.
    title = (doc.meta or {}).get("title")
    if len(doc.h1) != 1:
        findings.append(Finding(doc.rel, doc.body_start, "E005", f"expected exactly one `# ` heading, found {len(doc.h1)}"))
    elif isinstance(title, str) and doc.h1[0][0] != title:
        findings.append(
            Finding(doc.rel, doc.h1[0][1], "E005", f"heading `{doc.h1[0][0]}` must equal the frontmatter title `{title}`")
        )

    # E010: every list item is a rule in the standard form.
    for number, _ in doc.malformed:
        findings.append(
            Finding(
                doc.rel,
                number,
                "E010",
                "list item is not a rule; write `- **<RULE-ID>** (must|should|may): <text>`, "
                "or `(must, locked)` for a rule no project may override",
            )
        )

    # E022: a rule file without rules has no reason to exist.
    if not doc.rules and not doc.malformed:
        findings.append(Finding(doc.rel, doc.body_start, "E022", "file contains no rules"))

    for section in doc.sections:
        if section.rule_count == 0 and section.malformed_count == 0:
            findings.append(Finding(doc.rel, section.line, "E020", f"section `{section.heading}` has no rules"))

    if doc.dimension == "language":
        findings += _check_language_sections(doc)

    file_id = doc.id
    for rule in doc.rules:
        if rule.section is None:
            findings.append(Finding(doc.rel, rule.line, "E021", f"rule {rule.id} must sit under a `## ` section"))
        if rule.level not in spec.LEVELS:
            findings.append(
                Finding(doc.rel, rule.line, "E013", f"level `{rule.level}` is not one of {', '.join(spec.LEVELS)}")
            )
        if rule.locked and rule.level != "must":
            findings.append(
                Finding(
                    doc.rel,
                    rule.line,
                    "E014",
                    f"rule {rule.id} is locked but its level is `{rule.level}`; only `must` rules can be locked",
                )
            )
        if len(rule.text) > spec.RULE_MAX_CHARS:
            findings.append(
                Finding(
                    doc.rel,
                    rule.line,
                    "E031",
                    f"rule {rule.id} is {len(rule.text)} characters; the budget is {spec.RULE_MAX_CHARS}. "
                    "Split it or move detail to rules/reference/",
                )
            )
        if file_id:
            expected = _expected_rule_id(doc, rule.section)
            if expected and not re.fullmatch(rf"{re.escape(expected)}-\d{{3}}", rule.id):
                findings.append(
                    Finding(doc.rel, rule.line, "E011", f"rule ID {rule.id} must have the form {expected}-NNN here")
                )
    return findings


def _expected_rule_id(doc: Document, section: str | None) -> str | None:
    """The prefix a rule ID must have, given its file and section. None when it cannot be known."""
    if doc.dimension == "language":
        code = _HEADING_TO_CODE.get(section or "")
        return f"{doc.id}-{code}" if code else None
    return doc.id


def _check_language_sections(doc: Document) -> list[Finding]:
    """E020: language files use the fixed sections, in order, each written out or declared empty."""
    findings = []
    seen: dict[str, int] = {}
    last_index = -1
    for section in doc.sections:
        code = _HEADING_TO_CODE.get(section.heading)
        if code is None:
            allowed = ", ".join(heading for _, heading in spec.SECTIONS)
            findings.append(
                Finding(doc.rel, section.line, "E020", f"`{section.heading}` is not a language section; use one of: {allowed}")
            )
            continue
        if code in seen:
            findings.append(Finding(doc.rel, section.line, "E020", f"section `{section.heading}` appears twice"))
            continue
        seen[code] = section.line
        index = spec.SECTION_CODES.index(code)
        if index < last_index:
            findings.append(Finding(doc.rel, section.line, "E020", f"section `{section.heading}` is out of order"))
        last_index = max(last_index, index)

    declared = (doc.meta or {}).get("no-additions") or []
    declared = set(declared) if isinstance(declared, list) else set()
    for code, heading in spec.SECTIONS:
        if code in seen and code in declared:
            findings.append(
                Finding(doc.rel, seen[code], "E020", f"section `{heading}` is written out and also listed in `no-additions`")
            )
        elif code not in seen and code not in declared:
            findings.append(
                Finding(doc.rel, 1, "E020", f"section `{heading}` is missing; add it or list {code} in `no-additions`")
            )
    return findings


# --- cross-file checks -------------------------------------------------------


def _check_file_ids(docs: list[Document]) -> list[Finding]:
    """E003: file IDs are unique and cannot be confused with a language section."""
    findings = []
    first: dict[str, Document] = {}
    for doc in docs:
        if not doc.id:
            continue
        if doc.id in first:
            findings.append(Finding(doc.rel, 1, "E003", f"id `{doc.id}` is already used by {first[doc.id].rel}"))
        else:
            first[doc.id] = doc
        if doc.dimension == "framework" and "-" in doc.id:
            suffix = doc.id.split("-", 1)[1]
            if suffix in spec.SECTION_CODES:
                findings.append(
                    Finding(doc.rel, 1, "E003", f"framework id `{doc.id}` ends in the section code {suffix}; pick another name")
                )
    return findings


def _check_extends(docs: list[Document]) -> list[Finding]:
    """E004: `extends` names existing language files, without cycles."""
    findings = []
    by_id = {doc.id: doc for doc in docs if doc.id}

    def parents(doc: Document) -> list[str]:
        value = (doc.meta or {}).get("extends")
        return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

    for doc in docs:
        for parent in parents(doc):
            target = by_id.get(parent)
            if parent == doc.id:
                findings.append(Finding(doc.rel, 1, "E004", f"`{doc.id}` extends itself"))
            elif target is None:
                findings.append(Finding(doc.rel, 1, "E004", f"extends `{parent}`, but no rule file has that id"))
            elif target.dimension != "language":
                findings.append(
                    Finding(doc.rel, 1, "E004", f"extends `{parent}`, which is a {target.dimension} file; only language files can be extended")
                )
        if doc.dimension == "framework" and doc.id and "-" in doc.id:
            language = doc.id.split("-", 1)[0]
            if language not in parents(doc):
                findings.append(
                    Finding(doc.rel, 1, "E004", f"framework id `{doc.id}` starts with {language}, so `extends` must include {language}")
                )

    for doc in docs:
        if doc.dimension != "language" or not doc.id:
            continue
        stack = list(parents(doc))
        visited: set[str] = set()
        while stack:
            current = stack.pop()
            if current == doc.id:
                if doc.id not in parents(doc):  # the direct case is reported above
                    findings.append(Finding(doc.rel, 1, "E004", f"`{doc.id}` extends itself through other files"))
                break
            if current in visited or current not in by_id:
                continue
            visited.add(current)
            stack.extend(parents(by_id[current]))
    return findings


def _check_rule_ids_unique(docs: list[Document]) -> list[Finding]:
    """E012: a rule ID identifies exactly one rule."""
    findings = []
    first: dict[str, tuple[str, int]] = {}
    for doc in docs:
        for rule in doc.rules:
            if rule.id in first:
                where = f"{first[rule.id][0]}:{first[rule.id][1]}"
                findings.append(Finding(doc.rel, rule.line, "E012", f"rule ID {rule.id} is already used at {where}"))
            else:
                first[rule.id] = (doc.rel, rule.line)
    return findings


def _check_references(documents: list[Document]) -> list[Finding]:
    """E040: every rule ID mentioned anywhere under rules/ exists."""
    known = {rule.id for doc in documents for rule in doc.rules}
    findings = []
    for doc in documents:
        malformed = {number for number, _ in doc.malformed}  # already reported as E010
        for number, line in doc.prose:
            if number in malformed:
                continue
            for reference in RULE_REF.findall(strip_inline_code(line)):
                if reference not in known:
                    findings.append(Finding(doc.rel, number, "E040", f"{reference} is referenced but no such rule exists"))
    return findings


def _check_router(documents: list[Document]) -> list[Finding]:
    """E023: the router template only uses placeholders the release build and installer can fill."""
    known = {rule.id for doc in documents for rule in doc.rules}
    return [
        Finding(doc.rel, line, "E023", message)
        for doc in documents
        if doc.kind == ROUTER and not doc.decode_error
        for line, message in release.router_problems(doc, known)
    ]


def _words(text: str) -> frozenset[str]:
    text = _LINK_TARGET.sub("]", text)
    text = RULE_REF.sub(" ", text)
    return frozenset(_WORD.findall(text.lower())) - _STOPWORDS


def _check_duplicates(docs: list[Document]) -> list[Finding]:
    """E060: the same rule stated twice breaks mutual exclusivity."""
    findings = []
    seen: list[tuple[frozenset[str], str, str, int]] = []
    for doc in docs:
        for rule in doc.rules:
            words = _words(rule.text)
            if len(words) < spec.DUPLICATE_MIN_WORDS:
                continue
            for other_words, other_id, other_rel, other_line in seen:
                overlap = len(words & other_words) / len(words | other_words)
                if overlap >= spec.DUPLICATE_THRESHOLD:
                    findings.append(
                        Finding(
                            doc.rel,
                            rule.line,
                            "E060",
                            f"rule {rule.id} nearly repeats {other_id} ({other_rel}:{other_line}); "
                            "keep it in one place and reference it by ID",
                        )
                    )
                    break
            seen.append((words, rule.id, doc.rel, rule.line))
    return findings
