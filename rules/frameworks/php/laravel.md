---
id: PHP-LARAVEL
dimension: framework
title: Laravel
extends: [PHP]
globs: ["**/*.php"]
detect:
  contains:
    - file: composer.json
      pattern: '"laravel/framework"'
---

# Laravel

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **PHP-LARAVEL-001** (must): Follow the project's existing Laravel conventions.
