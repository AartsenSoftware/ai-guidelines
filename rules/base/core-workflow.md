---
id: BASE-FLOW
dimension: base
title: Core workflow
load-when: Planning, committing, reviewing, merging, tagging or documenting any change
---

# Core workflow

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **BASE-FLOW-001** (must): Follow the project's existing conventions for core workflow.

## Commits

- **BASE-FLOW-002** (must): Commit a refactoring separately from any change in behaviour.
  ([reference](../reference/base/core-workflow.md#base-flow-002))
- **BASE-FLOW-003** (should): Name each refactoring in its commit message by its name in the
  catalog of Fowler's *Refactoring*, 2nd edition, such as `Extract Function`.
  ([reference](../reference/base/core-workflow.md#base-flow-003))

## Reviews

- **BASE-FLOW-004** (should): Name a review finding about code structure by its code smell in
  Fowler's *Refactoring*, 2nd edition, such as `Feature Envy`, together with the refactoring that
  removes it. ([reference](../reference/base/core-workflow.md#base-flow-004))
