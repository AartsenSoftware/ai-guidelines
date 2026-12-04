# AI Guidelines

One set of rules for coding agents, review agents and developers, written once and usable from
any popular coding agent.

Documentation: <https://aartsensoftware.github.io/ai-guidelines/>

> **Status: pre-release.** The rule format, linter and documentation site are in place. The rules
> themselves and the installer arrive with version 0.1.0. See the [project plan](docs/PLAN.md).

## How it works

**Agents load only what the task needs.**

| Tier | Content | Loaded |
|---|---|---|
| 0 – Router | A short block in `AGENTS.md` with the non-negotiable rules and a table of what to read when | Always |
| 1 – Rules | Base, language and framework files | When the task, file type or framework matches |
| 2 – Reference | Examples and rationale | Only when needed |

**Every rule lives in exactly one place.**

| Dimension | Scope | Example file |
|---|---|---|
| Base | Any language, any framework | `rules/base/security-operations.md` |
| Language | One language | `rules/languages/python.md` |
| Framework | One framework | `rules/frameworks/python/django.md` |

A language file adds only what is specific to that language and refers to base rules by ID. A
framework file does the same for its language.

**Rules are vendored into each project.** An installer copies a pinned release into the project,
so every agent and every contributor sees the same rules without network access. A `check` command
reports whether the project is up to date.

## Repository layout

| Path | Content |
|---|---|
| `rules/` | The rules: `base/`, `languages/`, `frameworks/`, `reference/` |
| `schema/` | JSON Schema for rule file frontmatter |
| `tools/` | Linter, rule index and site generator (Python) |
| `docs/` | Pages of the documentation site, including the [project plan](docs/PLAN.md) and the [rule style guide](docs/rule-style-guide.md) |
| `zensical.toml` | Configuration of the documentation site |

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [rule style guide](docs/rule-style-guide.md).
Report security problems as described in [SECURITY.md](SECURITY.md).

## Licence

- Scripts and tooling: [MIT](LICENSE).
- Rule text under `rules/`: [Creative Commons Attribution 4.0](rules/LICENSE).
