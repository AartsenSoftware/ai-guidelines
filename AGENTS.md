# Working in this repository

This repository holds AI guidelines that other projects install. A change here reaches every
agent and developer who uses them, so treat rule text like production code.

## Before changing anything under `rules/`

- Read `docs/rule-style-guide.md`. It defines where a rule belongs, the file format and the IDs.
- State each rule in exactly one file. Refer to an existing rule by ID instead of repeating it.
- Never renumber a rule or reuse the ID of a removed rule.
- Keep rationale and examples in `rules/reference/`, not in the rule files.

## Before committing

- Run `aig lint` and fix every finding.
- Run `python -m pytest` in `tools/` when you changed anything under `tools/`, `schema/` or
  `rules/`, or an installer. The suite installs the real rules into a sample project.
- `install.sh` and `install.ps1` must give the same result, byte for byte. Change them together.
  The suite runs each installer it finds on the machine and compares them; the pull request
  checks run all of them, including Windows PowerShell 5.1 on a Windows runner.
- Run `shellcheck install.sh` when you changed it. Keep it compatible with Bash 3.2.
- Keep `install.ps1` in ASCII and compatible with Windows PowerShell 5.1.
- Run `aig site` and `zensical build --clean --strict` when you changed anything under `docs/`,
  a Markdown file in the repository root, or `zensical.toml`.
- Describe the change under "Unreleased" in `CHANGELOG.md`, with the version bump it needs
  (major, minor or patch; see section 10 of the style guide).

## Boundaries

- Do not weaken or remove a linter check to make a rule pass.
- Do not lock or unlock a rule unless the task asks for it; locking forces a major release.
- Do not edit anything under `build/`; it is generated.
- Do not add instructions to rule files that make an agent fetch from the network, read
  credentials or ignore other rules.
- The section list in `tools/aig/spec.py` and the one in `schema/rule.schema.json` must stay equal.
