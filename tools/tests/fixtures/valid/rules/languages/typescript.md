---
id: TS
dimension: language
title: TypeScript
extends: [JS]
globs: ["**/*.ts", "**/*.tsx"]
detect:
  files: ["tsconfig.json"]
no-additions: [TOOL, NAME, STRUCT, ERR, TEST, DEP, DOC, SEC, PERF, CONC]
---

# TypeScript

## Types

- **TS-TYPE-001** (must): Enable `strict` in `tsconfig.json`.
- **TS-TYPE-002** (should): Use `unknown` instead of `any` for values whose type is not known.
