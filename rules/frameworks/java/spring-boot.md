---
id: JAVA-SPRING
dimension: framework
title: Spring Boot
extends: [JAVA]
globs: ["**/*.java"]
detect:
  contains:
    - file: pom.xml
      pattern: spring-boot
    - file: build.gradle
      pattern: spring-boot
    - file: build.gradle.kts
      pattern: spring-boot
---

# Spring Boot

<!-- Boilerplate: Aartsen is writing these rules from scratch. Until they are written, this file
holds one placeholder rule. -->

## General

- **JAVA-SPRING-001** (must): Follow the project's existing Spring Boot conventions.
