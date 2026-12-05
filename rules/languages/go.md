---
id: GO
dimension: language
title: Go
globs: ["**/*.go"]
detect:
  files: ["go.mod", "**/*.go"]
no-additions: [SEC]
---

# Go

## Tooling and formatting

- **GO-TOOL-001** (should): Target Go 1.20 or later.
- **GO-TOOL-002** (should): Follow Effective Go and Go Code Review Comments.
- **GO-TOOL-003** (should): Run `gofmt -w .` before committing.
- **GO-TOOL-004** (should): Run `goimports -w .` before committing.
- **GO-TOOL-005** (should): Keep lines under 120 characters.
- **GO-TOOL-006** (should): Break long function signatures and call chains over several lines.
  [Example](../reference/languages/go.md#go-tool-006)

## Naming

- **GO-NAME-001** (should): Name packages with a single lowercase word in singular form, without underscores or capitals.
  [Example](../reference/languages/go.md#go-name-001)
- **GO-NAME-002** (should): Name exported functions and methods in `PascalCase` and unexported ones in `camelCase`.
  [Example](../reference/languages/go.md#go-name-002)
- **GO-NAME-003** (should): Use short names such as `i` and `err` for local variables.
- **GO-NAME-004** (should): Use descriptive names for package-level variables.
- **GO-NAME-005** (should): Write acronyms in identifiers in upper case, such as `userID`, not in mixed case such as `HttpStatus`.
  [Example](../reference/languages/go.md#go-name-005)
- **GO-NAME-006** (should): End the name of a single-method interface in `-er`, such as `Reader`.

## Structure and idioms

- **GO-STRUCT-001** (should): Lay out a project with `cmd/` for entry points, `api/` for API definitions, `configs/`, `scripts/`, `deployments/`, `test/` for test data and fixtures, and `docs/`.
  [Example](../reference/languages/go.md#go-struct-001)
- **GO-STRUCT-002** (should): Put private code that other modules must not import in `internal/`.
- **GO-STRUCT-003** (should): Put public library code in `pkg/`.
- **GO-STRUCT-004** (should): Avoid deeply nested directories.

## Types

- **GO-TYPE-001** (should): Keep interfaces to 1-3 methods.
  [Example](../reference/languages/go.md#go-type-001)
- **GO-TYPE-002** (should): Accept interfaces as parameters and return concrete structs.
  [Example](../reference/languages/go.md#go-type-002)
- **GO-TYPE-003** (should): Embed interfaces to combine behaviours.
  [Example](../reference/languages/go.md#go-type-003)

## Error handling

- **GO-ERR-001** (must): Check every returned error; never ignore one with `_`.
  [Example](../reference/languages/go.md#go-err-001)
- **GO-ERR-002** (should): Wrap errors with `fmt.Errorf()` and `%w` to keep the error chain.
  [Example](../reference/languages/go.md#go-err-002)
- **GO-ERR-003** (should): Define sentinel errors at package level for known error cases.
  [Example](../reference/languages/go.md#go-err-003)
- **GO-ERR-004** (should): Define custom error types for domain-specific errors.
  [Example](../reference/languages/go.md#go-err-004)
- **GO-ERR-005** (should): Use `panic` only for unrecoverable errors such as programming bugs; return errors for runtime issues.

## Testing

- **GO-TEST-001** (should): Write tests with the standard library `testing` package.
- **GO-TEST-002** (should): Name test files `*_test.go`.
- **GO-TEST-003** (should): Name test functions `TestSubject_Scenario_Expected(t *testing.T)`.
  [Example](../reference/languages/go.md#go-test-003)
- **GO-TEST-004** (should): Use `package pkg_test` for black-box tests.
- **GO-TEST-005** (should): Use table-driven tests with `t.Run` subtests for multiple scenarios.
  [Example](../reference/languages/go.md#go-test-005)
- **GO-TEST-006** (should): Use `testify` for assertions: `require` when the test must stop on failure, `assert` when it can continue.
  [Example](../reference/languages/go.md#go-test-006)
- **GO-TEST-007** (should): Test errors with `assert.ErrorIs` for sentinel errors and `assert.ErrorAs` for error types.
  [Example](../reference/languages/go.md#go-test-007)
- **GO-TEST-008** (should): Use `TestMain` for package-wide setup and teardown.
  [Example](../reference/languages/go.md#go-test-008)
- **GO-TEST-009** (should): Call `t.Helper()` in test helper functions so error reports point to the caller.
  [Example](../reference/languages/go.md#go-test-009)
- **GO-TEST-010** (should): Clean up test resources with `t.Cleanup()` or `defer`.
  [Example](../reference/languages/go.md#go-test-010)
- **GO-TEST-011** (should): Keep test fixtures in a `testdata/` directory.
  [Example](../reference/languages/go.md#go-test-011)
- **GO-TEST-012** (should): Write mocks with `testify/mock`.
  [Example](../reference/languages/go.md#go-test-012)
- **GO-TEST-013** (should): Use hand-written stub structs that implement the dependency interface as simple test doubles.
  [Example](../reference/languages/go.md#go-test-013)
- **GO-TEST-014** (should): Fake HTTP servers with `httptest.NewServer`.
  [Example](../reference/languages/go.md#go-test-014)
- **GO-TEST-015** (should): Inject time through an interface such as `TimeProvider` with `Now() time.Time` in time-dependent code.
  [Example](../reference/languages/go.md#go-test-015)
- **GO-TEST-016** (should): Compare complex output against golden files in `testdata/`.
  [Example](../reference/languages/go.md#go-test-016)
- **GO-TEST-017** (should): Run tests with the race detector: `go test -race ./...`.
  [Example](../reference/languages/go.md#go-test-017)
- **GO-TEST-018** (should): Measure coverage with `go test -cover ./...`.
- **GO-TEST-019** (should): Exclude hard-to-test startup code from coverage with a build tag such as `//go:build !test`.
  [Example](../reference/languages/go.md#go-test-019)
- **GO-TEST-020** (should): Separate integration tests from unit tests with a build tag such as `integration`.
  [Example](../reference/languages/go.md#go-test-020)
- **GO-TEST-021** (should): Skip integration tests when `testing.Short()` is true, so `go test -short ./...` runs unit tests only.
- **GO-TEST-022** (should): Put integration tests in `test/integration/`.

## Dependencies

- **GO-DEP-001** (should): Group imports into standard library, third-party and local packages.
  [Example](../reference/languages/go.md#go-dep-001)

## Documentation

- **GO-DOC-001** (must): Give every exported name a doc comment that starts with the name.
- **GO-DOC-002** (should): Give each package a comment of the form `// Package name describes purpose.`
- **GO-DOC-003** (should): Wrap comments at about 80 characters.

## Performance

- **GO-PERF-001** (should): Pre-allocate slices with `make([]T, 0, n)` when the length is known.
  [Example](../reference/languages/go.md#go-perf-001)
- **GO-PERF-002** (should): Use `strings.Builder` for string concatenation.
  [Example](../reference/languages/go.md#go-perf-002)
- **GO-PERF-003** (should): Avoid `defer` in hot paths and tight loops.
- **GO-PERF-004** (should): Write benchmarks as `BenchmarkXxx(b *testing.B)` functions that loop `b.N` times.
  [Example](../reference/languages/go.md#go-perf-004)
- **GO-PERF-005** (should): Measure performance with `go test -bench=. -benchmem`.
- **GO-PERF-006** (should): Call `b.ResetTimer()` to exclude setup time from a benchmark.
- **GO-PERF-007** (should): Profile with `go test -cpuprofile=cpu.prof -bench=.` and `go tool pprof cpu.prof`.

## Concurrency

- **GO-CONC-001** (should): Use `sync.WaitGroup` to wait for goroutines.
  [Example](../reference/languages/go.md#go-conc-001)
- **GO-CONC-002** (should): Pass data to a goroutine as a parameter instead of capturing it in the closure.
  [Example](../reference/languages/go.md#go-conc-002)
- **GO-CONC-003** (should): Use `context.Context` for cancellation and timeouts.
  [Example](../reference/languages/go.md#go-conc-003)
- **GO-CONC-004** (should): Specify the direction of channel parameters with `chan<-` or `<-chan`.
  [Example](../reference/languages/go.md#go-conc-004)
- **GO-CONC-005** (should): Close a channel only from the sender.
- **GO-CONC-006** (should): Protect shared state with a `sync.Mutex`.
  [Example](../reference/languages/go.md#go-conc-006)
- **GO-CONC-007** (should): Use `sync.RWMutex` for read-heavy access to shared state.
