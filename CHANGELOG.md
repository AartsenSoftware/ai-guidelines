# Changelog

Version numbers follow the scheme in the [project plan](docs/PLAN.md): a major release means
every project must update, a minor release adds or changes content that can wait, and a patch
release only changes wording. While the version is 0.x, nothing is enforced.

## Unreleased

### Added

- Rule file format: frontmatter schema, rule IDs and the fixed sections of a language file.
- Rule style guide.
- Linter (`aig lint`) and coverage matrix (`aig coverage`).
- Lint workflow for pull requests and pushes to `main`.
- Locked rules: `(must, locked)` marks a rule that no project may override.
- Rule index (`aig index`): every rule with its level and lock, for the installer.
- Documentation site, built with Zensical and published on GitHub Pages, with a rule reference
  generated from `rules/`.
