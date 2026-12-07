# Customise

A project can adapt the guidelines in `.ai-guidelines/config.yml`. After every edit, run
`bash .ai-guidelines/ai-guidelines.sh apply`, or `.ai-guidelines\ai-guidelines.ps1 apply` in
PowerShell.

## The configuration file

```yaml
languages: [PY]
frameworks: [PY-FASTAPI]
agents: [claude]

overrides:
  - rule: PY-TOOL-001
    action: replace
    with: Lint and format the code with the tools that the Makefile runs.
    reason: The build of this project defines its tooling.
  - rule: PY-FASTAPI-001
    action: waive
    reason: Generated code that is documented at its source.
```

| Setting | Meaning |
|---|---|
| `languages` | IDs of the language rule files to use, such as `PY` |
| `frameworks` | IDs of the framework rule files to use, such as `PY-FASTAPI`. A framework brings its language along. |
| `agents` | Agents that need more than `AGENTS.md`. Supported: `claude` |
| `overrides` | Rules this project waives or replaces |

The base rules are always installed. The IDs are listed on the [rules](rules/index.md) pages.

The installer reads a simple subset of YAML: write every value on one line, lists in square
brackets, and comments on lines of their own.

## Overrides

An override changes one rule for the whole project.

| Field | Required | Meaning |
|---|---|---|
| `rule` | Yes | The ID of the rule |
| `action` | Yes | `waive` switches the rule off; `replace` substitutes your own text |
| `with` | For `replace` | The text that replaces the rule |
| `reason` | Yes | Why the project deviates |

The override is written into the router in `AGENTS.md`, so every agent sees it on every task. The
rule files themselves are not changed.

## What can be overridden

| Rule | Override |
|---|---|
| `may`, `should` | Yes, with a reason |
| `must` | Yes, with a reason |
| `must`, locked | Never |

A rule is locked when a project deviating from it would put others at risk; rules on secrets are
the typical candidates. No rule is locked at the moment. The [rules](rules/index.md) pages show
which rules are locked.

## What is refused

`apply` and the installer check the configuration before they change anything. They stop, and
leave every file as it was, when an override:

- names a locked rule;
- names a rule that does not exist in the installed version;
- gives no reason;
- has an action other than `waive` or `replace`;
- uses `replace` without `with`, or `waive` with `with`;
- names a rule that another override already covers.

All problems are listed in one run, with the line number in `config.yml`. The
[`check` command](keep-up-to-date.md#check-the-installation) refuses the same overrides, with exit
code 2, so a pull request that adds one fails when the project runs `check` in its [CI](ci.md).

## Reviewing overrides

Overrides live in a file in the repository, so they appear in pull requests like any other
change. To require specific reviewers, add `.ai-guidelines/config.yml` to the project's
`CODEOWNERS` file.
