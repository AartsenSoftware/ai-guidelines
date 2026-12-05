# Concepts

## Progressive disclosure

An agent that is given every rule up front follows them poorly. The guidelines are therefore
split into three tiers, and an agent loads a tier only when it needs it.

| Tier | Content | Loaded |
|---|---|---|
| 0 – Router | A short block in the project's `AGENTS.md`: the non-negotiable rules, the project's overrides, and a table of which file to read for which work | Always |
| 1 – Rules | The base, language and framework files | When the task, the file type or the framework matches |
| 2 – Reference | Examples and the reasoning behind a rule | Only when the agent needs them |

## Three dimensions

Rules are organised so that each one has exactly one home and common work is covered.

| Dimension | Scope | Example |
|---|---|---|
| Base | Any language, any framework | Never commit secrets |
| Language | One language | How to handle errors in Python |
| Framework | One framework | How to structure Django models |

To place a rule, ask in this order: is it true everywhere, true for one language, or true only
with one framework? It goes in the first file where the answer is yes. A rule is never repeated;
a more specific file refers to the general rule by its ID.

## Rule IDs

Every rule has a permanent ID.

| Form | Example | Where |
|---|---|---|
| `BASE-<category>-NNN` | `BASE-SEC-003` | A base file |
| `<language>-<section>-NNN` | `PY-ERR-001` | A language file |
| `<language>-<framework>-NNN` | `PY-DJANGO-002` | A framework file |

Use the ID when you cite a rule in a review or override it in a project. IDs are never renumbered
or reused. The one exception was made before 1.0, when all rules were replaced by rules converted
from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) and numbered from 001
again.

## How binding a rule is

| Rule | Deviate in a single change | Override for the whole project |
|---|---|---|
| `may`, `should` | Yes, with the reason stated in the change | Yes, with a recorded reason |
| `must` | No | Yes, with a recorded reason |
| `must`, locked | No | Never |

A **locked** rule is one that no project may switch off or replace. Security rules are the typical
candidates; no rule is locked at the moment. The [rules](rules/index.md) pages show which rules
are locked.

A project records its overrides in its own configuration, with the rule ID and the reason. The
installer refuses an override of a locked rule, and so does the update check.

## Versions

| Release | Meaning for a project |
|---|---|
| Major | You must update. After a grace period the check fails until you do. |
| Minor | New or changed content. The check warns that you are behind. |
| Patch | Same rules, better wording. The check warns that you are behind. |

The [changelog](changelog.md) lists what each release changed.
