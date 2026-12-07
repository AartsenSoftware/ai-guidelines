---
id: PY
dimension: language
title: Python
globs: ["**/*.py", "**/*.pyi"]
detect:
  files: ["pyproject.toml", "requirements*.txt", "setup.py", "setup.cfg", "Pipfile", "**/*.py"]
no-additions: [NAME, STRUCT, TYPE, ERR, TEST, DEP, DOC, SEC, PERF, CONC]
---

# Python

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## Tooling and formatting

- **PY-TOOL-001** (must): Follow the project's existing Python conventions.
