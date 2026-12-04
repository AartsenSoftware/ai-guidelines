"""Each test breaks one thing in a valid sample tree and expects the linter to name it."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from aig import spec
from aig.cli import main
from aig.lint import lint

REPO = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "valid"

BASE = "rules/base/security-operations.md"
JS = "rules/languages/javascript.md"
TS = "rules/languages/typescript.md"
REACT = "rules/frameworks/javascript/react.md"
REFERENCE = "rules/reference/languages/javascript.md"
ROUTER = "rules/router.md"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    (tmp_path / "schema").mkdir()
    shutil.copy(REPO / "schema" / "rule.schema.json", tmp_path / "schema")
    return tmp_path


def replace(repo: Path, rel: str, old: str, new: str) -> None:
    path = repo / rel
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not found in {rel}"
    path.write_text(text.replace(old, new), encoding="utf-8")


def append(repo: Path, rel: str, extra: str) -> None:
    path = repo / rel
    path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")


def codes(repo: Path) -> set[str]:
    return {finding.code for finding in lint(repo).findings}


def test_valid_tree_passes(repo: Path) -> None:
    result = lint(repo)
    assert result.findings == []
    assert len(result.documents) == 6
    assert result.rule_count == 12


def test_section_codes_match_schema() -> None:
    schema = json.loads((REPO / "schema" / "rule.schema.json").read_text(encoding="utf-8"))
    assert tuple(schema["properties"]["no-additions"]["items"]["enum"]) == spec.SECTION_CODES


# (description, file, text to find, replacement, codes the linter must report — exactly these)
REPLACEMENTS = [
    ("frontmatter missing", BASE, "---\nid: BASE-SEC", "id: BASE-SEC", {"E001"}),
    ("unknown frontmatter field", BASE, "dimension: base", "dimension: base\nowner: someone", {"E002"}),
    ("base file with globs", BASE, "dimension: base", 'dimension: base\nglobs: ["**/*"]', {"E002"}),
    ("base file without load-when", BASE, "load-when: ", "title-2: ", {"E002"}),
    ("framework without detect", REACT, "detect:\n  contains:\n    - file: package.json\n      pattern: '\"react\"'\n", "", {"E002"}),
    ("detect pattern with a letter escape", REACT, "pattern: '\"react\"'", "pattern: 'react\\d'", {"E006"}),
    ("detect pattern with a POSIX class", REACT, "pattern: '\"react\"'", "pattern: 'react[[:space:]]'", {"E006"}),
    ("detect pattern with a lazy quantifier", REACT, "pattern: '\"react\"'", "pattern: 'rea+?ct'", {"E006"}),
    ("duplicate file id", TS, "id: TS", "id: JS", {"E003", "E004", "E011"}),
    ("framework named like a section", REACT, "JS-REACT", "JS-TEST", {"E003"}),
    ("extends an unknown file", TS, "extends: [JS]", "extends: [XX]", {"E004"}),
    ("extends in a circle", JS, "title: JavaScript", "title: JavaScript\nextends: [TS]", {"E004"}),
    ("framework id does not match extends", REACT, "extends: [JS]", "extends: [TS]", {"E004"}),
    ("heading differs from title", JS, "# JavaScript", "# JS rules", {"E005"}),
    ("list item that is not a rule", JS, "## Naming\n", "## Naming\n\n- Use clear names.\n", {"E010"}),
    ("rule without a level", BASE, "**BASE-SEC-003** (should):", "**BASE-SEC-003**:", {"E010"}),
    ("rule ID from another section", JS, "**JS-ERR-001**", "**JS-NAME-002**", {"E011"}),
    ("rule ID from another file", BASE, "**BASE-SEC-003**", "**BASE-OPS-003**", {"E011"}),
    ("rule ID used twice", BASE, "**BASE-SEC-003**", "**BASE-SEC-001**", {"E012"}),
    ("unknown level", BASE, "(should)", "(shall)", {"E013"}),
    ("locked rule that is not a must", BASE, "**BASE-SEC-003** (should):", "**BASE-SEC-003** (should, locked):", {"E014"}),
    ("lock marker misspelled", BASE, "**BASE-SEC-003** (should):", "**BASE-SEC-003** (must,locked):", {"E010"}),
    ("unknown language section", JS, "## Naming", "## Names", {"E020"}),
    ("section neither written nor declared", JS, "no-additions: [TYPE, ", "no-additions: [", {"E020"}),
    ("section written and declared", JS, "no-additions: [", "no-additions: [NAME, ", {"E020"}),
    (
        "rule above the first section",
        BASE,
        "# Security and operations\n",
        "# Security and operations\n\n- **BASE-SEC-009** (may): Rotate credentials on a schedule set by the service owner.\n",
        {"E021"},
    ),
    ("rule longer than the budget", BASE, "Keep secrets out of source control;", "Keep secrets out " + "of sight and " * 40 + ";", {"E031"}),
    ("reference to a rule that does not exist", JS, "applies BASE-SEC-002", "applies BASE-SEC-042", {"E040"}),
    ("reference file names a rule that does not exist", REFERENCE, "## JS-SEC-001", "## JS-SEC-099", {"E040"}),
    ("link to a missing file", JS, "javascript.md#js-sec-001", "missing.md#js-sec-001", {"E041"}),
    ("link out of the repository", JS, "../reference/languages/javascript.md", "../../../outside.md", {"E041"}),
    ("zero-width space", BASE, "Keep secrets", "Keep​ secrets", {"E050"}),
    ("right-to-left override", BASE, "Keep secrets", "Keep ‮secrets", {"E050"}),
    ("non-breaking space", BASE, "Keep secrets", "Keep secrets", {"E050"}),
    ("invisible tag characters", BASE, "Keep secrets", "Keep secrets\U000e0069\U000e0067", {"E050"}),
    ("byte-order mark", BASE, "---\nid: BASE-SEC", "﻿---\nid: BASE-SEC", {"E001", "E050"}),
]


@pytest.mark.parametrize(
    ("rel", "old", "new", "expected"),
    [case[1:] for case in REPLACEMENTS],
    ids=[case[0] for case in REPLACEMENTS],
)
def test_broken_rule_is_rejected(repo: Path, rel: str, old: str, new: str, expected: set[str]) -> None:
    replace(repo, rel, old, new)
    assert codes(repo) == expected


def test_section_out_of_order(repo: Path) -> None:
    replace(repo, TS, "no-additions: [TOOL, NAME, ", "no-additions: [TOOL, ")
    append(repo, TS, "\n## Naming\n\n- **TS-NAME-001** (should): Name interfaces like classes, without an `I` prefix.\n")
    assert codes(repo) == {"E020"}


def test_empty_section(repo: Path) -> None:
    append(repo, BASE, "\n## Deployment\n")
    assert codes(repo) == {"E020"}


def test_file_without_rules(repo: Path) -> None:
    (repo / "rules/base/core-workflow.md").write_text(
        "---\nid: BASE-FLOW\ndimension: base\ntitle: Core workflow\nload-when: Any task\n---\n\n# Core workflow\n",
        encoding="utf-8",
    )
    assert codes(repo) == {"E022"}


def test_rule_file_over_budget(repo: Path) -> None:
    append(repo, BASE, "\n" + "Filler paragraph.\n" * (spec.TIER1_MAX_BODY_LINES + 1))
    assert codes(repo) == {"E030"}


def test_router_over_budget(repo: Path) -> None:
    append(repo, ROUTER, "Filler line.\n" * (spec.ROUTER_MAX_LINES + 1))
    assert codes(repo) == {"E030"}


def test_file_that_is_not_utf8(repo: Path) -> None:
    (repo / "rules/base/binary.md").write_bytes(b"\xff\xfe\x00---")
    assert codes(repo) == {"E001"}


def test_same_rule_in_two_files(repo: Path) -> None:
    append(repo, REACT, "- **JS-REACT-003** (must): Reject promises with `Error` objects, never with plain strings or objects.\n")
    result = lint(repo)
    assert {f.code for f in result.findings} == {"E060"}
    assert "JS-ERR-001" in result.findings[0].message


def test_code_is_not_scanned_for_rule_references(repo: Path) -> None:
    # The fixture's reference file mentions AES-GCM-256 inside a code block; inline code is ignored too.
    replace(repo, JS, "with `Error` objects", "with `Error` objects (see `AES-GCM-256`)")
    assert codes(repo) == set()


def test_cli_exit_codes_and_output(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(repo), "lint"]) == 0
    capsys.readouterr()

    replace(repo, BASE, "(should)", "(shall)")
    assert main(["--repo", str(repo), "lint"]) == 1
    assert f"{BASE}:20: E013" in capsys.readouterr().out

    assert main(["--repo", str(repo), "lint", "--format", "github"]) == 1
    assert capsys.readouterr().out.startswith(f"::error file={BASE},line=20,title=E013::")


def test_cli_outside_a_repository(tmp_path: Path) -> None:
    assert main(["--repo", str(tmp_path), "lint"]) == 2


def test_coverage_matrix(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(repo), "coverage"]) == 0
    out = capsys.readouterr().out
    assert "| Section | JS | TS |" in out
    assert "| Types | = | 2 |" in out
    assert "| Security | 1 | = |" in out
    assert "| JS-REACT – React | JS | 2 |" in out
    assert "| BASE-SEC – Security and operations | 3 |" in out
