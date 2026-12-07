---
id: TS-REACT
dimension: framework
title: React
extends: [TS]
globs: ["**/*.tsx", "**/*.jsx"]
detect:
  contains:
    - file: package.json
      pattern: '"react"'
---

# React

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **TS-REACT-001** (must): Follow the project's existing React conventions.
