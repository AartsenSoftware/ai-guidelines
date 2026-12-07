---
id: GO
dimension: language
title: Go
globs: ["**/*.go"]
detect:
  files: ["go.mod", "**/*.go"]
no-additions: [NAME, STRUCT, TYPE, ERR, TEST, DEP, DOC, SEC, PERF, CONC]
---

# Go

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## Tooling and formatting

- **GO-TOOL-001** (must): Follow the project's existing Go conventions.
