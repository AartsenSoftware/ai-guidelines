---
id: BASE-ARCH
dimension: base
title: Architecture and design
load-when: Designing, structuring or refactoring code, services or command-line tools
---

# Architecture and design

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **BASE-ARCH-001** (must): Follow the project's existing conventions for architecture and design.

## Refactoring

- **BASE-ARCH-002** (must): Refactor only code that the current task changes or depends on.
  Propose any other refactoring to the user instead of making it.
- **BASE-ARCH-003** (must): Treat a change to a published interface, such as a public API, a
  command-line option, a configuration key or a file format, as a change in behaviour, not as a
  refactoring. ([reference](../reference/base/architecture-design.md#base-arch-003))
- **BASE-ARCH-004** (must): Start a refactoring only when the test suite passes.
  ([reference](../reference/base/architecture-design.md#base-arch-004))
- **BASE-ARCH-005** (should): Before refactoring code that no test covers, add tests that pin
  down its current behaviour. ([reference](../reference/base/architecture-design.md#base-arch-005))
