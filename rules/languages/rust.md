---
id: RS
dimension: language
title: Rust
globs: ["**/*.rs"]
detect:
  files: ["Cargo.toml", "**/*.rs"]
no-additions: [DEP, DOC, SEC, PERF, CONC]
---

# Rust

## Tooling and formatting

- **RS-TOOL-001** (should): Target Rust 1.75 or later.

## Naming

- **RS-NAME-001** (should): Name types and traits in `PascalCase`.
  [Example](../reference/languages/rust.md#rs-name-001)
- **RS-NAME-002** (should): Name functions and variables in `snake_case`.
- **RS-NAME-003** (should): Name constants in `SCREAMING_SNAKE_CASE`.
  [Example](../reference/languages/rust.md#rs-name-003)
- **RS-NAME-004** (should): Name lifetimes with short lower-case names, such as `'short_lowercase`.

## Structure and idioms

- **RS-STRUCT-001** (should): Use `match` for exhaustive pattern matching.
- **RS-STRUCT-002** (should): Use `if let` to match a single pattern.
  [Example](../reference/languages/rust.md#rs-struct-002)

## Types

- **RS-TYPE-001** (should): Use `Option<T>` for values that may be absent.

## Error handling

- **RS-ERR-001** (should): Return `Result<T, E>` from fallible operations.
  [Example](../reference/languages/rust.md#rs-err-001)
- **RS-ERR-002** (should): Define error types with `#[derive(Error)]` from `thiserror`.
  [Example](../reference/languages/rust.md#rs-err-002)
- **RS-ERR-003** (should): Forward standard library errors with `#[error(transparent)]` and `#[from]`.
  [Example](../reference/languages/rust.md#rs-err-003)

## Testing

- **RS-TEST-001** (should): Put unit tests in a `#[cfg(test)]` module with `#[test]` functions.
  [Example](../reference/languages/rust.md#rs-test-001)
- **RS-TEST-002** (should): Use `#[should_panic]` to assert that code panics.
  [Example](../reference/languages/rust.md#rs-test-002)
- **RS-TEST-003** (should): Use `#[tokio::test]` for async test functions.
  [Example](../reference/languages/rust.md#rs-test-003)
- **RS-TEST-004** (should): Use `proptest` to generate test cases over input ranges.
  [Example](../reference/languages/rust.md#rs-test-004)
