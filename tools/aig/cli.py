"""Command line: `aig lint`, `aig coverage`, `aig index` and `aig site`. Run from the repository root."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import coverage, site
from .lint import SCHEMA_PATH, Finding, lint, load_documents


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aig", description="Tools for the AI Guidelines repository.")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="repository root (default: current directory)")
    commands = parser.add_subparsers(dest="command", required=True)

    lint_parser = commands.add_parser("lint", help="check every file under rules/")
    lint_parser.add_argument(
        "--format",
        choices=("text", "github"),
        default="text",
        help="`github` prints annotations that GitHub Actions shows on the pull request",
    )

    coverage_parser = commands.add_parser("coverage", help="print the coverage matrix as Markdown")
    coverage_parser.add_argument("--output", type=Path, help="write to this file instead of standard output")

    index_parser = commands.add_parser("index", help="print every rule with its level and lock as JSON")
    index_parser.add_argument("--output", type=Path, help="write to this file instead of standard output")

    site_parser = commands.add_parser("site", help="assemble the sources of the documentation site")
    site_parser.add_argument(
        "--output",
        type=Path,
        default=Path("build/docs"),
        help="directory to (re)create, relative to the repository root (default: build/docs)",
    )

    args = parser.parse_args(argv)
    if not (args.repo / SCHEMA_PATH).is_file():
        print(f"aig: {SCHEMA_PATH} not found under {args.repo}; run from the repository root or pass --repo", file=sys.stderr)
        return 2

    if args.command == "lint":
        return _lint(args)
    if args.command == "coverage":
        return _emit(coverage.render(load_documents(args.repo.resolve())), args.output)
    if args.command == "index":
        repo = args.repo.resolve()
        return _emit(site.build_index(repo, load_documents(repo)), args.output)
    return _site(args)


def _lint(args: argparse.Namespace) -> int:
    result = lint(args.repo)
    for finding in result.findings:
        print(_format(finding, args.format))
    count = len(result.findings)
    summary = f"{len(result.documents)} files, {result.rule_count} rules, {count} problem{'' if count == 1 else 's'}"
    print(summary, file=sys.stderr)
    return 1 if result.findings else 0


def _format(finding: Finding, style: str) -> str:
    if style == "github":
        message = finding.message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        return f"::error file={finding.path},line={finding.line},title={finding.code}::{message}"
    return f"{finding.path}:{finding.line}: {finding.code} {finding.message}"


def _emit(text: str, output: Path | None) -> int:
    if output:
        output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def _site(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    docs = repo / "docs"
    # The output directory is deleted and recreated, so be strict about what it may be.
    output = (args.output if args.output.is_absolute() else repo / args.output).resolve()
    if docs.is_relative_to(output) or output.is_relative_to(docs):
        print(f"aig: refusing to recreate {output}: it contains or sits inside docs/", file=sys.stderr)
        return 2
    if output.exists() and any(output.iterdir()) and not (output / site.MARKER).is_file():
        print(f"aig: refusing to recreate {output}: it exists and was not created by `aig site`", file=sys.stderr)
        return 2
    site.build(repo, output, load_documents(repo))
    print(f"site sources written to {output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
