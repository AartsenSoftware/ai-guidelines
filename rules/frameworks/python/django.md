---
id: PY-DJANGO
dimension: framework
title: Django
extends: [PY]
globs: ["**/*.py", "**/*.html"]
detect:
  files: ["manage.py"]
  contains:
    - file: pyproject.toml
      pattern: django
    - file: requirements*.txt
      pattern: django
---

# Django

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **PY-DJANGO-001** (must): Follow the project's existing Django conventions.
