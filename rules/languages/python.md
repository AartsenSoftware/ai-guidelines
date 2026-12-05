---
id: PY
dimension: language
title: Python
globs: ["**/*.py", "**/*.pyi"]
detect:
  files: ["pyproject.toml", "requirements*.txt", "setup.py", "setup.cfg", "Pipfile", "**/*.py"]
no-additions: [PERF, CONC]
---

# Python

## Tooling and formatting

- **PY-TOOL-001** (must): Lint the code with `ruff`.
  [Example](../reference/languages/python.md#py-tool-001)
- **PY-TOOL-002** (must): Sort imports with `ruff`.
- **PY-TOOL-003** (must): Format the code with `black`.
- **PY-TOOL-004** (must): Check types with `mypy` in strict mode (`mypy --strict` or `strict = true`).
- **PY-TOOL-005** (should): Configure `black`, `ruff` and `mypy` in `pyproject.toml`.
  [Example](../reference/languages/python.md#py-tool-005)
- **PY-TOOL-006** (should): Set the line length to 100 for both `black` and `ruff`.
- **PY-TOOL-007** (should): Select the `ruff` rule sets `E`, `F`, `I`, `N` and `W`.
- **PY-TOOL-008** (should): Target Python 3.11 or later in the tool configuration (`target-version`, `python_version`).

## Naming

- **PY-NAME-001** (should): Name functions and variables in `snake_case` (PEP 8).
  [Example](../reference/languages/python.md#py-name-001)
- **PY-NAME-002** (should): Name classes in `PascalCase`.
- **PY-NAME-003** (should): Name constants in `UPPER_SNAKE_CASE`.
- **PY-NAME-004** (should): Give private attributes a single leading underscore, such as `_cache`.

## Structure and idioms

- **PY-STRUCT-001** (should): Format strings with f-strings only, not with `%` or `str.format()`.
  [Example](../reference/languages/python.md#py-struct-001)
- **PY-STRUCT-002** (should): Use a context manager (`with`) for file operations.
  [Example](../reference/languages/python.md#py-struct-002)
- **PY-STRUCT-003** (should): Build lists with comprehensions instead of loops.
  [Example](../reference/languages/python.md#py-struct-003)
- **PY-STRUCT-004** (should): Default a list or dict parameter to `None` and create the value inside the function instead of using a mutable default argument.
  [Example](../reference/languages/python.md#py-struct-004)
- **PY-STRUCT-005** (should): Keep each Python function to at most 20 lines.
- **PY-STRUCT-006** (should): Keep each Python module to at most 300 lines.

## Types

- **PY-TYPE-001** (must): Give every function type hints (PEP 484).
  [Example](../reference/languages/python.md#py-type-001)
- **PY-TYPE-002** (should): Write generic types in the built-in form, such as `list[T]` and `dict[K, V]`, not `List[T]` or `Dict[K, V]`.
- **PY-TYPE-003** (should): Use `dataclasses` for simple data structures.
  [Example](../reference/languages/python.md#py-type-003)
- **PY-TYPE-004** (should): Use Pydantic models for data that needs validation.

## Error handling

- **PY-ERR-001** (must): Catch specific exceptions only; never use a bare `except:`.
- **PY-ERR-002** (should): Define custom exception classes for domain-specific errors.
  [Example](../reference/languages/python.md#py-err-002)

## Testing

- **PY-TEST-001** (should): Write tests with pytest.
  [Example](../reference/languages/python.md#py-test-001)
- **PY-TEST-002** (should): Keep tests in a top-level `tests/` directory next to the package under `src/`.
  [Example](../reference/languages/python.md#py-test-002)
- **PY-TEST-003** (should): Name test files `test_*.py`.
- **PY-TEST-004** (should): Name test functions `test_<what>_<condition>_<expected_result>`.
  [Example](../reference/languages/python.md#py-test-004)
- **PY-TEST-005** (should): Test that code raises an exception with `pytest.raises`, passing `match` to check the message.
  [Example](../reference/languages/python.md#py-test-005)
- **PY-TEST-006** (should): Provide test data and test resources through `@pytest.fixture` functions.
  [Example](../reference/languages/python.md#py-test-006)
- **PY-TEST-007** (should): Cover input variations with `@pytest.mark.parametrize`.
  [Example](../reference/languages/python.md#py-test-007)
- **PY-TEST-008** (should): Mock external services, files and databases with the `mocker` fixture of `pytest-mock`.
  [Example](../reference/languages/python.md#py-test-008)
- **PY-TEST-009** (should): Measure coverage with `pytest-cov`, reporting missing lines with `--cov-report=term-missing`.
- **PY-TEST-010** (should): Make the test run fail below the coverage threshold with `--cov-fail-under`.
- **PY-TEST-011** (should): Configure pytest in `[tool.pytest.ini_options]` in `pyproject.toml`.
  [Example](../reference/languages/python.md#py-test-011)
- **PY-TEST-012** (should): Pass `--strict-markers` in the pytest `addopts`.
- **PY-TEST-013** (should): Write property-based tests with Hypothesis.
  [Example](../reference/languages/python.md#py-test-013)
- **PY-TEST-014** (should): Tag integration tests with `@pytest.mark.integration` so they can be selected or excluded with `-m`.
  [Example](../reference/languages/python.md#py-test-014)
- **PY-TEST-015** (should): Skip a test whose required configuration is missing with `@pytest.mark.skipif` and a `reason`.
- **PY-TEST-016** (should): Clean up after a test in its fixture, after the `yield`.
  [Example](../reference/languages/python.md#py-test-016)
- **PY-TEST-017** (should): Run async test functions under `@pytest.mark.asyncio`.
  [Example](../reference/languages/python.md#py-test-017)
- **PY-TEST-018** (should): Create temporary files in tests under the `tmp_path` fixture.
  [Example](../reference/languages/python.md#py-test-018)
- **PY-TEST-019** (should): Set environment variables in tests with `monkeypatch.setenv`.
  [Example](../reference/languages/python.md#py-test-019)

## Dependencies

- **PY-DEP-001** (should): Group imports in this order: standard library, third-party, local.
  [Example](../reference/languages/python.md#py-dep-001)

## Documentation

- **PY-DOC-001** (should): Give every public module, class and function a docstring (PEP 257).
  [Example](../reference/languages/python.md#py-doc-001)
- **PY-DOC-002** (should): Write Google-style docstrings with `Args:`, `Returns:` and `Raises:` sections.
  [Example](../reference/languages/python.md#py-doc-002)
- **PY-DOC-003** (should): Add an `Examples:` section to a docstring only for complex functions.

## Security

- **PY-SEC-001** (must): Resolve file paths with `Path.resolve()` before using them.
  [Example](../reference/languages/python.md#py-sec-001)
- **PY-SEC-002** (must): Run subprocesses with the arguments as a list and `shell=False`; never pass `shell=True`.
  [Example](../reference/languages/python.md#py-sec-002)
- **PY-SEC-003** (must): Never call `os.system()`; use `subprocess.run()` with a list of arguments.
