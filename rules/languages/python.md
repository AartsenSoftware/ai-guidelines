---
id: PY
dimension: language
title: Python
globs: ["**/*.py", "**/*.pyi"]
detect:
  files: ["pyproject.toml", "requirements*.txt", "setup.py", "setup.cfg", "Pipfile", "**/*.py"]
---

# Python

## Tooling and formatting

- **PY-TOOL-001** (must): Format and lint with Ruff, unless `pyproject.toml` configures other tools.
- **PY-TOOL-002** (should): Keep tool configuration in `pyproject.toml` instead of separate files.
- **PY-TOOL-003** (must): Use only syntax and library features available in the Python version declared in `requires-python`.

## Naming

- **PY-NAME-001** (should): Name functions, variables and modules in `snake_case`, classes in `PascalCase` and constants in `UPPER_SNAKE_CASE`.
- **PY-NAME-002** (should): Prefix names that are internal to a module or class with one underscore.

## Structure and idioms

- **PY-STRUCT-001** (should): Handle file-system paths with `pathlib.Path` instead of string operations and `os.path`.
- **PY-STRUCT-002** (should): Format text with f-strings, except in logging calls, which take the values as arguments.
- **PY-STRUCT-003** (must): Never use a mutable value such as a list or dict as a default argument; default to `None` and create the value inside the function.
  [Example](../reference/languages/python.md#py-struct-003)
- **PY-STRUCT-004** (should): Manage files, locks and connections with a `with` statement.
- **PY-STRUCT-005** (should): Keep modules free of side effects at import time; put script entry code under `if __name__ == "__main__":`.

## Types

- **PY-TYPE-001** (must): Annotate the parameters and the return type of every public function and method.
- **PY-TYPE-002** (should): Write generics and unions in their built-in form, such as `list[str]` and `str | None`.
- **PY-TYPE-003** (should): Avoid `Any`; where it cannot be avoided, confine it to the boundary and narrow it immediately.
- **PY-TYPE-004** (should): Model structured data with a `dataclass` or a typed model instead of bare dicts and tuples.

## Error handling

- **PY-ERR-001** (must): Catch the most specific exception type the handler can deal with; never use a bare `except:`.
  [Example](../reference/languages/python.md#py-err-001)
- **PY-ERR-002** (must): Never swallow an exception silently: handle it, log it or re-raise it.
- **PY-ERR-003** (should): Chain with `raise ... from err` when translating one exception into another.
- **PY-ERR-004** (should): Raise a built-in or project-defined exception class, never a plain `Exception`.

## Testing

- **PY-TEST-001** (should): Write tests with pytest, unless the project already uses another framework.
- **PY-TEST-002** (should): Share setup through fixtures and cover input variations with `pytest.mark.parametrize`.

## Dependencies

- **PY-DEP-001** (must): Declare dependencies in `pyproject.toml` and commit the lockfile of the project's package manager.
- **PY-DEP-002** (must): Install packages into a virtual environment, never into the system interpreter.
- **PY-DEP-003** (should): Put imports at the top of the module, grouped as standard library, third party and local, without wildcard imports.

## Documentation

- **PY-DOC-001** (should): Give every public module, class and function a docstring that starts with a one-sentence summary.
- **PY-DOC-002** (should): Leave types out of docstrings; the annotations carry them.

## Security

- **PY-SEC-001** (must): Never pass untrusted input to `eval`, `exec`, `pickle.loads` or `yaml.load`; use `ast.literal_eval`, JSON or `yaml.safe_load`. This applies BASE-SEC-004.
- **PY-SEC-002** (must): Run external commands through `subprocess` with an argument list, never with `shell=True` and interpolated input. This applies BASE-SEC-005.
- **PY-SEC-003** (must): Generate tokens and passwords with the `secrets` module, not with `random`.

## Performance

- **PY-PERF-001** (should): Stream large sequences with generators, and build large strings with `str.join`, instead of materialising intermediate lists.

## Concurrency

- **PY-CONC-001** (must): Never call blocking I/O from `async` code; use an async library or `asyncio.to_thread`.
- **PY-CONC-002** (should): Await every task you create, through `asyncio.TaskGroup` or `asyncio.gather`.
