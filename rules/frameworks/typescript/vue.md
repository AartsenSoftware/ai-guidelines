---
id: TS-VUE
dimension: framework
title: Vue
extends: [TS]
globs: ["**/*.vue"]
detect:
  contains:
    - file: package.json
      pattern: '"vue"'
---

# Vue

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **TS-VUE-001** (must): Follow the project's existing Vue conventions.
