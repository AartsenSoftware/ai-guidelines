# Changelog

Version numbers follow the scheme in the [project plan](docs/PLAN.md): a major release means
every project must update, a minor release adds or changes content that can wait, and a patch
release only changes wording. While the version is 0.x, falling behind on versions only gives a
warning; invalid overrides are refused from the first release on.

## Unreleased

No version bump: the rules do not change.

### Changed

- The project plan marks Phase 4 as done. The framework starter set is the five frameworks that
  centralized-rules covers (Django, FastAPI, React, Express, Spring Boot); a framework is added
  when a project needs it, from rules a human has written. The thin C#, Java and Rust files and
  the 90 upstream statements that did not fit the size budget are accepted as they are.
- The project plan records the Phase 5 result for Claude Code: the `CLAUDE.md` import of
  `AGENTS.md` stays its adapter. Native rules in `.claude/rules/` were load-tested and dropped,
  because Claude already read the rule files the router names before editing, and the copies
  loaded late or not at all.
- The project plan marks the load tests for Codex and Claude Code in Phase 7 as done.

### Added

- `releases.json` lists every release with its date, and marks the releases every project must
  update to with a reason and a grace period (7 days unless the release says otherwise). 0.3.0
  and 0.4.0 are marked, because they would have been major releases. `aig release` checks the list
  against VERSION and the changelog, and the Release workflow publishes it, with a plain-text copy
  `releases.tsv` for the installers, as assets of each release. No version bump on its own: the
  rules and the installers do not change. The `check` command that will read it is a minor
  change.
- `aig load-test`: lets Codex and Claude Code do the tasks in `tests/load/cases.toml` in the
  sample project with a release built from the working tree, and checks which rule files they read
  before their first edit, which files they changed and whether the project's tests pass. It runs
  the real agents in a sandbox on Linux, so it is not part of the pull request checks; see
  CONTRIBUTING.md.

### Tests

- The tests no longer name rules or quote their text: they take the rules they need from
  `rules/`, so rules can be added, changed and removed by hand without changing a test. The load
  test's checks name rule files, and its override case finds its rule by the text it contains.

## 0.4.0

Authentication is required on each entry point reachable over a network, except one that must
be public. In a project without authentication, an agent asks which authentication to add before
it adds or changes an entry point that needs it. The AI development rules load only for work on
LLM features and machine learning models, and for reviews of AI-generated code. Tightening a
`must` rule and adding one would be a major release; while the version is 0.x it is the next
minor. In a project without authentication, decide on authentication or override BASE-SEC-024
in `.ai-guidelines/config.yml`; until then, agents stop and ask before they add or change an
entry point that BASE-SEC-024 requires to be authenticated.

### Changed

- BASE-SEC-024 applies to each entry point instead of to the project as a whole: every entry
  point reachable over a network requires authentication, MVPs included, unless it must be
  public. The reference file gives examples of both. In the Codex test of 0.3.0 the rule was
  loaded, but an agent added an endpoint without authentication and did not mention it.
- BASE-SEC-025 says what basic authorization means: decide which users may use each
  authenticated entry point and refuse everyone else.
- The AI development rules (`base/ai-development.md`) load only when a task builds, reviews or
  operates LLM features or machine learning models, or when an agent is asked to review
  AI-generated code. Before, the condition included "working with an AI coding agent", which
  every coding agent matched, so the file was loaded on every task.

### Added

- BASE-SEC-103 (must): before an agent adds or changes an entry point that BASE-SEC-024
  requires to be authenticated, in a project without authentication, it asks which
  authentication to add and makes the change only after a mechanism is agreed or the project
  overrides BASE-SEC-024. An agent does not choose a mechanism itself, because that changes the
  API for its existing clients.

### Tests

- The sample project in `tests/fixtures/python-fastapi` requires an API key on every item
  endpoint (header `X-API-Key`, compared with the value of `PILOT_API_KEY`), so that agents can
  add endpoints to it under BASE-SEC-024 and BASE-SEC-103. This does not change the release and
  needs no version bump.

## 0.3.0

Every rule is replaced by rules converted from centralized-rules, and the rule IDs start again at
001. This would be a major release; while the version is 0.x it is the next minor, because the
project plan keeps 1.0.0 for the launch. Check every override in `.ai-guidelines/config.yml`
before you update.

### Changed

- All rules are replaced by rules converted from
  [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT,
  commit `e9890e5`): 1,122 rules in 6 base files, 9 language files (Python, TypeScript, Go, C#,
  Rust, Java, Bash, HTML, CSS) and 5 framework files (Django, FastAPI, React, Express, Spring
  Boot), with the upstream examples in `rules/reference/`. The level follows the upstream wording:
  a statement that says must, never, always, required, shall, do not or don't became a `must`
  rule (165 rules), every other statement a `should` rule (957). Statements that did not fit the
  size budget of a file were left out.
- Two decisions of the owner differ from upstream. BASE-FLOW-028 prescribes GitHub flow
  (a feature branch and a pull request; never push directly to `main`) instead of upstream's
  trunk-based default. BASE-SEC-024 and BASE-SEC-025 require basic authentication and
  authorization in every project, MVPs included, as upstream's maturity guide says; its security
  table makes them optional for MVPs.
- Rule IDs were numbered from 001 again. Every override in a project's `.ai-guidelines/config.yml`
  must be checked against the new rules: the same ID now names a different rule.
- No rule is locked any more, so a project can override every rule, including the rules on
  secrets.
- The always-loaded block in `AGENTS.md` quotes four new rules: run the tests before committing,
  make all tests pass before calling work done, never commit secrets, and never log secrets.
- Java is added to the languages. JavaScript, PHP and PowerShell are no longer planned; TypeScript
  no longer builds on JavaScript, and React and Express build on TypeScript.
- The licence of the converted material is recorded in `rules/NOTICE`, which the release and both
  installers now copy into `.ai-guidelines/rules/NOTICE`. The documentation site publishes it as
  a page that every rule page and the footer link to.
- The project overrides in `AGENTS.md` also take precedence over the rules quoted in its
  always-loaded block.
- The project plan marks Phase 3 as done. Codex loaded the right rule files from the router in
  `AGENTS.md` on the pilot project, as Claude Code did before, and followed a project override.

## 0.2.1

Each release is now tested with the documented install commands, and `install.sh` is faster,
most of all in Git Bash on Windows. The installers give the same result as before, and the rules
do not change.

### Added

- Workflow "Published release": runs the install commands from the documentation against a
  published release, with Bash on Linux, macOS (Bash 3.2) and Windows (Git Bash), and with
  PowerShell 7 and Windows PowerShell 5.1. The Release workflow runs it for every new release.

### Changed

- `install.sh` starts far fewer programs: it reads its tables and trims text with Bash itself,
  and computes the checksums for `lock.json` in one call. A first install of the sample project
  starts 37 programs instead of 118, and `apply` 7 instead of 91. That matters most in Git Bash
  on Windows, where starting a program is slow.
- The tests run in parallel (`pytest-xdist`, one worker for each CPU), and the tests that need an
  installed project copy the result of one install instead of running the installer again.
- The lint workflow runs on Windows for pull requests and when started by hand. A push to `main`
  runs it on Ubuntu only, and a change to the documentation alone does not run it at all.
  A newer commit on a pull request cancels the run of the older one.

### Fixed

- `install.sh` reported a checksum mismatch for an archive given as `--from` with a backslash in
  its path, such as `C:\Users\me\ai-guidelines.tar.gz` in Git Bash.

## 0.2.0

The guidelines can now be installed from PowerShell on Windows.

### Added

- PowerShell installer (`install.ps1`) for Windows PowerShell 5.1 and PowerShell 7. It takes the
  same options as `install.sh` and gives the same result, byte for byte. The test suite runs
  both installers and compares them, on Linux and on Windows.
- Both installers put `ai-guidelines.sh` and `ai-guidelines.ps1` into `.ai-guidelines/`, so
  every member of a team can run `apply`, in Bash or in PowerShell.
- `.ai-guidelines/.gitattributes` in a project: it stops Git from changing the line endings of
  the installed files, which would break their checksums and the Bash script on Windows.
- Linter check E006: a `detect` pattern must mean the same to the Bash and the PowerShell
  installer.

### Changed

- An `AGENTS.md` or `CLAUDE.md` with Windows line endings (CRLF) keeps them when the installer
  writes into it, and the router block is found again in such a file.
- A `config.yml` that an editor saved with a byte order mark is read.
- Every text file of this repository is checked out with LF line endings on every platform.

### Fixed

- Updating a project with its own `.ai-guidelines/ai-guidelines.sh` could run the end of the new
  script as part of the old one. The script is now replaced by renaming.
- `install.sh` in Git Bash on Windows can unpack an archive given as `C:/...`.

## 0.1.0

The first pilot release.

### Added

- Base rules for the core workflow and for security and operations.
- Python rules and FastAPI rules, with reference examples.
- Router: the always-loaded block that tells an agent which rule file to read for which work.
- Installer (`install.sh`): detects languages and frameworks, copies the matching rules into the
  project, writes the router into `AGENTS.md` and sets up Claude Code on request.
- Project overrides: waive or replace a rule in `.ai-guidelines/config.yml`. Overrides of locked
  rules are refused.
- Release build (`aig release`) and release workflow.
- Rule file format: frontmatter schema, rule IDs and the fixed sections of a language file.
- Rule style guide.
- Linter (`aig lint`) and coverage matrix (`aig coverage`).
- Lint workflow for pull requests and pushes to `main`.
- Locked rules: `(must, locked)` marks a rule that no project may override.
- Rule index (`aig index`): every rule with its level and lock, for the installer.
- Documentation site, built with Zensical and published on GitHub Pages, with a rule reference
  generated from `rules/`.
