---
id: TS
dimension: language
title: TypeScript
globs: ["**/*.ts", "**/*.tsx"]
detect:
  files: ["tsconfig.json", "**/*.ts"]
no-additions: [PERF, CONC]
---

# TypeScript

## Tooling and formatting

- **TS-TOOL-001** (should): Enable `strict: true` in `tsconfig.json`.
  [Example](../reference/languages/typescript.md#ts-tool-001)
- **TS-TOOL-002** (should): Lint with ESLint before every commit (`npx eslint src/ --ext .ts,.tsx`).
  [Example](../reference/languages/typescript.md#ts-tool-002)
- **TS-TOOL-003** (should): Format with Prettier before every commit (`npx prettier --write src/`).
  [Example](../reference/languages/typescript.md#ts-tool-003)
- **TS-TOOL-004** (should): Type-check with `npx tsc --noEmit` before every commit.

## Naming

- **TS-NAME-001** (should): Name variables and functions in `camelCase`.
- **TS-NAME-002** (should): Name classes and interfaces in `PascalCase`.
- **TS-NAME-003** (should): Use `UPPER_SNAKE_CASE` for constant names.
- **TS-NAME-004** (should): Declare private class members as `#private` fields.
  [Example](../reference/languages/typescript.md#ts-name-004)

## Structure and idioms

- **TS-STRUCT-001** (should): Build strings with template literals instead of concatenating with `+`.
- **TS-STRUCT-002** (should): Use optional chaining (`user?.profile?.email`) to access values that may be missing.
- **TS-STRUCT-003** (should): Use nullish coalescing (`config.timeout ?? DEFAULT_TIMEOUT`) to supply default values.
- **TS-STRUCT-004** (should): Use destructuring (`const { firstName, email } = user`) to extract object properties.
- **TS-STRUCT-005** (should): Use the spread operator (`{ ...user, isActive: true }`) to create updated copies of objects.

## Types

- **TS-TYPE-001** (should): Declare explicit types for function parameters.
  [Example](../reference/languages/typescript.md#ts-type-001)
- **TS-TYPE-002** (should): Declare explicit return types for functions.
- **TS-TYPE-003** (should): Avoid `any`; use `unknown` when a type is truly unknown.
- **TS-TYPE-004** (should): Prefer `interface` for object shapes.
- **TS-TYPE-005** (should): Prefer `type` aliases for unions and intersections.
- **TS-TYPE-006** (should): Rely on type inference where the type is obvious from the value.
- **TS-TYPE-007** (should): Narrow `unknown` values with type guard functions (`v is string`).
- **TS-TYPE-008** (should): Model values that take one of several shapes, such as results, as discriminated unions.

## Error handling

- **TS-ERR-001** (should): Throw custom error classes that extend `Error`.
  [Example](../reference/languages/typescript.md#ts-err-001)

## Testing

- **TS-TEST-001** (should): Write tests with Jest or Vitest.
- **TS-TEST-002** (should): Suffix test files with `.test.ts` or `.spec.ts`.
- **TS-TEST-003** (should): Place test files next to their source file or in a `tests/` directory.
  [Example](../reference/languages/typescript.md#ts-test-003)
- **TS-TEST-004** (should): Assert thrown errors with `toThrow`, and rejected promises with `await expect(...).rejects.toThrow`.
  [Example](../reference/languages/typescript.md#ts-test-004)
- **TS-TEST-005** (should): Write tests of asynchronous code as `async` functions that `await` the result.
- **TS-TEST-006** (should): Set up and tear down shared test state in `beforeEach` and `afterEach`.
  [Example](../reference/languages/typescript.md#ts-test-006)
- **TS-TEST-007** (should): Cover input variations with parametrized tests (`it.each`).
  [Example](../reference/languages/typescript.md#ts-test-007)
- **TS-TEST-008** (should): Mock with the test runner's API: `vi.fn` for functions, `vi.mock` for modules and `vi.spyOn` for partial mocks.
  [Example](../reference/languages/typescript.md#ts-test-008)
- **TS-TEST-009** (should): Check the types that functions return with `expectTypeOf` assertions.
  [Example](../reference/languages/typescript.md#ts-test-009)
- **TS-TEST-010** (should): Type test data with factory functions that return the domain type and accept `Partial<T>` overrides.
  [Example](../reference/languages/typescript.md#ts-test-010)
- **TS-TEST-011** (should): Use fake timers (`vi.useFakeTimers`) for time-dependent code and restore real timers at the end of the test.
  [Example](../reference/languages/typescript.md#ts-test-011)
- **TS-TEST-012** (should): Configure coverage thresholds in the test runner: `coverageThreshold` for Jest, `coverage.thresholds` for Vitest.
  [Example](../reference/languages/typescript.md#ts-test-012)

## Dependencies

- **TS-DEP-001** (should): Group imports in this order: Node.js built-ins, third-party packages, then local imports, absolute before relative.
  [Example](../reference/languages/typescript.md#ts-dep-001)

## Documentation

- **TS-DOC-001** (should): Document public APIs with JSDoc comments.
  [Example](../reference/languages/typescript.md#ts-doc-001)

## Security

- **TS-SEC-001** (should): Validate all input with Zod schemas.
  [Example](../reference/languages/typescript.md#ts-sec-001)
- **TS-SEC-002** (should): Avoid `eval` and `new Function()`; parse data with `JSON.parse` instead.
