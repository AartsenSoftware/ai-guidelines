---
id: JS
dimension: language
title: JavaScript
globs: ["**/*.js", "**/*.mjs", "**/*.cjs"]
detect:
  files: ["package.json"]
no-additions: [TYPE, TEST, DEP, DOC, PERF, CONC]
---

# JavaScript

## Tooling and formatting

- **JS-TOOL-001** (must): Format with the formatter the project has configured before committing.

## Naming

- **JS-NAME-001** (should): Name functions and variables in `camelCase` and classes in `PascalCase`.

## Structure and idioms

- **JS-STRUCT-001** (should): Declare bindings with `const`; use `let` only when reassignment is needed.

## Error handling

- **JS-ERR-001** (must): Reject promises with `Error` objects, never with strings or plain objects.

## Security

- **JS-SEC-001** (must): Never pass untrusted input to `eval` or `new Function`; this applies BASE-SEC-002.
  [Background](../reference/languages/javascript.md#js-sec-001)
