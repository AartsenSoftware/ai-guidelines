---
id: BASE-TEST
dimension: base
title: Testing and quality
load-when: Writing, changing or reviewing tests, or checking code against the quality standards
---

# Testing and quality

## Test discipline

- **BASE-TEST-001** (must): Make all tests pass before moving on, marking a task complete or saying the work is done; when tests fail, fix the code, refactoring or feature that broke them.
- **BASE-TEST-002** (should): Write tests for new code and new features as you write the code.
- **BASE-TEST-003** (must): In pre-production and production projects, write unit tests for new code.
- **BASE-TEST-004** (must): In production projects, write integration tests for the points where components interact.
- **BASE-TEST-005** (should): In production projects, write end-to-end tests for the critical user workflows only.
- **BASE-TEST-006** (must): In MVP projects, do not write comprehensive end-to-end tests; test by hand and write unit tests for the critical paths.
- **BASE-TEST-007** (must): In production projects, write the test first and follow red-green-refactor: a failing test, the minimal code to pass it, then refactoring.
  [Example](../reference/base/testing-quality.md#base-test-007)
- **BASE-TEST-008** (should): Add a regression test with every bug fix.
- **BASE-TEST-009** (should): Skip or ignore a test only with a stated justification; fix or remove tests that are skipped often.
- **BASE-TEST-010** (should): Deploy only when all CI, integration and end-to-end tests pass.

## What and how to test

- **BASE-TEST-011** (must): Do not write tests for third-party library internals, framework code you have not customised, auto-generated code or getters and setters without logic; test your own logic instead.
- **BASE-TEST-012** (should): Test edge cases and boundary conditions.
- **BASE-TEST-013** (should): Test error handling.
- **BASE-TEST-014** (should): Give each function at least one test.
- **BASE-TEST-015** (should): Keep the test suite at roughly 70% unit, 20% integration and 10% end-to-end tests.
- **BASE-TEST-016** (should): Structure each test as Arrange, Act, Assert.
  [Example](../reference/base/testing-quality.md#base-test-016)
- **BASE-TEST-017** (should): Test one behaviour per test or acceptance scenario.
- **BASE-TEST-018** (should): Use one assertion per test where practical.
- **BASE-TEST-019** (should): Test behaviour through the public API, not implementation details.
- **BASE-TEST-020** (should): Name tests `test_<what>_<when>_<expected_result>`.
  [Example](../reference/base/testing-quality.md#base-test-020)
- **BASE-TEST-021** (should): Use property-based tests for algorithms, data transformations, validation and parsing logic, and API contracts and invariants.
  [Example](../reference/base/testing-quality.md#base-test-021)
- **BASE-TEST-022** (should): Use snapshot tests only for deterministic output such as UI rendering, API responses and generated reports.
- **BASE-TEST-023** (should): Mock external API calls, database operations, the file system, time and third-party services in unit tests.
- **BASE-TEST-024** (should): Verify interactions with a mock only when the interaction itself is critical behaviour.
- **BASE-TEST-025** (should): Use real dependencies for code you own, simple data structures, pure functions and databases in integration tests.
- **BASE-TEST-026** (should): Mirror the source structure in the test folders.
- **BASE-TEST-027** (should): Group tests by type in `unit/`, `integration/` and `e2e/` folders.
- **BASE-TEST-028** (should): Refactor tests like production code: move duplicated setup into shared fixtures.
  [Example](../reference/base/testing-quality.md#base-test-028)
- **BASE-TEST-029** (should): Move setup into a shared setup method only when at least three tests use it.
- **BASE-TEST-030** (should): Use fixtures or builders to set up complex objects in tests.

## Coverage and mutation testing

- **BASE-TEST-031** (should): Keep test coverage at or above 40% in MVP, 60% in pre-production and 80% in production projects.
- **BASE-TEST-032** (should): Keep test coverage at or above 90% for business logic and 80% for API handlers.
- **BASE-TEST-033** (must): In production projects, cover critical code with automated tests to at least 80%.
- **BASE-TEST-034** (must): In production projects, enforce the coverage threshold in CI.
- **BASE-TEST-035** (should): In production projects, fail the build when the mutation score on changed code is below 70%.
  [Example](../reference/base/testing-quality.md#base-test-035)
- **BASE-TEST-036** (must): Do not target a 100% mutation score.
- **BASE-TEST-037** (should): Kill a surviving mutant by adding or tightening a test that checks the behaviour the mutant changed.
- **BASE-TEST-038** (should): Suppress an equivalent mutant with a comment that gives the reason.
- **BASE-TEST-039** (should): Delete dead code that a surviving mutant reveals instead of testing it.
- **BASE-TEST-040** (must): Do not kill mutants by asserting implementation details such as call counts or private state; assert behaviour.
- **BASE-TEST-041** (should): Compare mutation scores only between runs of the same tool.
- **BASE-TEST-042** (should): Run mutation testing on the changed code of each pull request, and on the full code base on a schedule.
- **BASE-TEST-043** (should): Use mutation testing for core domain logic, AI-generated tests and code with a high coverage number, not for generated code, slow integration or end-to-end suites, or code without unit tests.

## Speed and flaky tests

- **BASE-TEST-044** (should): Keep each unit test under 100 ms, each integration test under 5 s, each end-to-end test under 60 s and the full suite under 10 minutes.
- **BASE-TEST-045** (should): Run fast unit tests before each commit in under 10 seconds, all unit and integration tests on each pull request in under 5 minutes, the complete suite with end-to-end tests after merging in under 30 minutes, and extended, performance and security tests nightly.
- **BASE-TEST-046** (should): Control time in time-dependent tests by mocking it instead of sleeping.
  [Example](../reference/base/testing-quality.md#base-test-046)
- **BASE-TEST-047** (should): Make tests deterministic, without random behaviour.
- **BASE-TEST-048** (should): Use synchronisation primitives such as barriers or locks for race conditions in tests.
- **BASE-TEST-049** (must): Isolate tests from shared state with fixtures and cleanup, so that each test runs independently of the others and of their order.
- **BASE-TEST-050** (should): Fix or quarantine flaky tests.

## Acceptance tests

- **BASE-TEST-051** (should): Define the acceptance criteria of a feature together with the product owner or business analyst, a developer and a tester before development.
- **BASE-TEST-052** (should): Write the executable acceptance tests before implementing the feature, and see them fail.
  [Example](../reference/base/testing-quality.md#base-test-052)
- **BASE-TEST-053** (should): Write user stories that are independent, negotiable, valuable, estimable, small and testable (INVEST).
- **BASE-TEST-054** (should): Write acceptance criteria as Given-When-Then scenarios.
  [Example](../reference/base/testing-quality.md#base-test-054)
- **BASE-TEST-055** (should): Write acceptance criteria in business language, not in technical terms such as endpoints and payloads.
- **BASE-TEST-056** (should): Describe behaviour in acceptance scenarios, not implementation details such as element IDs or database tables.
- **BASE-TEST-057** (should): Cover the key examples in acceptance tests and leave the remaining edge cases to unit tests.
- **BASE-TEST-058** (should): State concrete, observable outcomes in scenarios instead of vague ones such as "the system processes the request".
- **BASE-TEST-059** (should): Cover the happy path and the edge cases in the acceptance examples.
- **BASE-TEST-060** (should): Update the acceptance tests when the requirements change.
- **BASE-TEST-061** (should): Run the acceptance tests in the CI/CD pipeline.

## Code quality

- **BASE-TEST-062** (must): In pre-production and production projects, check code with a linter.
- **BASE-TEST-063** (must): In pre-production and production projects, format code with an auto-formatter.
- **BASE-TEST-064** (must): In production projects, type-check the code.
- **BASE-TEST-065** (must): In production projects, run duplication detection.
- **BASE-TEST-066** (should): Keep code duplication below 5%, with a target below 3%.
- **BASE-TEST-067** (must): In production projects, run static analysis.
- **BASE-TEST-068** (must): In production projects, keep the cyclomatic complexity of each function below 10.
- **BASE-TEST-069** (should): Run the linters, formatters and type checks before committing and before merging.
- **BASE-TEST-070** (should): Keep functions to 20-25 lines or fewer.
- **BASE-TEST-071** (should): Keep files to 300-500 lines or fewer by splitting large files into logical modules.
- **BASE-TEST-072** (should): Declare explicit types for parameters and return values.
- **BASE-TEST-073** (must): Handle errors in every function that can fail.
- **BASE-TEST-074** (should): Catch specific exceptions instead of using a catch-all.
- **BASE-TEST-075** (should): Write actionable error messages.
- **BASE-TEST-076** (should): Include context in error messages.
- **BASE-TEST-077** (should): Log errors with their context.
- **BASE-TEST-078** (should): Extract duplicated logic into shared functions.
- **BASE-TEST-079** (should): Use named constants instead of magic numbers and strings.
  [Example](../reference/base/testing-quality.md#base-test-079)
- **BASE-TEST-080** (should): Use meaningful, descriptive names.
- **BASE-TEST-081** (should): Avoid abbreviations in names unless they are universally understood.
- **BASE-TEST-082** (should): Name functions with verb phrases.
- **BASE-TEST-083** (should): Prefix boolean names with `is`, `has` or `should`.
- **BASE-TEST-084** (should): Follow the conventions of the language.
- **BASE-TEST-085** (should): Delete unused imports, variables and dead code paths.
- **BASE-TEST-086** (must): Delete commented-out code instead of leaving it in.
- **BASE-TEST-087** (should): Refactor immediately when a function or file exceeds its size limit, code is duplicated, error handling or documentation is missing, or a name is unclear.
