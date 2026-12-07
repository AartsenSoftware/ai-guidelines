---
id: PY-FASTAPI
dimension: framework
title: FastAPI
extends: [PY]
globs: ["**/*.py"]
detect:
  contains:
    - file: pyproject.toml
      pattern: fastapi
    - file: requirements*.txt
      pattern: fastapi
---

# FastAPI

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **PY-FASTAPI-001** (must): Follow the project's existing FastAPI conventions.
