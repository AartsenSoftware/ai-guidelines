# Changelog

Version numbers follow the scheme in the [project plan](docs/PLAN.md): a major release means
every project must update, a minor release adds or changes content that can wait, and a patch
release only changes wording. While the version is 0.x, nothing is enforced.

## Unreleased

Needs a patch release. Only the documentation changes.

### Changed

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
