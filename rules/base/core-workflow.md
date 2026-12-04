---
id: BASE-FLOW
dimension: base
title: Core workflow
load-when: Starting, committing or handing over any change
---

# Core workflow

## Understand first

- **BASE-FLOW-001** (must): Read the code you are about to change, and the tests that cover it, before editing.
- **BASE-FLOW-002** (should): Follow the conventions already used in the file and the project wherever these guidelines are silent.
- **BASE-FLOW-003** (should): Ask before starting when the request can be read in two ways that lead to different changes.

## Scope

- **BASE-FLOW-004** (must): Change only what the task requires; propose unrelated improvements separately instead of making them.
- **BASE-FLOW-005** (must): Ask the owner before deleting files, discarding uncommitted work or rewriting published history.

## Version control

- **BASE-FLOW-006** (must): Work on a branch and merge through a reviewed pull request; never push directly to the default branch.
- **BASE-FLOW-007** (should): Make each commit one logical change, with a message that says what changed and why.

## Verification

- **BASE-FLOW-008** (must): Run the project's tests, linter and build for the code you changed before calling the work done.
- **BASE-FLOW-009** (must): Report results as they are: name every check that failed or was not run.
- **BASE-FLOW-010** (must): Never disable, skip or weaken a test or check to make a change pass.

## Handover

- **BASE-FLOW-011** (should): Describe in the pull request what changed, why, and how it was verified.
- **BASE-FLOW-012** (must): State the rule ID and the reason in the pull request when a change deviates from a `should` rule.
- **BASE-FLOW-013** (should): Cite the rule ID when a review comment rests on a guideline.
