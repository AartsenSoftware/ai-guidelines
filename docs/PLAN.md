# AI Guidelines – project plan

Status: **approved on 2026-12-04**

This repository is the single source of AI guidelines for the organisation. Coding agents, review
agents, developers and external collaborators all work from the same rules. The repository is
public.

## 1. Goals

- One source of rules that works with every popular coding agent.
- Agents load only the rules that matter for the task at hand (progressive disclosure).
- No rule is stated twice, and no common scenario is left uncovered (MECE).
- Any project can install the rules with one command and can tell whether it is up to date.
- Nothing on the consumer side depends on GitHub, so contributors on other git hosts can use it.

## 2. Design

### 2.1 Progressive disclosure

| Tier | Content | Loaded | Budget |
|---|---|---|---|
| 0 – Router | A managed block in `AGENTS.md`: the non-negotiable rules, the installed version, and a routing table ("before editing `*.py`, read …") | Always | ~50 lines |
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

Escalation path: base → language → framework. `typescript.md` extends `javascript.md`, so shared
rules live only in the JavaScript file.

**Mechanics**

- **Rule IDs.** Every rule has a stable ID: `BASE-SEC-003`, `PY-ERR-001`, `PY-DJANGO-002`. Review
  agents cite them; projects waive them.
- **Fixed sections.** Every language file uses the same eleven sections: tooling and formatting,
  naming, structure and idioms, types, error handling, testing, dependencies, documentation,
  security, performance, concurrency. A section holds only what is specific to that language and
  refers to the base rule it specialises. A section with nothing to add is not written out; it is
  listed in the file's `no-additions` field, which records that it was considered and keeps the
  file short.
- **Keywords.** Rules use RFC 2119 keywords (`must`, `should`, `may`).
- **Precedence.** Framework overrides language overrides base for `should` rules. A base `must`
  rule cannot be overridden downstream; a project can only waive it with a recorded reason.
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

## 3. Folder layout

### 3.1 This repository

```
ai-guidelines/
├── README.md  LICENSE  CONTRIBUTING.md  SECURITY.md  CODEOWNERS
├── VERSION  CHANGELOG.md  releases.json
├── AGENTS.md                    # this repository follows its own rules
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
│   │   ├── python.md  javascript.md  typescript.md  go.md  csharp.md
│   │   └── rust.md  php.md  powershell.md  bash.md  html.md  css.md
│   ├── frameworks/
│   │   ├── python/  javascript/  go/  csharp/  rust/  php/
│   │   └── powershell/  bash/  html/  css/
│   └── reference/               # tier 2, mirrors the structure above
├── schema/rule.schema.json
├── adapters/                    # templates per agent format
├── tools/                       # Python: linter, generator, coverage matrix
├── install.sh  install.ps1
├── tests/                       # fixture projects per language
├── docs/                        # this plan, rule style guide, governance, adoption guide
└── .github/workflows/           # lint, release, reusable check workflow
```

### 3.2 A project after installation

```
project/
├── AGENTS.md                    # managed block (router) + the project's own content
├── CLAUDE.md                    # imports AGENTS.md, only if Claude Code is selected
├── .ai-guidelines/
│   ├── config.yml               # languages, frameworks, agents, waivers
│   ├── lock.json                # version, commit SHA, file hashes
│   ├── ai-guidelines.sh / .ps1  # check and update commands
│   └── rules/                   # vendored copy of the selected rules
└── .cursor/rules/, .github/instructions/, .claude/rules/   # optional native adapters
```

The managed block sits between markers, so an update never touches the project's own
instructions. Generated files carry a "do not edit" header and are hash-checked.

### 3.3 Framework starter set

| Language | Frameworks |
|---|---|
| Python | Django, FastAPI, Flask |
| JavaScript / TypeScript | React, Next.js, Vue, Angular, Express, NestJS |
| Go | Gin, Chi |
| C# | ASP.NET Core, Blazor, EF Core |
| Rust | Axum, Actix Web, Tokio |
| PHP | Laravel, Symfony, WordPress |
| PowerShell | Pester |
| Bash | Bats |
| HTML / CSS | htmx, Tailwind, Sass, Bootstrap |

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
- **Waivers.** A project waives a rule in `config.yml` with the rule ID and a reason. The router
  lists active waivers so agents and reviewers see them.

### 4.1 Agents in the first release

| Agent | Entry point | Scoped loading |
|---|---|---|
| Everything that reads `AGENTS.md` (Codex, Cursor, Copilot, Gemini CLI, Windsurf, Zed, …) | `AGENTS.md` | Via the router table |
| Claude Code | `CLAUDE.md` importing `AGENTS.md` | `.claude/rules/` with path scoping |
| Cursor | `.cursor/rules/*.mdc` | `globs` |
| GitHub Copilot | `.github/instructions/*.instructions.md` | `applyTo` |

Native adapters for Windsurf and Cline follow in a later release. Each format is verified against
current vendor documentation before its adapter is built.

### 4.2 Projects outside GitHub

- The scripts need only a shell and HTTPS access to this public repository.
- The `check` command is vendored into the project, so it is always available.
- An optional pre-push hook runs `check` for contributors who have no CI integration.
- `check` is a plain script with exit codes, so any CI system can call it. The adoption guide
  gives an example for GitLab CI, Azure Pipelines and Jenkins.
- For work that reaches the organisation's GitHub repositories through a mirror, the check
  workflow runs on `push` as well as on pull requests. On a mirrored push it reports afterwards;
  it cannot block the push.

## 5. Versioning and update checks

### 5.1 Version numbers

Semantic version numbers, where the major number means "mandatory".

| Bump | Meaning | Example |
|---|---|---|
| Major | Every project must update | A new or tightened `must` rule; a harmful rule removed; a fix to `check` itself |
| Minor | New or changed content that can wait | A new framework file; new `should` rules; a new language; a non-urgent restructuring |
| Patch | Same rules, better wording | A rule rephrased; a typo fixed; a clearer example |

Release rhythm: mandatory changes are collected into a scheduled major release (for example once
a quarter). A mandatory change that cannot wait gets its own major release. Minor and patch
releases ship when ready.

### 5.2 The `check` command

`releases.json` is published at a fixed public URL. It lists the latest version and, for each
major release, its date, grace period and reason.

| Situation | Result | Exit code |
|---|---|---|
| On the latest version | Pass | 0 |
| Behind on minor or patch | Warning, with the age of the installed rules | 0 |
| Behind on major, inside the grace period | Warning, with the date enforcement starts | 0 |
| Behind on major, grace period over | Error, with the reason and the update command | 1 |
| Vendored rule files edited locally | Error | 2 |
| Public repository unreachable | Warning ("could not check") | 0 |

- **Grace period.** 7 days by default, set per major release, 0 for urgent releases.
- **Pilot versions.** While the project is on 0.x, `check` only warns. Enforcement starts at 1.0.0.

### 5.3 Automation on GitHub

A reusable workflow runs `check` on pull requests and pushes. A weekly job opens an update pull
request that includes the changelog excerpt.

## 6. Phases

| Phase | Deliverables | Done when | Status |
|---|---|---|---|
| 0 – Decisions | Section 8 of this plan | The plan is approved | Done |
| 1 – Foundation | Repository skeleton, frontmatter schema, rule ID scheme, section taxonomy, rule style guide, linter, lint workflow | The linter rejects a deliberately broken sample rule in CI | Done |
| 2 – Vertical slice | Router, two base files, one language, one framework, `AGENTS.md` adapter, installer MVP, release 0.1.0 | One pilot project is installed and two agents demonstrably load the right files | |
| 3 – Content | Remaining base files, all languages, the framework starter set, tier 2 reference material | The coverage matrix has no unexplained gaps and the duplicate check is clean | |
| 4 – Agent adapters | Native formats for Claude Code, Cursor and GitHub Copilot | Each adapter passes a load test on a fixture project | |
| 5 – Versioning | `releases.json`, release workflow, `check` and `update`, grace period, reusable workflow, weekly update pull request, pre-push hook | A pilot project moves through warn → grace → error → update | |
| 6 – Hardening | Load tests per agent, supply-chain controls, public-readiness review | See section 7; no open findings | |
| 7 – Launch | Release 1.0.0, adoption guide, review-agent checklist generated from the rules, rollout in waves | All target projects are on 1.x | |
| 8 – Operation | Change proposal process, CODEOWNERS per dimension, deprecation policy, adoption overview | Ongoing | |

## 7. Security

The rule files become instructions for every agent in the organisation, which makes this
repository a prompt-injection target.

- Protected main branch with required reviews; CODEOWNERS per dimension.
- Signed tags; the installer verifies the checksum of the release archive.
- Consumers pin a version and a commit SHA in `lock.json`.
- CI scans rule files for hidden Unicode and for instructions that do not belong in a rule
  (network calls, credential access, attempts to disable other rules).
- A review before going public confirms the repository holds no internal hostnames, names or
  secrets.

## 8. Decisions

| Topic | Decision |
|---|---|
| Repository | `AartsenSoftware/ai-guidelines`, public |
| Licence | MIT for scripts, CC BY 4.0 for rule text |
| Languages | Python, JavaScript, TypeScript, Go, C#, Rust, PHP, PowerShell, Bash, HTML, CSS |
| Installer | Adapters built at release time; `install.sh` and `install.ps1` with no runtime dependency |
| Vendored rules | Only detected languages and frameworks |
| Tooling in this repository | Python, run only in this repository's CI |
| Private overlay for internal rules | Not needed |
| Agents in the first release | `AGENTS.md`, Claude Code, Cursor, GitHub Copilot |
| Versioning | Semantic versions with major = mandatory; scheduled majors |
| Staleness | Always warn when behind; error when behind on major after the grace period |
| Pilot versions | 0.x only warns |

## 9. Parked for later discussion

- **Non-language technologies.** Dockerfile, SQL, Terraform, Kubernetes YAML and CI pipelines are
  Dimension 2 entries and are out of scope for the first release. Open question: do they live in
  `rules/languages/` or in a folder of their own?
- **More agents.** Native adapters for Windsurf and Cline.
