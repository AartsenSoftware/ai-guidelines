---
id: RS
dimension: language
title: Rust
globs: ["**/*.rs"]
detect:
  files: ["Cargo.toml", "**/*.rs"]
no-additions: [NAME, STRUCT, TYPE, ERR, TEST, DEP, DOC, SEC, PERF, CONC]
---

# Rust

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## Tooling and formatting

- **RS-TOOL-001** (must): Follow the project's existing Rust conventions.
