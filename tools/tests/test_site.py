"""The rule index and the sources of the documentation site."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from aig.cli import main
from aig.site import REPO_URL

REPO = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "valid"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    (tmp_path / "schema").mkdir()
    shutil.copy(REPO / "schema" / "rule.schema.json", tmp_path / "schema")
    (tmp_path / "VERSION").write_text("1.2.3\n", encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\nSee the [guide](docs/guide/style.md#ids).\n", encoding="utf-8")
    (tmp_path / "CONTRIBUTING.md").write_text("# Contributing\n\nUpdate the [changelog](CHANGELOG.md).\n", encoding="utf-8")
    (tmp_path / "SECURITY.md").write_text("# Security\n", encoding="utf-8")
    (tmp_path / "docs" / "guide").mkdir(parents=True)
    (tmp_path / "docs" / "index.md").write_text("# Home\n\n[Style](guide/style.md) and [external](https://example.com/a.md).\n", encoding="utf-8")
    (tmp_path / "docs" / "guide" / "style.md").write_text(
        "# Style\n\n"
        "[Changelog](../../CHANGELOG.md), [schema](../../schema/rule.schema.json), [home](../index.md#top),\n"
        "[rules folder](../../rules) and `[not a link](../../CHANGELOG.md)`.\n\n"
        "```markdown\n[in a code block](../../CHANGELOG.md)\n```\n",
        encoding="utf-8",
    )
    return tmp_path


def read(repo: Path, page: str) -> str:
    return (repo / "build" / "docs" / page).read_text(encoding="utf-8")


def test_index_lists_every_rule_with_level_and_lock(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--repo", str(repo), "index"]) == 0
    index = json.loads(capsys.readouterr().out)
    assert index["version"] == "1.2.3"
    ids = [rule["id"] for rule in index["rules"]]
    assert ids == sorted(ids) and len(ids) == 12
    by_id = {rule["id"]: rule for rule in index["rules"]}
    assert by_id["BASE-SEC-001"] == {
        "id": "BASE-SEC-001",
        "level": "must",
        "locked": True,
        "dimension": "base",
        "file": "rules/base/security-operations.md",
    }
    assert by_id["JS-REACT-001"]["locked"] is False and by_id["JS-REACT-001"]["level"] == "should"


def test_site_links_are_rewritten(repo: Path) -> None:
    assert main(["--repo", str(repo), "site"]) == 0

    style = read(repo, "guide/style.md")
    assert "[Changelog](../changelog.md)" in style
    assert f"[schema]({REPO_URL}/blob/main/schema/rule.schema.json)" in style
    assert "[home](../index.md#top)" in style
    assert f"[rules folder]({REPO_URL}/tree/main/rules)" in style
    assert "`[not a link](../../CHANGELOG.md)`" in style
    assert "[in a code block](../../CHANGELOG.md)" in style

    assert "[Style](guide/style.md) and [external](https://example.com/a.md)" in read(repo, "index.md")
    assert "[guide](guide/style.md#ids)" in read(repo, "changelog.md")
    assert "[changelog](changelog.md)" in read(repo, "contributing.md")
    assert read(repo, "security.md") == "# Security\n"


def test_site_rule_reference(repo: Path) -> None:
    path = repo / "rules/base/security-operations.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("validate it at the boundary.", "validate it at the boundary, as text | bytes or `a|b`."),
        encoding="utf-8",
    )
    assert main(["--repo", str(repo), "site"]) == 0

    base = read(repo, "rules/base.md")
    assert '| <code id="base-sec-001">BASE-SEC-001</code> | must, locked | Keep secrets' in base
    assert "as text \\| bytes or `a|b`." in base
    assert "loaded when: handling secrets" in base

    languages = read(repo, "rules/languages.md")
    assert "this applies [BASE-SEC-002](base.md#base-sec-002)." in languages
    assert f"[Background]({REPO_URL}/blob/main/rules/reference/languages/javascript.md#js-sec-001)" in languages
    assert "builds on `JS`" in languages
    assert languages.index("## JavaScript") < languages.index("## TypeScript")

    overview = read(repo, "rules/index.md")
    assert "| [Base rules](base.md) | 1 | 3 | 1 |" in overview
    assert "| [Framework rules](frameworks.md) | 1 | 2 | 0 |" in overview
    assert "| Types | = | 2 |" in overview


def test_site_without_rules_says_so(repo: Path) -> None:
    shutil.rmtree(repo / "rules")
    assert main(["--repo", str(repo), "site"]) == 0
    assert "No rules have been published in this dimension yet." in read(repo, "rules/base.md")
    assert "Coverage by language" not in read(repo, "rules/index.md")


def test_site_rebuild_removes_stale_pages(repo: Path) -> None:
    assert main(["--repo", str(repo), "site"]) == 0
    stale = repo / "build" / "docs" / "stale.md"
    stale.write_text("old\n", encoding="utf-8")
    assert main(["--repo", str(repo), "site"]) == 0
    assert not stale.exists()


@pytest.mark.parametrize("output", ["docs", ".", "docs/guide/..", "docs/guide", "docs/new", "schema", ".."])
def test_site_refuses_to_delete_anything_it_did_not_create(repo: Path, output: str) -> None:
    assert main(["--repo", str(repo), "site", "--output", output]) == 2
    assert (repo / "docs" / "index.md").exists()
    assert (repo / "docs" / "guide" / "style.md").exists()
    assert (repo / "schema" / "rule.schema.json").exists()


def test_site_accepts_an_empty_directory_outside_the_repository(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    output = tmp_path_factory.mktemp("elsewhere")
    assert main(["--repo", str(repo), "site", "--output", str(output)]) == 0
    assert (output / "index.md").exists()


def test_site_publishes_the_licence_notice(repo: Path) -> None:
    assert main(["--repo", str(repo), "site"]) == 0
    assert not (repo / "build/docs/rules/notice.md").exists()
    assert "licence notice" not in read(repo, "rules/base.md")

    (repo / "rules" / "NOTICE").write_text("Third-party material\n\nMIT License\nCopyright (c) 2025 Someone\n", encoding="utf-8")
    shutil.rmtree(repo / "build")
    assert main(["--repo", str(repo), "site"]) == 0
    notice = read(repo, "rules/notice.md")
    assert notice.startswith("# Licence notice\n\n```text\nThird-party material\n") and "Copyright (c) 2025 Someone\n```\n" in notice
    for page in ("index.md", "base.md", "languages.md", "frameworks.md"):
        text = read(repo, f"rules/{page}")
        assert "see the [licence notice](notice.md)." in text
        assert text.index("licence notice") < text.index("\n## ")

