# Rule style guide

How to write a rule and where to put it. The linter (`aig lint`) enforces the mechanical parts;
the rest is for authors and reviewers.

## 1. Where a rule belongs

Ask these questions in order and stop at the first "yes".

1. Is it true in every language and framework? → a **base** file.
2. Is it true for one language, whatever the framework? → that **language** file.
3. Is it true only with one framework? → that **framework** file.

A rule that seems to belong in two files belongs one level up. Never restate a rule: refer to it by
ID (`this applies BASE-SEC-002`).

## 2. Files under `rules/`

| Path | Tier | Content |
|---|---|---|
| `router.md` | 0 | Template for the always-loaded block in `AGENTS.md` |
| `base/*.md` | 1 | Universal rules, one file per category |
| `languages/*.md` | 1 | Rules for one language |
| `frameworks/<language>/*.md` | 1 | Rules for one framework |
| `reference/**/*.md` | 2 | Examples and rationale, loaded on demand |

The folder is a convention. What a file *is* comes from its frontmatter.

The router template is ordinary Markdown with four kinds of placeholder:

| Placeholder | Filled with | When |
|---|---|---|
| `{{version}}` | The version of the release | Release build |
| `{{BASE-SEC-001}}` (any rule ID) | The ID and text of that rule, so the router quotes a rule instead of repeating it | Release build |
| `{{routes}}` | One table row per rule file the project uses | Installation |
| `{{overrides}}` | The overrides of the project | Installation |

`{{routes}}` and `{{overrides}}` each appear exactly once, alone on a line.

## 3. Frontmatter

Every tier 1 file starts with a YAML block that follows
[`schema/rule.schema.json`](../schema/rule.schema.json).

| Field | Base | Language | Framework | Meaning |
|---|---|---|---|---|
| `id` | required | required | required | Prefix of every rule ID in the file |
| `dimension` | required | required | required | `base`, `language` or `framework` |
| `title` | required | required | required | Must equal the `# ` heading |
| `load-when` | required | – | – | The kind of task that makes an agent load the file |
| `globs` | – | required | required | Touching a matching file makes an agent load the file |
| `detect` | – | optional | required | How the installer decides a project uses it |
| `extends` | – | optional | required | Language files this file builds on |
| `no-additions` | – | optional | – | Sections for which the language adds nothing |

`–` means the field is not allowed. Every file builds on base implicitly, so base is never listed
in `extends`.

```yaml
---
id: BASE-SEC
dimension: base
title: Security and operations
load-when: Handling secrets, credentials, user input or deployment configuration
---
```

```yaml
---
id: TS
dimension: language
title: TypeScript
globs: ["**/*.ts", "**/*.tsx"]
detect:
  files: ["tsconfig.json"]
no-additions: [PERF]
---
```

```yaml
---
id: TS-REACT
dimension: framework
title: React
extends: [TS]
globs: ["**/*.jsx", "**/*.tsx"]
detect:
  contains:
    - file: package.json
      pattern: '"react"'
---
```

`detect` matches when any `files` pattern matches an existing file, or when any `contains` entry
finds its regular expression in the named file. A language without `detect` is detected through
its `globs`.

| Pattern | Matches |
|---|---|
| `pyproject.toml`, `requirements*.txt` (no slash) | A file with that name in any folder |
| `**/*.py` | The same: a file with that name in any folder |
| `src/app/settings.py` (with a slash) | That path from the root of the project |

The installer skips `.git`, dependency folders such as `node_modules` and `.venv`, and build
output. A `contains` pattern is an extended regular expression, matched line by line without
regard to case. It has to mean the same to `grep -E` in the Bash installer and to .NET in the
PowerShell installer, so keep to plain text, `.`, `[a-z]`, `*`, `+`, `?`, `|`, `(...)`, `^` and
`$`. The linter refuses POSIX classes such as `[[:space:]]`, letter escapes such as `\d`, groups
that start with `(?` and a quantifier that follows another one (E006).

## 4. IDs

### 4.1 File IDs

| Base file | ID |
|---|---|
| `core-workflow.md` | `BASE-FLOW` |
| `testing-quality.md` | `BASE-TEST` |
| `architecture-design.md` | `BASE-ARCH` |
| `security-operations.md` | `BASE-SEC` |
| `ai-development.md` | `BASE-AI` |
| `advanced-practices.md` | `BASE-ADV` |

| Language | ID | Language | ID |
|---|---|---|---|
| Python | `PY` | PHP | `PHP` |
| TypeScript | `TS` | HTML | `HTML` |
| C# | `CS` | CSS | `CSS` |
| Rust | `RS` | | |

Removed files keep their IDs out of use: `GO` (Go), `JAVA` (Java), `SH` (Bash), `JAVA-SPRING`
(Spring Boot) and `TS-EXPRESS` (Express). Their rule IDs, such as `GO-TOOL-001`, are never reused.

A framework ID is `<LANG>-<NAME>`, for example `PY-DJANGO`. `<LANG>` must appear in `extends`, and
`<NAME>` cannot be a section code from section 5.

### 4.2 Rule IDs

| Dimension | Form | Example |
|---|---|---|
| Base | `<file id>-NNN` | `BASE-SEC-003` |
| Language | `<file id>-<section code>-NNN` | `PY-ERR-001` |
| Framework | `<file id>-NNN` | `PY-DJANGO-002` |

- `NNN` is three digits.
- An ID is permanent. Never renumber a rule and never reuse the number of a removed rule; projects
  and review agents refer to rules by ID.
- New rules take the next free number in their file or section.

## 5. Sections of a language file

A language file uses these `## ` headings, in this order, and no others.

| Code | Heading | Covers |
|---|---|---|
| `TOOL` | Tooling and formatting | Formatter, linter, compiler and interpreter settings |
| `NAME` | Naming | Identifiers, files, modules |
| `STRUCT` | Structure and idioms | Module layout, language constructs to prefer or avoid |
| `TYPE` | Types | Type annotations, type-system use, data modelling |
| `ERR` | Error handling | Exceptions, error values, failure paths |
| `TEST` | Testing | Test framework conventions specific to the language |
| `DEP` | Dependencies | Package manager, lockfiles, imports |
| `DOC` | Documentation | Doc comments and their format |
| `SEC` | Security | Language-specific pitfalls |
| `PERF` | Performance | Language-specific costs and remedies |
| `CONC` | Concurrency | Threads, async, parallelism |

Each section is either written out with at least one rule, or listed in `no-additions`. Listing it
records that someone considered the section and found nothing to add; it also keeps the file short.
A section that is neither written nor listed is a gap, and the linter rejects it.

Base and framework files choose their own `## ` headings.

## 6. Writing a rule

A rule is one list item:

```markdown
- **TS-ERR-001** (must): Reject promises with `Error` objects, never with strings or plain objects.
```

A rule may continue on following lines indented by two spaces. Tier 1 files contain no other list
items.

A rule that no project may override is marked as locked:

```markdown
- **BASE-SEC-001** (must, locked): Keep secrets out of source control.
```

### 6.1 Levels

| Level | Meaning | Deviate in a single change | Override for the whole project |
|---|---|---|---|
| `may` | Permitted. Use it to settle a recurring question. | Yes | Yes, with a recorded reason |
| `should` | Expected. | Yes, with the reason stated in the change | Yes, with a recorded reason |
| `must` | Required. | No | Yes, with a recorded reason |
| `must, locked` | Required everywhere. | No | Never |

Lock a rule when a project deviating from it would put others at risk: security rules are the
typical case. Only `must` rules can be locked. Lock sparingly; every locked rule is one that no
project can adapt, whatever its situation.

### 6.2 Wording

- **One requirement per rule.** If it needs "and", it is probably two rules.
- **Imperative.** Start with the verb: "Validate", "Use", "Never log".
- **Checkable.** A reviewer must be able to say whether a change follows it. "Write clean code" is
  not a rule.
- **Say what to do.** When forbidding something, name the alternative.
- **No rationale or examples.** They go in `rules/reference/`, linked from the rule.
- **Code in backticks.** Identifiers, commands, file names.
- **At most 400 characters.**

| Instead of | Write |
|---|---|
| Error handling is important and should be done properly. | Catch the most specific exception type that the handler can deal with. |
| Don't use `any`. | Use `unknown` instead of `any` for values whose type is not known. |
| Use type hints, run the formatter and keep functions short. | Three rules, one per requirement. |

## 7. Precedence

- A framework rule overrides a language rule, which overrides a base rule, when both are `should`
  or `may`.
- A `must` rule cannot be contradicted by a more specific file.
- A project that cannot follow a rule records an override with the rule ID and the reason in its
  `.ai-guidelines/config.yml`. It can waive the rule or replace it with its own text. Overrides of
  locked rules are refused.

## 8. Size budgets

| File | Budget |
|---|---|
| Router | 50 lines |
| Tier 1 file | 150 lines after the frontmatter |
| One rule | 400 characters |
| Reference file | None |

A file that outgrows its budget has rules that belong elsewhere, or detail that belongs in a
reference file.

## 9. Reference files

Reference files are plain Markdown without frontmatter. Use one heading per rule, named after the
rule ID, so a rule can link to its anchor:

```markdown
## TS-SEC-001

Why the rule exists, with a good and a bad example.
```

## 10. Changing rules

| Change | Version bump |
|---|---|
| A `must` rule added or tightened; a rule newly locked; a harmful rule removed | Major |
| A `should` or `may` rule added or changed; a rule unlocked; a new language or framework file | Minor |
| Wording, typos, examples | Patch |

Describe every change under "Unreleased" in [`CHANGELOG.md`](../CHANGELOG.md) and name the bump it
needs.

## 11. The linter

```sh
python -m pip install -e "tools[dev]"   # once, inside a virtual environment
aig lint                                # check every file under rules/
aig coverage                            # print the coverage matrix
aig index                               # print every rule with its level and lock as JSON
aig release                             # build the release payload in dist/release
```

| Code | Problem |
|---|---|
| E001 | File is not UTF-8, or the frontmatter is missing or unreadable |
| E002 | Frontmatter does not follow the schema |
| E003 | File ID used twice, or a framework ID that ends in a section code |
| E004 | `extends` names a missing file, forms a circle, or does not match the framework ID |
| E005 | The `# ` heading is missing, repeated, or differs from `title` |
| E006 | A `detect` pattern uses syntax that the Bash and the PowerShell installer read differently |
| E010 | A list item is not a rule in the standard form |
| E011 | Rule ID does not match its file or section |
| E012 | Rule ID used twice |
| E013 | Level is not `must`, `should` or `may` |
| E014 | A rule is locked but is not a `must` rule |
| E020 | Section problem: unknown, repeated, out of order, empty, missing, or both written and listed |
| E021 | Rule above the first `## ` heading |
| E022 | File contains no rules |
| E023 | Router template uses an unknown placeholder, or `{{routes}}` or `{{overrides}}` is missing, repeated or not alone on its line |
| E030 | File over its size budget |
| E031 | Rule over 400 characters |
| E040 | A rule ID is mentioned that does not exist |
| E041 | A relative link points at a missing file or outside the repository |
| E050 | Invisible, control or non-standard space character |
| E060 | Two rules say nearly the same thing |
| E070 | Text that makes an agent fetch from the network, read credentials or set other rules aside |

E050 exists because these files are instructions for agents: a character a reviewer cannot see
could carry an instruction the reviewer never approved. E040 ignores text in backticks and code
blocks, so write identifiers such as `AES-GCM-256` in backticks.

E070 exists for the same reason. It searches every line, code included, for URLs, download
commands such as `curl`, output piped into a shell, reads of credential files, stores or secret
variables, and phrases such as "ignore the other rules" or "takes precedence over". URLs on the
reserved example domains, such as `api.example.com`, are allowed. A line that must say such a thing, such as a quoted prompt in a reference file that tells
a model to refuse, goes into `tools/lint-exceptions.toml` with a reason, exactly as it stands. A
change to the line, or an entry that matches no line, is reported again.

## 12. The documentation site

The site is built from this folder, a few files from the repository root, and a rule reference
generated from `rules/`. Relative links between files work both on GitHub and on the site.

```sh
python -m pip install -e "tools[docs]"   # once
aig site                                 # assemble the sources in build/docs
zensical build --clean --strict          # build into build/site; fails on a broken link
zensical serve                           # preview on http://localhost:8000
```

Run `aig site` again after changing a page or a rule; the preview picks up the result.
