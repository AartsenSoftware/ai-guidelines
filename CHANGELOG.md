# Changelog

Version numbers follow the scheme in the [project plan](docs/PLAN.md): a major release means
every project must update, a minor release adds or changes content that can wait, and a patch
release only changes wording. While the version is 0.x, nothing is enforced.

## Unreleased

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
