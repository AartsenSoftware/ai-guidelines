---
id: SH
dimension: language
title: Bash
globs: ["**/*.sh", "**/*.bash"]
no-additions: [TYPE, DEP, CONC]
---

# Bash

## Tooling and formatting

- **SH-TOOL-001** (should): Target Bash 4.0 or later.
- **SH-TOOL-002** (must): Start every script with the shebang `#!/usr/bin/env bash`.
- **SH-TOOL-003** (must): Run `shellcheck` on every shell script.
- **SH-TOOL-004** (should): Set `shell=bash` in a `.shellcheckrc` file.
  [Example](../reference/languages/bash.md#sh-tool-004)
- **SH-TOOL-005** (should): Disable a ShellCheck warning only with a `# shellcheck disable=SCxxxx` comment that states the reason.
  [Example](../reference/languages/bash.md#sh-tool-005)

## Naming

- **SH-NAME-001** (must): Name constants in shell scripts in `UPPER_SNAKE_CASE`.
- **SH-NAME-002** (must): Name variables and functions in shell scripts in `snake_case`.
- **SH-NAME-003** (should): Name script files in `kebab-case.sh`.

## Structure and idioms

- **SH-STRUCT-001** (must): Quote every variable expansion and command substitution: `"$var"`, `"${var}"`, `"$(command)"`.
  [Example](../reference/languages/bash.md#sh-struct-001)
- **SH-STRUCT-002** (should): Use single quotes for literal strings that need no expansion.
- **SH-STRUCT-003** (must): Expand arrays as `"${array[@]}"`.
- **SH-STRUCT-004** (must): Declare every function variable with `local`.
- **SH-STRUCT-005** (must): Declare constants with `readonly`.
- **SH-STRUCT-006** (must): Use `export` only for variables that child processes need.
- **SH-STRUCT-007** (should): Use `[[ ]]` instead of `[ ]` for conditionals.
  [Example](../reference/languages/bash.md#sh-struct-007)
- **SH-STRUCT-008** (should): Use `(( ))` for arithmetic.
- **SH-STRUCT-009** (should): Put `then` on the same line as `if`.
- **SH-STRUCT-010** (should): Use `$(command)` instead of backticks for command substitution.
- **SH-STRUCT-011** (should): Order a script as: header, `readonly` constants, global variables, logging functions, other functions, a `main` function, and a final `main "$@"`.
  [Example](../reference/languages/bash.md#sh-struct-011)
- **SH-STRUCT-012** (should): Find the script directory with `SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"`.
- **SH-STRUCT-013** (should): Detect the operating system with `$OSTYPE`, such as `[[ "$OSTYPE" == "darwin"* ]]` or `[[ "$OSTYPE" == "linux-gnu"* ]]`.
- **SH-STRUCT-014** (should): Use parameter expansion for defaults, prefixes, suffixes, substrings and case: `${var:-default}`, `${var%.suffix}`, `${var#prefix}`, `${var:0:5}`, `${var^^}`, `${var,,}`.
  [Example](../reference/languages/bash.md#sh-struct-014)
- **SH-STRUCT-015** (should): Append to an array with `array+=("new_item")`.
- **SH-STRUCT-016** (should): Get the length of an array with `${#array[@]}`.
- **SH-STRUCT-017** (should): Declare associative arrays with `declare -A`.
  [Example](../reference/languages/bash.md#sh-struct-017)
- **SH-STRUCT-018** (should): Parse options with a `while [[ $# -gt 0 ]]` loop around a `case "$1"` statement.
  [Example](../reference/languages/bash.md#sh-struct-018)
- **SH-STRUCT-019** (must): Track whether an argument was given with an explicit state flag; never compare a variable to its default value to find out.
  [Example](../reference/languages/bash.md#sh-struct-019)
- **SH-STRUCT-020** (should): Split a long script into modules under `lib/` that the main script sources.
- **SH-STRUCT-021** (should): Replace a long `if`/`elif` chain with a `case` statement that dispatches to one function per value.
  [Example](../reference/languages/bash.md#sh-struct-021)
- **SH-STRUCT-022** (must): Make every sourceable script detect whether it is sourced or executed.
  [Example](../reference/languages/bash.md#sh-struct-022)
- **SH-STRUCT-023** (should): Make sourceable scripts work in both Bash and Zsh 5.0 or later.
- **SH-STRUCT-024** (should): In a sourceable script, find the script directory with `${BASH_SOURCE[0]}` in Bash and `${(%):-%x}` in Zsh.
  [Example](../reference/languages/bash.md#sh-struct-024)
- **SH-STRUCT-025** (should): Keep each shell function to at most 50 lines.

## Error handling

- **SH-ERR-001** (must): Set `set -euo pipefail` at the top of every script that is not sourceable; for sourceable scripts this applies SH-ERR-006.
- **SH-ERR-002** (must): Clean up on exit, including temporary files, with a `trap`.
  [Example](../reference/languages/bash.md#sh-err-002)
- **SH-ERR-003** (must): Write error messages to stderr with a descriptive message.
- **SH-ERR-004** (must): Check that a required command is available with `command -v` before using it.
- **SH-ERR-005** (should): Return meaningful exit codes: `0` for success, non-zero for failure.
- **SH-ERR-006** (must): Never set `set -e` or `set -u` unconditionally in a sourceable script; enable `set -euo pipefail` only when it is executed.
  [Example](../reference/languages/bash.md#sh-err-006)
- **SH-ERR-007** (must): Use `return`, never `exit`, in functions of a sourceable script.
- **SH-ERR-008** (should): Make the error handler of a sourceable script `return 1` when sourced and `exit 1` when executed.
  [Example](../reference/languages/bash.md#sh-err-008)

## Testing

- **SH-TEST-001** (should): Write shell tests with `bats-core`.
  [Example](../reference/languages/bash.md#sh-test-001)
- **SH-TEST-002** (should): Use the `bats-support`, `bats-assert` and `bats-file` helper libraries.
- **SH-TEST-003** (should): Mirror the source structure in `tests/`, such as `lib/utils.sh` to `tests/test_utils.bats`.
- **SH-TEST-004** (should): Keep shared test helpers in `tests/test_helper.bash`.
- **SH-TEST-005** (should): Keep test data in `tests/fixtures/`.
- **SH-TEST-006** (should): Create a temporary directory with `mktemp -d` in `setup` and remove it in `teardown`.
- **SH-TEST-007** (should): Use `setup_file` and `teardown_file` for setup that all tests in a file share.
  [Example](../reference/languages/bash.md#sh-test-007)
- **SH-TEST-008** (should): Run the code under test with `run` and check the result with `bats-assert` assertions.
- **SH-TEST-009** (should): Verify exit codes with `assert_success`, `assert_failure` or `assert_equal "$status" N`.
  [Example](../reference/languages/bash.md#sh-test-009)
- **SH-TEST-010** (should): Validate output format with `assert_output`, using `--partial` or `--regexp` where needed.
  [Example](../reference/languages/bash.md#sh-test-010)
- **SH-TEST-011** (should): Test file operations with `bats-file` assertions such as `assert_file_exists`.
  [Example](../reference/languages/bash.md#sh-test-011)
- **SH-TEST-012** (should): Test several inputs in one test by looping over an array and naming the input in each assertion message.
  [Example](../reference/languages/bash.md#sh-test-012)
- **SH-TEST-013** (should): Mock an external command with a shell function exported with `export -f`.
  [Example](../reference/languages/bash.md#sh-test-013)
- **SH-TEST-014** (should): Compare output files with expected files in `fixtures/` using `diff`.
  [Example](../reference/languages/bash.md#sh-test-014)
- **SH-TEST-015** (should): Use `skip` in tests that need a specific operating system or tool.
  [Example](../reference/languages/bash.md#sh-test-015)
- **SH-TEST-016** (should): Name each test `<area>: <behaviour>`, such as `"input validation: rejects empty string"`.
- **SH-TEST-017** (should): Measure coverage with `kcov coverage/ bats tests/`.
- **SH-TEST-018** (should): Run `shellcheck` and `bats` in CI on every push and pull request.
  [Example](../reference/languages/bash.md#sh-test-018)
- **SH-TEST-019** (should): Use `shunit2` for POSIX `sh` scripts.
  [Example](../reference/languages/bash.md#sh-test-019)
- **SH-TEST-020** (should): Test a sourceable script both executed and sourced, with a valid and an invalid argument.
- **SH-TEST-021** (should): Check that `source script.sh bad-arg; echo "Still here"` prints, so a sourced failure leaves the shell open.

## Documentation

- **SH-DOC-001** (must): Start every script with a comment block that gives its description and usage.
  [Example](../reference/languages/bash.md#sh-doc-001)
- **SH-DOC-002** (should): Document each function's description, parameters and return values.
  [Example](../reference/languages/bash.md#sh-doc-002)
- **SH-DOC-003** (should): Describe in the usage documentation of a sourceable script how it behaves when sourced and when executed.
  [Example](../reference/languages/bash.md#sh-doc-003)
- **SH-DOC-004** (should): Document that variables set by a sourced script persist only in the current shell.

## Security

- **SH-SEC-001** (must): Never use `eval`.
- **SH-SEC-002** (must): Never pass unquoted user input to a command.
- **SH-SEC-003** (should): Build complex commands in arrays.
  [Example](../reference/languages/bash.md#sh-sec-003)
- **SH-SEC-004** (should): Check that a secret file has permissions `600` or `400` before using it.
  [Example](../reference/languages/bash.md#sh-sec-004)
- **SH-SEC-005** (should): Create temporary files and directories with `mktemp`.
  [Example](../reference/languages/bash.md#sh-sec-005)

## Performance

- **SH-PERF-001** (should): Use parameter expansion instead of pipes through external commands, such as `${#string}` instead of `$(echo "$string" | wc -c)`.
- **SH-PERF-002** (should): Use `[[ ]]` pattern matching instead of `grep` to test a string.
- **SH-PERF-003** (must): Never source heavy scripts in `.bashrc` or `.zshrc`; define a wrapper function that sources them on demand.
  [Example](../reference/languages/bash.md#sh-perf-003)
