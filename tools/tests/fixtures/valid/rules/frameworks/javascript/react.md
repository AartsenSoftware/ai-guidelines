---
id: JS-REACT
dimension: framework
title: React
extends: [JS]
globs: ["**/*.jsx", "**/*.tsx"]
detect:
  contains:
    - file: package.json
      pattern: '"react"'
---

# React

## Components

- **JS-REACT-001** (should): Write components as functions, not classes.

## Hooks

- **JS-REACT-002** (must): Call hooks only at the top level of a component or custom hook.
