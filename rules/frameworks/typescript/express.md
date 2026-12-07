---
id: TS-EXPRESS
dimension: framework
title: Express
extends: [TS]
globs: ["**/*.ts", "**/*.js"]
detect:
  contains:
    - file: package.json
      pattern: '"express"'
---

# Express

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **TS-EXPRESS-001** (must): Follow the project's existing Express conventions.
