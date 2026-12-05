---
id: BASE-FLOW
dimension: base
title: Core workflow
load-when: Planning, committing, reviewing, merging, tagging or documenting any change
---

# Core workflow

## Planning

- **BASE-FLOW-001** (should): Clarify the requirements before building anything.
- **BASE-FLOW-002** (should): Size each task at 1-4 hours of work and 3-10 files: break larger tasks into subtasks and combine smaller ones.
- **BASE-FLOW-003** (should): Identify the dependencies and risks of a task before starting it.
- **BASE-FLOW-004** (should): Design the approach before coding.
- **BASE-FLOW-005** (should): Work on the task with the highest impact first.
- **BASE-FLOW-006** (should): Prioritise features with MoSCoW: must have, should have, could have and won't have (not now).
- **BASE-FLOW-007** (should): Finish and ship one task before starting the next.
- **BASE-FLOW-008** (should): Validate a feature with users before building a sophisticated version of it.
- **BASE-FLOW-009** (should): Build only what is needed now; add fields and features when they are requested, not for hypothetical future needs.
  [Example](../reference/base/core-workflow.md#base-flow-009)
- **BASE-FLOW-010** (should): Prefer the simplest solution that meets the requirements.
- **BASE-FLOW-011** (should): Decide at the last responsible moment: defer choices such as the database, caching and microservices until they are proven necessary.
- **BASE-FLOW-012** (should): Use an existing solution instead of building one when it meets the need.
- **BASE-FLOW-013** (should): Deliver in small batches of 1-3 days of work.
- **BASE-FLOW-014** (should): Build a feature in layers: ship the core functionality first, then enhance it incrementally.

## Specifications

- **BASE-FLOW-015** (must): Write a machine-readable specification before writing the code for it.
- **BASE-FLOW-016** (must): Give every specification a unique ID.
- **BASE-FLOW-017** (should): Format specification IDs as `[PREFIX-COMPONENT-NUMBER]`, with prefix `REQ` (requirement), `SPEC` (specification), `TASK` (implementation task) or `TEST` (test case).
- **BASE-FLOW-018** (should): Write requirements with the EARS templates: ubiquitous, event-driven (`WHEN`), state-driven (`WHILE`), optional (`WHERE`) or unwanted behaviour (`IF ... THEN`), each with "the system shall".
  [Example](../reference/base/core-workflow.md#base-flow-018)
- **BASE-FLOW-019** (must): Give every specification acceptance criteria.
- **BASE-FLOW-020** (must): Reference the specification ID in the code that implements it and in the tests that verify it.
  [Example](../reference/base/core-workflow.md#base-flow-020)
- **BASE-FLOW-021** (must): Update a specification when its requirements change, so that it does not diverge from the code.
- **BASE-FLOW-022** (must): Maintain a traceability matrix from each specification to its implementation and tests.
- **BASE-FLOW-023** (should): Have each specification reviewed by the product owner, developers, QA and security before implementation.

## Version control

- **BASE-FLOW-024** (must): Commit and push frequently throughout development, not only when the task is complete.
- **BASE-FLOW-025** (should): Commit at least once per completed subtask, and preferably every 15-30 minutes of active development.
- **BASE-FLOW-026** (should): Push right after each commit, and at least once per hour of active development.
- **BASE-FLOW-027** (must): Never complete a task, move on to the next task or end a work session with uncommitted or unpushed changes.
- **BASE-FLOW-028** (must): Commit and push directly to `main` (trunk-based); do not create a feature branch or open a pull request unless one is explicitly requested, the change needs isolation (long-running or risky work) or branch protection requires one.
- **BASE-FLOW-029** (should): When a feature branch is needed, create it from `main` and name it `feature/<description>` or `fix/<description>`.
- **BASE-FLOW-030** (should): Merge a feature branch within 1-3 days of creating it.
- **BASE-FLOW-031** (should): Delete a feature branch after merging it.
- **BASE-FLOW-032** (should): Make each commit atomic: one logical change whose parts are related.
- **BASE-FLOW-033** (should): Commit tests in their own commits, separate from the code changes.
- **BASE-FLOW-034** (should): Write a descriptive commit message instead of a vague one such as `updates`, `wip` or `fix stuff`.
- **BASE-FLOW-035** (must): In pre-production and production projects, write commit messages as `<type>: <short description>`, with type `feat`, `fix`, `test`, `refactor`, `docs`, `style`, `chore` or `perf`.
  [Example](../reference/base/core-workflow.md#base-flow-035)
- **BASE-FLOW-036** (must): Run the tests locally before committing, and commit only code that compiles, builds and passes all tests.
- **BASE-FLOW-037** (should): Push only code that runs without console errors or warnings.
- **BASE-FLOW-038** (must): Keep build artifacts and dependencies out of commits.
- **BASE-FLOW-039** (must): Keep personal configuration files out of commits.
- **BASE-FLOW-040** (must): Remove debug statements before committing, unless they are intentional.
- **BASE-FLOW-041** (must): In pre-production and production repositories, enable branch protection on `main`.
- **BASE-FLOW-042** (must): Merge a pull request only after a completed code review with the required approvals: one in pre-production projects, two in production projects.
- **BASE-FLOW-043** (must): In production projects, run automated pre-commit hooks.
- **BASE-FLOW-044** (should): In production projects, sign commits with GPG.

## Code review

- **BASE-FLOW-045** (should): Review your own changes before asking for a review.
- **BASE-FLOW-046** (should): Keep each pull request to one logical change.
- **BASE-FLOW-047** (should): Describe in the pull request what changed and why.
- **BASE-FLOW-048** (should): Respond to review feedback instead of ignoring it.
- **BASE-FLOW-049** (should): Make review comments constructive by suggesting an improvement.
- **BASE-FLOW-050** (should): Focus a review on logic, security and maintainability.
- **BASE-FLOW-051** (should): Ask questions in a review where you do not understand a change.
- **BASE-FLOW-052** (should): Explain in a review comment why a change is needed, with its context (such as an ADR or document) and a learning resource.
  [Example](../reference/base/core-workflow.md#base-flow-052)
- **BASE-FLOW-053** (should): Acknowledge good work in reviews.

## Parallel work

- **BASE-FLOW-054** (must): Split parallel work into independent tasks, each owning distinct files.
- **BASE-FLOW-055** (must): Define and agree the interface contracts before parallel work begins.
  [Example](../reference/base/core-workflow.md#base-flow-055)
- **BASE-FLOW-056** (should): Give each parallel task a well-defined scope with clear deliverables and boundaries.
- **BASE-FLOW-057** (should): Give each parallel task its own self-contained tests.
- **BASE-FLOW-058** (should): Work on each parallel task in its own branch.
- **BASE-FLOW-059** (should): Maintain a shared tracker of the active parallel tasks with their branch, owner, files and interface contracts.
  [Example](../reference/base/core-workflow.md#base-flow-059)
- **BASE-FLOW-060** (should): Rebase a parallel task on the latest `main` and resolve its conflicts before merging it.
- **BASE-FLOW-061** (should): Verify before merging that a parallel task's implementation matches the agreed interface contracts.
- **BASE-FLOW-062** (should): Keep a parallel task free of breaking changes to shared code.
- **BASE-FLOW-063** (should): Merge a parallel task as soon as it is complete.
- **BASE-FLOW-064** (should): Notify the other task owners when merging a parallel task.
- **BASE-FLOW-065** (must): Never resolve a merge conflict by accepting "theirs" or "ours" blindly; understand both changes and combine them.
  [Example](../reference/base/core-workflow.md#base-flow-065)
- **BASE-FLOW-066** (should): Run the full test suite after merging parallel tasks.
- **BASE-FLOW-067** (should): Test the user workflows end to end by hand after merging parallel tasks.

## Releases and tags

- **BASE-FLOW-068** (must): Tag every production release, security patch, pre-production deployment and stable milestone.
- **BASE-FLOW-069** (should): Consider tagging development milestones and the commit before a major refactor.
- **BASE-FLOW-070** (must): Never tag work in progress, failed builds, personal experiments or code whose tests fail.
- **BASE-FLOW-071** (must): Always use annotated tags (`git tag -a`) for releases.
  [Example](../reference/base/core-workflow.md#base-flow-071)
- **BASE-FLOW-072** (should): Use lightweight tags only for personal bookmarks and temporary markers.
- **BASE-FLOW-073** (should): Sign production and security-critical release tags (`git tag -s`).
- **BASE-FLOW-074** (must): In pre-production and production projects, name release tags `YYYY-MM-DD-vMAJOR.MINOR.PATCH-description` or, as the alternative, `vMAJOR.MINOR.PATCH[-prerelease][+build]`.
  [Example](../reference/base/core-workflow.md#base-flow-074)
- **BASE-FLOW-075** (should): Follow Semantic Versioning: increment PATCH for backward-compatible bug fixes, MINOR for backward-compatible features and MAJOR for breaking changes.
- **BASE-FLOW-076** (should): Write the tag description in kebab-case, under 50 characters, starting with an action word such as `add`, `fix`, `update`, `remove` or `implement`.
- **BASE-FLOW-077** (must): In production projects, put a changelog of the changes since the previous tag in each release tag's message.
  [Example](../reference/base/core-workflow.md#base-flow-077)
- **BASE-FLOW-078** (must): In production projects, mark pre-releases with a pre-release tag such as `v1.2.0-alpha.1`, `v1.2.0-beta.1` or `v1.2.0-rc.1`.
- **BASE-FLOW-079** (should): Tag a release before deploying it to production.
- **BASE-FLOW-080** (should): Verify a change in staging before deploying it to production.
- **BASE-FLOW-081** (should): Deploy frequently, in hours rather than weeks.
- **BASE-FLOW-082** (should): Have developers deploy their own code.
- **BASE-FLOW-083** (should): Record each tagged release in `CHANGELOG.md`.
  [Example](../reference/base/core-workflow.md#base-flow-083)
- **BASE-FLOW-084** (should): Protect production tags against deletion in the repository settings.
- **BASE-FLOW-085** (must): Never modify a pushed tag; create a new version instead.
- **BASE-FLOW-086** (should): Keep production release, major version and security patch tags forever, delete development milestone and pre-release tags after 90 days, and delete temporary markers and failed-release tags after use.

## Documentation and knowledge

- **BASE-FLOW-087** (should): Document every public API with its signature and behaviour.
  [Example](../reference/base/core-workflow.md#base-flow-087)
- **BASE-FLOW-088** (should): Comment complex logic and non-obvious edge cases in the code.
- **BASE-FLOW-089** (should): Describe in `README.md` what the project does and how to set it up, run it and deploy it.
- **BASE-FLOW-090** (should): Provide usage examples that show how to use the code.
- **BASE-FLOW-091** (should): Update the documentation that a change makes outdated.
- **BASE-FLOW-092** (should): Keep the deeper documentation under `docs/`, in `architecture/`, `design/`, `operations/` and `onboarding/`.
- **BASE-FLOW-093** (should): Record the root cause and the solution of a difficult bug in its issue or in a document.
- **BASE-FLOW-094** (should): Write a short note in the team wiki when you discover a non-obvious pattern.
- **BASE-FLOW-095** (should): Record decisions and trade-offs in a decision log with context, decision, impact, status and when to revisit.
  [Example](../reference/base/core-workflow.md#base-flow-095)

## Debugging, performance and technical debt

- **BASE-FLOW-096** (should): Reproduce a bug consistently before fixing it.
- **BASE-FLOW-097** (should): Isolate a bug and determine its root cause before fixing it.
- **BASE-FLOW-098** (should): Fix the root cause of a bug, not its symptoms.
- **BASE-FLOW-099** (must): Profile to find the bottleneck before optimising; do not guess.
  [Example](../reference/base/core-workflow.md#base-flow-099)
- **BASE-FLOW-100** (must): Do not build multi-layer caching before product-market fit; use a simple cache.
- **BASE-FLOW-101** (should): Optimise only the hot paths.
- **BASE-FLOW-102** (should): Optimise only code that already works correctly.
- **BASE-FLOW-103** (should): Measure again after optimising to verify the improvement.
- **BASE-FLOW-104** (should): Document each optimisation with an explanation.
- **BASE-FLOW-105** (should): Track known technical debt, recording what it is and why it was taken on.
- **BASE-FLOW-106** (should): Take on technical debt only as a deliberate, time-boxed decision.
