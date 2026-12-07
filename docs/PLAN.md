# AI Guidelines – project plan

Status: **approved on 2026-12-04**, and amended the same day with the documentation site,
project overrides and locked rules.

This repository is the single source of AI guidelines for the organisation. Coding agents, review
agents, developers and external collaborators all work from the same rules. The repository is
public.

## 1. Goals

- One source of rules that works with every popular coding agent.
- Agents load only the rules that matter for the task at hand (progressive disclosure).
- No rule is stated twice, and no common scenario is left uncovered (MECE).
- Any project can install the rules with one command and can tell whether it is up to date.
- A project can adapt rules that do not fit it, except the rules marked as locked.
- People can read and understand the guidelines on a documentation site, without an agent.
- Nothing on the consumer side depends on GitHub, so contributors on other git hosts can use it.

## 2. Design

### 2.1 Progressive disclosure

| Tier | Content | Loaded | Budget |
|---|---|---|---|
| 0 – Router | A managed block in `AGENTS.md`: the non-negotiable rules, the installed version, the project's overrides, and a routing table ("before editing `*.py`, read …") | Always | ~50 lines |
| 1 – Rules | Base category files, language files, framework files | When the task type, file type or framework matches | ~150 lines per file |
| 2 – Reference | Examples, rationale and deep dives, linked from individual rules | Only when the agent needs them | No limit |

Base rules always apply but are not always loaded. The router carries a short distillation of the
base `must` rules; the six base files load by task type (for example `testing-quality.md` when
tests are written or changed).

### 2.2 MECE

**Dimensions**

| Dimension | Scope | Loaded when |
|---|---|---|
| 1 – Base | Language-, framework- and cloud-agnostic | Task type matches |
| 2 – Language | One language | The language is detected or a matching file is touched |
| 3 – Framework | One framework, building on its language | The framework is detected |

Escalation path: base → language → framework. A framework file extends its language file, so
shared rules live only in the language file.

**Mechanics**

- **Rule IDs.** Every rule has a stable ID: `BASE-SEC-003`, `PY-ERR-001`, `PY-DJANGO-002`. Review
  agents cite them; projects override them by ID.
- **Fixed sections.** Every language file uses the same eleven sections: tooling and formatting,
  naming, structure and idioms, types, error handling, testing, dependencies, documentation,
  security, performance, concurrency. A section holds only what is specific to that language and
  refers to the base rule it specialises. A section with nothing to add is not written out; it is
  listed in the file's `no-additions` field, which records that it was considered and keeps the
  file short.
- **Keywords.** Rules use RFC 2119 keywords (`must`, `should`, `may`). A `must` rule can also be
  marked `locked`; see 2.3.
- **Precedence inside this repository.** Framework overrides language overrides base for `should`
  and `may` rules. A `must` rule cannot be contradicted by a more specific file.
- **Frontmatter.** Each rule file declares its metadata, so the dimension never depends on the
  folder a file sits in:

  ```yaml
  ---
  id: PY
  dimension: language
  title: Python
  globs: ["**/*.py"]
  detect:
    files: ["pyproject.toml", "requirements*.txt", "setup.py"]
  no-additions: [CONC]
  ---
  ```

  The full format is in [`rule-style-guide.md`](rule-style-guide.md).

- **CI checks.** Schema validation, unique IDs, valid `extends` references, near-duplicate
  detection across files, size budgets, link checks, a scan for invisible characters, and a
  generated coverage matrix (section × language) that shows gaps.

### 2.3 How binding a rule is

| Rule | Deviate in a single change | Override for the whole project |
|---|---|---|
| `may`, `should` | Yes, with the reason stated in the change | Yes, with a recorded reason |
| `must` | No | Yes, with a recorded reason |
| `must`, locked | No | Never |

- **Locked rules.** A rule is locked in its own line: `- **BASE-SEC-001** (must, locked): …`. Only
  `must` rules can be locked. Maintainers decide per rule; security rules and the rules distilled
  into the router are the expected candidates. No rule is locked at the moment.
- **Changing the lock.** Locking an existing rule tightens it, so it needs a major release.
  Unlocking a rule is a minor release.
- **Overrides** are described in 4.3.

## 3. Folder layout

### 3.1 This repository

```
ai-guidelines/
├── README.md  LICENSE  CONTRIBUTING.md  SECURITY.md
├── VERSION  CHANGELOG.md  releases.json
├── AGENTS.md                    # this repository follows its own rules
├── zensical.toml                # documentation site configuration
├── rules/
│   ├── router.md                # tier 0 template
│   ├── base/
│   │   ├── core-workflow.md
│   │   ├── testing-quality.md
│   │   ├── architecture-design.md
│   │   ├── security-operations.md
│   │   ├── ai-development.md
│   │   └── advanced-practices.md
│   ├── languages/
│   │   ├── python.md  typescript.md  go.md  csharp.md  rust.md
│   │   └── java.md  bash.md  html.md  css.md
│   ├── frameworks/
│   │   └── python/  typescript/  java/
│   └── reference/               # tier 2, mirrors the structure above
├── schema/                     # rule.schema.json, releases.schema.json
├── adapters/                    # templates per agent format
├── tools/                       # Python: linter, generators, coverage matrix
├── install.sh  install.ps1
├── tests/                       # fixture projects per language
├── docs/                        # sources of the documentation site, including this plan
└── .github/                     # workflows (lint, site, release, reusable check and update), CODEOWNERS, Dependabot
```

### 3.2 A project after installation

```
project/
├── AGENTS.md                    # managed block (router) + the project's own content
├── CLAUDE.md                    # imports AGENTS.md, only if Claude Code is selected
├── .ai-guidelines/
│   ├── config.yml               # languages, frameworks, agents, overrides
│   ├── lock.json                # version, commit SHA, file hashes
│   ├── ai-guidelines.sh / .ps1  # apply, check and update commands
│   ├── .gitattributes           # keeps line endings, and so the file hashes, the same everywhere
│   ├── release/                 # version and lookup tables the commands need
│   └── rules/                   # vendored copy of the selected rules
└── .cursor/rules/, .github/instructions/   # native adapters, parked (section 10)
```

The managed block sits between markers, so an update never touches the project's own
instructions. Generated files carry a "do not edit" header and are hash-checked.

### 3.3 Framework starter set

The starter set is five frameworks:

| Language | Frameworks |
|---|---|
| Python | Django, FastAPI |
| TypeScript | React, Express |
| Java | Spring Boot |

A framework is added when a project needs it, from rules a human has written.

## 4. Distribution

- **Build at release time.** CI in this repository generates every agent format and publishes a
  release archive with a checksum.
- **Thin installer.** `install.sh` and `install.ps1` have no runtime dependency. They download a
  pinned release, verify the checksum, detect languages and frameworks, copy the selected rules,
  write the managed block and write `lock.json`.
- **Detection.** The installer proposes languages and frameworks from project files
  (`pyproject.toml`, `package.json` dependencies, `go.mod`, `*.csproj`, `Cargo.toml`,
  `composer.json`, …) and records the choice in `config.yml`. Only those rules are vendored.
  `check` warns when a language appears that has no rules installed.
- **Commands.** `install`, `update` and `check`. `update` always downloads the installer of the
  release it is moving to, so an old installation can jump any distance.

### 4.1 Agents

| Agent | Entry point | Scoped loading |
|---|---|---|
| Everything that reads `AGENTS.md` (Codex, Cursor, Copilot, Gemini CLI, Windsurf, Zed, …) | `AGENTS.md` | Via the router table |
| Claude Code | `CLAUDE.md` with the import line `@AGENTS.md` | Via the router table; no native rules (see below) |
| Cursor (parked) | `.cursor/rules/*.mdc` | `globs` for language and framework files; `description` (the load-when) for base files |
| GitHub Copilot (parked) | `.github/instructions/*.instructions.md` | `applyTo` for language and framework files; base files through the router where Copilot reads `AGENTS.md` |

The native adapters for Cursor and GitHub Copilot are parked (section 10): the organisation does
not use these tools yet, so their adapters cannot be load-tested. Until an adapter is built, both
tools read the rules through `AGENTS.md` where they support it. Each format is verified against current vendor
documentation before its adapter is built. Checked in December 2026:

- Claude Code reads only `paths` from a rule in `.claude/rules/` and loads the rule when Claude
  reads or edits a matching file with its own tools, or prints a single matching file in the
  shell; a rule without `paths` loads at every start. It does not follow an `@` import inside a
  rule.
- Cursor ignores a plain `.md` file in `.cursor/rules/`; a rule with only a `description` is
  loaded when the agent decides it applies.
- Copilot reads `AGENTS.md` in the cloud agent, code review, the CLI and VS Code, but not in the
  chat of Visual Studio, JetBrains or Xcode.

**Claude Code gets no native rules.** Copies of the language and framework files in
`.claude/rules/` with `paths` were built and load-tested on the pilot project, and dropped. Claude
read the files the router names before it changed anything, with or without the copies. The
copies arrived only after Claude had started editing the application code, by which time it had
already read the same rules, or not at all when Claude edited files through a script, and on a README-only task they loaded although they
were not needed. When the Cursor and Copilot adapters are built, their load tests check for the
same double loading.

### 4.2 Projects outside GitHub

- The scripts need only a shell and HTTPS access to this public repository.
- The `check` command is vendored into the project, so it is always available.
- An optional pre-push hook runs `check` for contributors who have no CI integration.
- `check` is a plain script with exit codes, so any CI system can call it. The documentation site
  gives an example for GitLab CI, Azure Pipelines and Jenkins.
- For work that reaches the organisation's GitHub repositories through a mirror, the check
  workflow runs on `push` as well as on pull requests. On a mirrored push it reports afterwards;
  it cannot block the push.

### 4.3 Project overrides

A project records its overrides in `.ai-guidelines/config.yml`:

```yaml
overrides:
  - rule: PY-TOOL-002
    action: replace
    with: Use a line length of 120 characters.
    reason: The existing code base is formatted at 120.
  - rule: JS-DOC-001
    action: waive
    reason: Generated client code; it is documented at its source.
```

- **Two actions.** `waive` switches a rule off for the project. `replace` substitutes the
  project's own text; the rule keeps its ID.
- **A reason is required.** It tells reviewers and later maintainers why the project deviates.
- **Vendored rule files stay untouched.** The installer writes the active overrides into the
  router block instead, one line each, so every agent sees them on every task.
- **Locked rules are refused.** Each release ships an index of all rules with their level and
  lock. The installer and `check` use it to reject an override that names a locked rule, names a
  rule that does not exist, or gives no reason.
- **Overrides are reviewed like code.** They live in a file in the project, so they appear in pull
  requests. A project can require specific reviewers for that file through CODEOWNERS.
- **Overrides are visible centrally.** The adoption overview lists them per project, which shows
  maintainers the rules that are overridden often and may need to change.

## 5. Versioning and update checks

### 5.1 Version numbers

Semantic version numbers, where the major number means "mandatory".

| Bump | Meaning | Example |
|---|---|---|
| Major | Every project must update | A new or tightened `must` rule; a rule newly locked; a harmful rule removed; a fix to `check` itself |
| Minor | New or changed content that can wait | A new framework file; new `should` rules; a new language; a rule unlocked; a non-urgent restructuring |
| Patch | Same rules, better wording | A rule rephrased; a typo fixed; a clearer example |

Release rhythm: mandatory changes are collected into a scheduled major release (for example once
a quarter). A mandatory change that cannot wait gets its own major release. Minor and patch
releases ship when ready.

### 5.2 The `check` command

`releases.json` is published at a fixed public URL. It lists the latest version and, for each
major release, its date, grace period and reason. The list is kept by hand in the repository root
and published as an asset of each release, with a plain-text copy `releases.tsv` that the
installers read without a JSON parser; the latest release's copy is at
`https://github.com/AartsenSoftware/ai-guidelines/releases/latest/download/releases.json`.

| Situation | Result | Exit code |
|---|---|---|
| On the latest version | Pass | 0 |
| Behind on minor or patch | Warning, with the age of the installed rules | 0 |
| Behind on major, inside the grace period | Warning, with the date enforcement starts | 0 |
| Behind on major, grace period over | Error, with the reason and the update command | 1 |
| Vendored rule files edited locally | Error | 2 |
| An override of a locked rule, of a rule that does not exist, or without a reason | Error | 2 |
| Public repository unreachable | Warning ("could not check") | 0 |

- **Grace period.** 7 days by default, set per major release, 0 for urgent releases.
- **Pilot versions.** While the project is on 0.x, `check` only warns about versions. Enforcement
  starts at 1.0.0. Invalid overrides are an error from the first release.

### 5.3 Automation on GitHub

A reusable workflow runs `check` on pull requests and pushes. A weekly job opens an update pull
request that includes the changelog excerpt.

## 6. Documentation site

A site for people: what the guidelines are, how to adopt them and how to change them.

- **Tooling.** [Zensical](https://zensical.org/), the successor to Material for MkDocs by the
  same team, published on GitHub Pages. It is still a 0.x release, so the version is pinned. The
  pages are plain Markdown, which keeps a move to MkDocs with the Read the Docs theme cheap if
  Zensical ever stops fitting.
- **Sources.** `aig site` assembles the pages under `docs/`, a few files from the repository root
  and the generated rule reference into `build/docs`; Zensical builds the site from there.
- **Rule reference is generated.** The pages that list the rules are produced from `rules/` during
  the build, so the site cannot drift from what agents load. Each rule shows its ID, level, lock
  and a link to its reference material.
- **Build check.** Every pull request builds the site in strict mode, so a broken link or missing
  page fails the check.
- **Deployment.** Every push to `main` deploys the site to
  <https://aartsensoftware.github.io/ai-guidelines/>.
- **One version.** The site describes the latest release.

| Section | Content |
|---|---|
| Home | What this is and who it is for |
| Concepts | Progressive disclosure, the three dimensions, rule IDs, levels and locked rules |
| Get started | Install into a project, the files it writes, agents, changing the configuration |
| Keep up to date | Versions, `check`, `update`, the pre-push hook |
| CI | The reusable workflows on GitHub, the weekly update pull request, other CI systems |
| Customise | Overrides: what can be overridden, how, and what is refused |
| Rules | Browsable reference of every rule, generated from `rules/` |
| Contribute | Rule style guide, proposing a change, versions and the changelog |
| Project | This plan, the changelog, security reporting |

## 7. Phases

| Phase | Deliverables | Done when | Status |
|---|---|---|---|
| 0 – Decisions | The decisions section of this plan | The plan is approved | Done |
| 1 – Foundation | Repository skeleton, frontmatter schema, rule ID scheme, section taxonomy, rule style guide, linter, lint workflow | The linter rejects a deliberately broken sample rule in CI | Done |
| 2 – Locked rules and documentation site | `locked` marker in the rule format, linter and style guide; rule index generator; site skeleton with the Home, Concepts, Contribute and Project sections; generated rule reference; site build check and deployment | The linter rejects a locked `should` rule, and the site builds in strict mode in CI | Done |
| 3 – Vertical slice | Router, two base files, one language, one framework, `AGENTS.md` adapter, installer MVP that applies overrides | One pilot project is installed, two agents demonstrably load the right files, an override appears in the router, and an override of a locked rule is refused | Done |
| 4 – Content | Remaining base files, all languages, the framework starter set, tier 2 reference material | The coverage matrix has no unexplained gaps and the duplicate check is clean | In progress: the maintainers write every rule from scratch for Aartsen. Until a file is written, it holds one placeholder rule: follow the project's existing conventions for its subject |
| 5 – Agent adapters | The `CLAUDE.md` import of `AGENTS.md` for Claude Code | The adapter passes a load test on a fixture project | Done. In the control run of its load test, with the `CLAUDE.md` import and no native rules, Claude read the Python and FastAPI rules before editing; native rules for it failed their test and were dropped (section 4.1). The adapters for Cursor and GitHub Copilot are parked (section 10): the organisation does not use these tools yet, so their adapters cannot be load-tested |
| 6 – Versioning | `releases.json`, release workflow, `check` and `update`, override validation in `check`, grace period, reusable workflow, weekly update pull request, pre-push hook | A pilot project moves through warn → grace → error → update | Done: `releases.json` is kept in the repository and published with each release; both installers have `check`, which also validates the overrides and enforces the grace period, `update`, and `hook`, which writes the pre-push hook; the reusable workflows `check.yml` and `update.yml` run them on GitHub, the latter on the project's schedule, opening an update pull request when the update changes files. The Keep up to date and CI pages describe them. A pilot project on GitHub went through warning, grace period, error and update with test releases, and a rule file edited by hand was restored by the update pull request |
| 7 – Hardening | Load tests per agent, supply-chain controls, review of the repository for internal information | See the security section; no open findings | Done: the load tests for Codex and Claude Code; `aig load-test` gives both agents six tasks in the sample project and checks which rule files they read before their first edit (see CONTRIBUTING.md). The load tests for Cursor and GitHub Copilot come with their adapters, which are parked (section 10). The supply-chain controls of section 8 are built into the workflows and the repository settings; the ruleset that protects `main` is configured and takes effect when the maintainers enable it. The review for internal information, in December 2026, found no secrets, credentials, internal hostnames or private network addresses in the files, apart from test data and a documentation example address. Every commit carries the Git identity of the maintainer who made it |
| 8 – Launch | Release 1.0.0, review-agent checklist generated from the rules, rollout in waves | All target projects are on 1.x | |
| 9 – Operation | Change proposal process, CODEOWNERS per dimension, deprecation policy, adoption overview including overrides per project | Ongoing | |

From Phase 3 on, a phase is done only when its pages on the documentation site are written: Get
started and Customise in Phase 3, the update and CI pages in Phase 6.

## 8. Security

The rule files become instructions for every agent in the organisation, which makes this
repository a prompt-injection target.

- Protected main branch: changes only through a pull request that a code owner other than its
  author approves after its last push, with the lint and site checks passing; no force pushes
  and no deletion.
  `.github/CODEOWNERS` names the maintainers; owners per dimension follow in Phase 9.
- Release tags (`v*`) can be created only by administrators and cannot be moved or deleted.
  The maintainers publish only through the Release workflow, which attests its assets: anyone can
  check with `gh attestation verify` that the workflow built them from the commit of the release
  tag (SECURITY.md). Releases are immutable. This provenance of the
  assets takes the place of signed tags, which would authenticate the tag itself but need a
  signing key to keep. The installer verifies the checksum of the release archive.
- Consumers pin a version and a commit SHA in `lock.json`.
- CI scans rule files for hidden Unicode (E050) and for instructions that do not belong in a
  rule (E070: network calls, credential access, attempts to set other rules aside). The lines
  E070 accepts are listed with a reason in `tools/lint-exceptions.toml`.
- Workflows pin every action by commit, which the repository enforces, and Dependabot proposes
  updates. Secret scanning with push protection is on, and security problems are reported
  privately (SECURITY.md).
- Locked rules cannot be overridden by a project; the installer and `check` both refuse it.
- The repository is public. Reviewers check every change for internal hostnames, names and
  secrets before it merges. Every commit carries its author's own Git identity, never the default
  one that Git makes from a machine's user and host name; the maintainers' build machine commits
  under a maintainer's name.

## 9. Decisions

| Topic | Decision |
|---|---|
| Repository | `AartsenSoftware/ai-guidelines`, public |
| Copyright holder | Aartsen |
| Licence | MIT for scripts, CC BY 4.0 for rule text |
| Languages | Python, TypeScript, Go, C#, Rust, Java, Bash, HTML, CSS |
| Frameworks | Django, FastAPI, React, Express, Spring Boot; more only when a project needs one, from rules a human has written |
| Rule source | Written from scratch for Aartsen by the maintainers. Until a file is written, it holds one placeholder rule: follow the project's existing conventions for its subject |
| Rule IDs | Numbered from 001 in each file or section; never renumbered or reused |
| Installer | Adapters built at release time; `install.sh` and `install.ps1` with no runtime dependency |
| Vendored rules | Only detected languages and frameworks |
| Tooling in this repository | Python, run only in this repository's CI |
| Private overlay for internal rules | Not needed |
| Agents | `AGENTS.md`, and Claude Code through a `CLAUDE.md` that imports it; native adapters for Cursor and GitHub Copilot are parked until the organisation uses these tools (section 10) |
| Versioning | Semantic versions with major = mandatory; scheduled majors |
| Staleness | Always warn when behind; error when behind on major after the grace period |
| Pilot versions | 0.x only warns |
| Documentation site | Zensical on GitHub Pages, with the rule reference generated from `rules/`; fallback is MkDocs with the Read the Docs theme |
| Pilot project | `tests/fixtures/python-fastapi` in this repository (Python with FastAPI); the update check was tested on a pilot repository of its own, which was deleted after the test |
| Project overrides | Any rule can be waived or replaced with a recorded reason, except rules marked `(must, locked)` |

## 10. Parked for later discussion

- **Non-language technologies.** Dockerfile, SQL, Terraform, Kubernetes YAML and CI pipelines are
  Dimension 2 entries and are out of scope for the first release. Open question: do they live in
  `rules/languages/` or in a folder of their own?
- **More agents.** Native adapters for Cursor and GitHub Copilot, once the organisation uses
  these tools and can load-test them: the formats in section 4.1, verified again against the
  vendor documentation, each with a load test and a release of its own. Later, adapters for
  Windsurf and Cline.
- **Finer overrides.** Overrides limited to part of a project (by path) or with an expiry date.
- **Versioned documentation.** A site that shows the rules of older releases next to the latest.
