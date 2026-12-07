---
id: JAVA
dimension: language
title: Java
globs: ["**/*.java"]
detect:
  files: ["pom.xml", "build.gradle", "build.gradle.kts", "**/*.java"]
no-additions: [NAME, STRUCT, TYPE, ERR, TEST, DEP, DOC, SEC, PERF, CONC]
---

# Java

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## Tooling and formatting

- **JAVA-TOOL-001** (must): Follow the project's existing Java conventions.
