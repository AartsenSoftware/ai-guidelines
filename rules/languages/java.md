---
id: JAVA
dimension: language
title: Java
globs: ["**/*.java"]
detect:
  files: ["pom.xml", "build.gradle", "build.gradle.kts", "**/*.java"]
no-additions: [DEP, DOC, SEC, PERF, CONC]
---

# Java

## Tooling and formatting

- **JAVA-TOOL-001** (should): Target Java 17 or a later LTS release.

## Naming

- **JAVA-NAME-001** (should): Name classes in PascalCase, such as `UserService`.
- **JAVA-NAME-002** (should): Name methods and variables in camelCase, such as `getUserById`.
- **JAVA-NAME-003** (should): Name constants in UPPER_SNAKE_CASE, such as `MAX_RETRIES`.
- **JAVA-NAME-004** (should): Name packages in lowercase, separated by dots, such as `com.example.service`.

## Structure and idioms

- **JAVA-STRUCT-001** (should): Use `var` for local variables.
  [Example](../reference/languages/java.md#java-struct-001)
- **JAVA-STRUCT-002** (should): Use pattern matching with `instanceof` instead of a separate cast.
  [Example](../reference/languages/java.md#java-struct-002)
- **JAVA-STRUCT-003** (should): Use switch expressions instead of switch statements.
  [Example](../reference/languages/java.md#java-struct-003)

## Types

- **JAVA-TYPE-001** (should): Use `record` for immutable data classes.
  [Example](../reference/languages/java.md#java-type-001)
- **JAVA-TYPE-002** (should): Return `Optional<T>` instead of `null` for values that may be absent.
  [Example](../reference/languages/java.md#java-type-002)
- **JAVA-TYPE-003** (should): Check required parameters with `Objects.requireNonNull()`.
  [Example](../reference/languages/java.md#java-type-003)
- **JAVA-TYPE-004** (should): Annotate method parameters that may not be null with `@NonNull` (Lombok or Jakarta).
  [Example](../reference/languages/java.md#java-type-004)

## Error handling

- **JAVA-ERR-001** (should): Extend `RuntimeException` for domain exceptions.
  [Example](../reference/languages/java.md#java-err-001)
- **JAVA-ERR-002** (should): Pass the caught exception as the `cause` argument when throwing a new exception from a `catch` block.
  [Example](../reference/languages/java.md#java-err-001)

## Testing

- **JAVA-TEST-001** (should): Write tests with JUnit 5.
- **JAVA-TEST-002** (should): Name test methods `method_Scenario_ExpectedResult`, such as `add_TwoNumbers_ReturnsSum`.
  [Example](../reference/languages/java.md#java-test-002)
- **JAVA-TEST-003** (should): Mock dependencies with Mockito `@Mock` fields.
  [Example](../reference/languages/java.md#java-test-003)
- **JAVA-TEST-004** (should): Annotate test classes that use Mockito mocks with `@ExtendWith(MockitoExtension.class)`.
  [Example](../reference/languages/java.md#java-test-003)
- **JAVA-TEST-005** (should): Write one test class per production class.
