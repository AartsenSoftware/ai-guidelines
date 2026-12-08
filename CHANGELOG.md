# Changelog

Version numbers follow the scheme in the [project plan](docs/PLAN.md): a major release means
every project must update, a minor release adds or changes content that can wait, and a patch
release only changes wording. While the version is 0.x, falling behind on versions only gives a
warning; invalid overrides are refused from the first release on.

## Unreleased

Version bump: major, for the new `must` rules, the newly locked BASE-SEC-001 and the removed
rule files.

Before updating, a project that lists `GO`, `JAVA` or `SH` under `languages`, or `JAVA-SPRING`
or `TS-EXPRESS` under `frameworks`, in `.ai-guidelines/config.yml` must remove them there, and
any override of their rules. Otherwise the update stops with an error.

### Rules

- Refactoring, after the catalog of Martin Fowler's *Refactoring*, 2nd edition:
  - `must`: when creating commits, keep a refactoring and a change in behaviour apart
    (BASE-FLOW-002); refactor only code the current task changes or depends on, and propose other
    refactorings to the user (BASE-ARCH-002); treat a change to a published interface as a change in behaviour
    (BASE-ARCH-003); start a refactoring only from a passing test suite (BASE-ARCH-004).
  - `should`: name refactorings in commit messages by their catalog name (BASE-FLOW-003); name
    structural review findings by their code smell and the refactoring that removes it
    (BASE-FLOW-004); add tests that pin down current behaviour before refactoring untested code
    (BASE-ARCH-005).
- Security and operations: `must, locked`: keep secrets out of source control (BASE-SEC-001),
  in place of the placeholder rule. No project can override it.
- New rule files. Like the other files, each holds one placeholder `must` rule until its rules
  are written: follow the project's existing conventions for its subject. On their own these are
  minor changes.
  - Vue framework (`TS-VUE`, TS-VUE-001): detected through `"vue"` in `package.json`, loaded for
    `**/*.vue`.
  - PHP language (`PHP`, PHP-TOOL-001): detected through `composer.json` or any `*.php` file,
    loaded for `**/*.php`.
  - Laravel framework (`PHP-LARAVEL`, PHP-LARAVEL-001): detected through `"laravel/framework"` in
    `composer.json`, loaded for `**/*.php`.
- Removed rule files: the languages Go (`GO`), Java (`JAVA`) and Bash (`SH`), and the frameworks
  Spring Boot (`JAVA-SPRING`) and Express (`TS-EXPRESS`), each with its placeholder rule. Their
  IDs are not reused.
- Router: quotes BASE-ARCH-002, so agents see it on every task, unless a project override waives
  or replaces it.
- Reference files for core workflow and architecture and design.

## 0.1.0

The first release. The maintainers write the rules from scratch for Aartsen; until a rule file is
written, it holds one placeholder rule.

### Rules

- Six base files (core workflow, security and operations, testing and quality, architecture and
  design, advanced practices, AI development), nine languages (Python, TypeScript, Go, C#, Rust,
  Java, Bash, HTML, CSS) and five frameworks (Django, FastAPI, React, Express, Spring Boot). Each
  file holds one placeholder `must` rule, `<ID>-001` or `<ID>-TOOL-001`: follow the project's
  existing conventions for its subject. A language file lists its other sections under
  `no-additions` until they are written.
- Rule file format: frontmatter schema, rule IDs, the fixed sections of a language file, and the
  levels `must`, `should` and `may`. `(must, locked)` marks a rule that no project may override.
- Router: the block in `AGENTS.md` that tells an agent which rule file to read for which work,
  with the project's overrides.
- Rule style guide.

### Installation

- Installers for Bash (`install.sh`, from Bash 3.2) and PowerShell (`install.ps1`, Windows
  PowerShell 5.1 and PowerShell 7). They take the same options and give the same result, byte
  for byte. They detect the project's languages and frameworks, copy the matching rules into
  `.ai-guidelines/`, write the router into `AGENTS.md`, and check the release archive against its
  published checksum. `--agents claude` also sets up Claude Code, through a `CLAUDE.md` that
  imports `AGENTS.md`. `--version` installs a given release, and `--from` installs from a release
  directory or archive on disk, without downloading.
- `lock.json` records the version, the commit, and checksums of the installed rules, the release
  data and the scripts.
  `.ai-guidelines/.gitattributes` stops Git from changing the line endings of the installed
  files.
- `ai-guidelines.sh` and `ai-guidelines.ps1` in `.ai-guidelines/`, so every member of a team can
  run the commands below in Bash or in PowerShell. `apply` writes the router again after a change
  to `config.yml`.
- Project overrides: waive or replace a rule in `.ai-guidelines/config.yml`, with a reason.
  Overrides of locked rules are refused.

### Keeping up to date

- `check` changes nothing. It reports installed files that differ from `lock.json`, an invalid
  configuration or override, and a router in `AGENTS.md` that `config.yml` would not give; those
  end with exit code 2. It then compares the installed version with the release list of the
  latest release: behind on a minor or patch release, or on a required release inside its grace
  period, gives a warning; behind on a required release after its grace period fails with exit
  code 1, from version 1.0.0 on. If the list cannot be downloaded or read, it warns and passes.
  `--releases PATH` reads the list from disk.
- `update` installs the latest release, or the one named with `--version` or `--from`, with the
  project's `config.yml`.
- `hook` writes a Git pre-push hook that runs `check` before every push; `hook --remove` removes
  it.
- `releases.json` lists every release with its date, and marks the releases every project must
  update to with a reason and a grace period (7 days unless the release says otherwise). Each
  release publishes it, with a plain-text copy `releases.tsv` for the installers.
- Reusable workflows for projects on GitHub: `check.yml` runs `check` on pull requests and pushes,
  with its problems as annotations and its output in the job summary; `update.yml` runs `update`
  on the project's schedule and opens a pull request with the new version and the changelog
  entries since the installed version.

### Tooling in this repository

- Linter (`aig lint`), with checks on the format, the IDs, duplicates, the size of a file, hidden
  Unicode (E050), and text that makes an agent fetch from the network, read credentials or set
  other rules aside (E070). The lines E070 accepts are listed with a reason in
  `tools/lint-exceptions.toml`.
- Coverage matrix (`aig coverage`), rule index (`aig index`), release build (`aig release`) and
  load tests for Codex and Claude Code (`aig load-test`).
- Documentation site, built with Zensical and published on GitHub Pages, with a rule reference
  generated from `rules/`.
- Workflows: lint and tests on Ubuntu and Windows for every pull request, the site build, the
  release, and a test of the documented install commands against each published release.

### Security

- `main` takes changes only through a pull request that a maintainer other than its author
  approves, with the checks passing. Release tags can be created only by administrators and
  cannot be moved or deleted, and releases are immutable.
- The Release workflow attests the archive, the installers and the release list, and checks the
  attestations after publishing; SECURITY.md shows how to verify them.
- Every action is pinned to a commit, and Dependabot proposes updates. Secret scanning with push
  protection is on.
