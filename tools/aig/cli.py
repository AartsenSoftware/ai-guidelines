"""Command line: `aig lint`, `aig coverage`, `aig index`, `aig site`, `aig release` and `aig load-test`.
Run from the repository root."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from . import coverage, fs, loadtest, release, site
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

    release_parser = commands.add_parser("release", help="build the release payload, its archive and the installer")
    release_parser.add_argument(
        "--output",
        type=Path,
        default=Path("dist/release"),
        help="directory to (re)create, relative to the repository root (default: dist/release)",
    )
    release_parser.add_argument("--commit", help="commit to record in the payload (default: the current git commit)")

    load_parser = commands.add_parser(
        "load-test", help="let real coding agents do the tasks in tests/load/cases.toml (costs money)"
    )
    load_parser.add_argument(
        "--agent", action="append", choices=loadtest.AGENTS, help="agent to run; repeat for more (default: all)"
    )
    load_parser.add_argument("--case", action="append", default=[], help="case to run; repeat for more (default: all)")
    load_parser.add_argument("--jobs", type=int, default=4, help="runs at the same time (default: 4)")
    load_parser.add_argument("--model", help="model to ask each agent for (default: the agent's own default)")
    load_parser.add_argument(
        "--claude-config",
        type=Path,
        default=loadtest.DEFAULT_CLAUDE_CONFIG,
        help="Claude Code profile for the load test only, signed in once by hand (default: ~/.config/aig/load-test-claude)",
    )
    load_parser.add_argument(
        "--output",
        type=Path,
        default=Path.home() / ".cache" / "aig-load-test",
        help="directory for the results, outside the repository (default: ~/.cache/aig-load-test)",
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
    if args.command == "release":
        return _release(args)
    if args.command == "load-test":
        return _load_test(args)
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
    output = args.output if args.output.is_absolute() else repo / args.output
    refusal = fs.recreate(repo, output, site.MARKER)
    if refusal:
        print(f"aig: refusing to recreate the output directory: {refusal}", file=sys.stderr)
        return 2
    site.build(repo, output.resolve(), load_documents(repo))
    print(f"site sources written to {output.resolve()}", file=sys.stderr)
    return 0


def _release(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    result = lint(repo)
    if result.findings:
        print(f"aig: {len(result.findings)} lint problem(s); run `aig lint` and fix them before building a release", file=sys.stderr)
        return 1
    commit = args.commit or _git_commit(repo)
    output = args.output if args.output.is_absolute() else repo / args.output
    refusal = fs.recreate(repo, output, release.MARKER)
    if refusal:
        print(f"aig: refusing to recreate the output directory: {refusal}", file=sys.stderr)
        return 2
    try:
        release.build(repo, output.resolve(), result.documents, commit)
    except release.ReleaseError as error:
        print(f"aig: {error}", file=sys.stderr)
        return 1
    print(f"release written to {output.resolve()}", file=sys.stderr)
    return 0


def _load_test(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    output = args.output.expanduser().resolve()
    if output.is_relative_to(repo):
        # The agents would also read this repository's own AGENTS.md.
        print("aig: the load test output must be outside the repository", file=sys.stderr)
        return 2
    try:
        return loadtest.main(repo, args.agent or list(loadtest.AGENTS), args.case, output, max(1, args.jobs), args.model,
                             args.claude_config.expanduser())
    except (RuntimeError, ValueError, release.ReleaseError) as error:
        print(f"aig: {error}", file=sys.stderr)
        return 1


def _git_commit(repo: Path) -> str:
    try:
        done = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return done.stdout.strip() or "unknown"


if __name__ == "__main__":
    sys.exit(main())
