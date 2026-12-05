---
id: CS
dimension: language
title: C#
globs: ["**/*.cs"]
detect:
  files: ["**/*.csproj", "**/*.sln", "**/*.cs"]
no-additions: [DEP, DOC, SEC, PERF]
---

# C#

## Tooling and formatting

- **CS-TOOL-001** (should): Target C# 12 or later on .NET 8 or later.

## Naming

- **CS-NAME-001** (should): Name classes and methods in `PascalCase`.
- **CS-NAME-002** (should): Name local variables and parameters in `camelCase`.
- **CS-NAME-003** (should): Name private fields in `_camelCase`.
- **CS-NAME-004** (should): Name constants in `PascalCase`.
- **CS-NAME-005** (should): Name interfaces with an `I` prefix followed by `PascalCase`, such as `IUserRepository`.

## Structure and idioms

- **CS-STRUCT-001** (should): Use file-scoped namespace declarations, such as `namespace MyApp.Services;`.
  [Example](../reference/languages/csharp.md#cs-struct-001)
- **CS-STRUCT-002** (should): Use the null-conditional `?.` and null-coalescing `??` operators to handle possibly null values.
  [Example](../reference/languages/csharp.md#cs-type-001)
- **CS-STRUCT-003** (should): Use property patterns with `is` to test a type and its properties in one expression.
  [Example](../reference/languages/csharp.md#cs-type-001)

## Types

- **CS-TYPE-001** (should): Enable nullable reference types with `#nullable enable`.
  [Example](../reference/languages/csharp.md#cs-type-001)
- **CS-TYPE-002** (should): Mark every reference that may be null explicitly with `?`, such as `string?`.
  [Example](../reference/languages/csharp.md#cs-type-001)
- **CS-TYPE-003** (should): Declare immutable data as `record` types.
  [Example](../reference/languages/csharp.md#cs-type-003)
- **CS-TYPE-004** (should): Use init-only properties (`init`) for configuration objects.
  [Example](../reference/languages/csharp.md#cs-type-004)

## Error handling

- **CS-ERR-001** (should): Throw custom exception types derived from `Exception` for domain errors.
  [Example](../reference/languages/csharp.md#cs-err-001)
- **CS-ERR-002** (should): Pass the caught exception as the inner exception when wrapping it in a new exception.
  [Example](../reference/languages/csharp.md#cs-err-001)

## Testing

- **CS-TEST-001** (should): Use xUnit as the test framework; NUnit or MSTest are the alternatives.
- **CS-TEST-002** (should): Use `[Fact]` for single test cases.
  [Example](../reference/languages/csharp.md#cs-test-002)
- **CS-TEST-003** (should): Use `[Theory]` with `[InlineData]` for parametrized tests.
  [Example](../reference/languages/csharp.md#cs-test-002)
- **CS-TEST-004** (should): Mock dependencies with Moq `Mock<T>`.
  [Example](../reference/languages/csharp.md#cs-test-004)
- **CS-TEST-005** (should): Set up mock return values with `Setup` and `Returns` or `ReturnsAsync`.
  [Example](../reference/languages/csharp.md#cs-test-004)
- **CS-TEST-006** (should): Verify expected mock invocations with `Verify` and a `Times` count.
  [Example](../reference/languages/csharp.md#cs-test-004)
- **CS-TEST-007** (should): Test async methods directly in `async Task` tests that await them, without blocking.
  [Example](../reference/languages/csharp.md#cs-test-007)

## Concurrency

- **CS-CONC-001** (must): Always use `async` method signatures that return `Task` or `Task<T>`.
  [Example](../reference/languages/csharp.md#cs-conc-001)
- **CS-CONC-002** (should): Use `ConfigureAwait(false)` on awaited tasks in library code.
