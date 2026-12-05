# Bash reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## SH-TOOL-004

```bash
shell=bash
# disable=SC2034  # Document why disabling
```

## SH-TOOL-005

```bash
# shellcheck disable=SC2086  # Word splitting intentional here
var=$input
```

## SH-STRUCT-001

```bash
readonly MAX_RETRIES=3
readonly CONFIG_DIR="/etc/myapp"

process_file() {
    local file_path="$1"
    local output_file="$2"

    message="Hello, $name"
    output="$(date +%Y-%m-%d)"
    pattern='[0-9]+'

    files=("file1.txt" "file with spaces.txt")
    for file in "${files[@]}"; do
        echo "$file"
    done
}
```

## SH-STRUCT-007

```bash
if [[ -f "$file" ]]; then echo "exists"; fi
if [[ "$string" == "value" ]]; then echo "match"; fi
if [[ "$filename" == *.txt ]]; then echo "text"; fi
if (( count > 10 )); then echo "big"; fi
```

## SH-STRUCT-011

```bash
#!/usr/bin/env bash
set -euo pipefail
# Script description and usage

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly CONFIG_FILE="${SCRIPT_DIR}/config.conf"
readonly MAX_RETRIES=3
readonly TIMEOUT=30

VERBOSE=false
DRY_RUN=false

log_info() { echo "[INFO] $*"; }
log_error() { echo "[ERROR] $*" >&2; }

process_data() {
    local input="$1"
    # Implementation
}

main() {
    # Parse arguments, validate inputs, execute logic
}

main "$@"
```

## SH-STRUCT-014

```bash
output_dir="${OUTPUT_DIR:-/tmp/output}"
name="${filename%.txt}"
extension="${filename##*.}"
upper="${string^^}"
lower="${string,,}"
```

## SH-STRUCT-017

```bash
files=("file1" "file2")
for file in "${files[@]}"; do echo "$file"; done
declare -A config
config[host]="localhost"
config[port]="8080"
```

## SH-STRUCT-018

```bash
VERBOSE=false
OUTPUT_DIR="./output"

while [[ $# -gt 0 ]]; do
    case $1 in
        -v|--verbose) VERBOSE=true; shift ;;
        -o|--output) OUTPUT_DIR="$2"; shift 2 ;;
        -h|--help) echo "Usage: $0 [-v] [-o DIR]"; exit 0 ;;
        *) echo "Unknown: $1" >&2; exit 1 ;;
    esac
done

[[ ! -d "$OUTPUT_DIR" ]] && { echo "Error: Output dir missing" >&2; exit 1; }
```

## SH-STRUCT-019

```bash
# WRONG: Fails when $1 equals default
profile="${DEFAULT_PROFILE:-default}"
if [[ "${profile}" == "default" ]] && [[ -n "$1" ]]; then
    profile="$1"  # BUG: Ambiguous logic
fi
```

```bash
# CORRECT: Explicit state tracking
profile_set=false
if [[ $# -gt 0 ]] && [[ "${profile_set}" == "false" ]]; then
    profile="$1"
    profile_set=true
fi
```

## SH-STRUCT-021

```bash
# Before
handle_command() {
    if [[ "$cmd" == "start" ]]; then
        systemctl start myservice
    elif [[ "$cmd" == "stop" ]]; then
        systemctl stop myservice
    elif [[ "$cmd" == "restart" ]]; then
        systemctl restart myservice
    # ... many more
    fi
}

# After: Case + dispatch
cmd_start() { systemctl start myservice; }
cmd_stop() { systemctl stop myservice; }
cmd_restart() { systemctl restart myservice; }

handle_command() {
    case "$cmd" in
        start|stop|restart|status)
            "cmd_${cmd}"
            ;;
        *)
            error "Unknown command: $cmd"
            ;;
    esac
}
```

## SH-STRUCT-022

```bash
#!/usr/bin/env bash
IS_SOURCED=false
if [[ -n "${BASH_SOURCE:-}" && "${BASH_SOURCE[0]}" != "${0}" ]]; then
    IS_SOURCED=true  # Bash
elif [[ -n "${ZSH_VERSION:-}" && "${(%):-%x}" != "${0}" ]]; then
    IS_SOURCED=true  # Zsh
fi
```

## SH-STRUCT-024

```bash
if [[ -n "${BASH_SOURCE:-}" ]]; then
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
elif [[ -n "${ZSH_VERSION:-}" ]]; then
    SCRIPT_DIR="$(cd "$(dirname "${(%):-%x}")" && pwd)"
fi
```

## SH-ERR-002

```bash
log_error() { echo "[ERROR] $*" >&2; }

cleanup() {
    [[ -d "$TEMP_DIR" ]] && rm -rf "$TEMP_DIR"
}
trap cleanup EXIT INT TERM

if ! command -v jq &> /dev/null; then
    log_error "jq not installed. Install: brew install jq"
    exit 1
fi
```

## SH-ERR-006

```bash
# CORRECT: Only enable when executed
if [[ "${IS_SOURCED}" == "false" ]]; then
    set -euo pipefail
fi
```

```bash
# WRONG: Dangerous in sourced mode
set -euo pipefail

# WRONG: Still sets in parent shell
[[ "${BASH_SOURCE[0]}" == "${0}" ]] && set -euo pipefail
```

## SH-ERR-008

```bash
# CORRECT: Safe in both modes
error() {
    echo "ERROR: $*" >&2
    if [[ "${IS_SOURCED}" == "true" ]]; then
        return 1  # Safe for sourced
    else
        exit 1    # Proper exit for executed
    fi
}
```

```bash
# WRONG: Closes terminal when sourced
error() {
    echo "ERROR: $*" >&2
    exit 1
}
```

Complete sourceable script:

```bash
#!/usr/bin/env bash
# Description: Configure AWS SSO session
# Usage: ./aws-sso.sh [profile] OR source aws-sso.sh [profile]

IS_SOURCED=false
if [[ -n "${BASH_SOURCE:-}" && "${BASH_SOURCE[0]}" != "${0}" ]]; then
    IS_SOURCED=true
elif [[ -n "${ZSH_VERSION:-}" && "${(%):-%x}" != "${0}" ]]; then
    IS_SOURCED=true
fi

[[ "${IS_SOURCED}" == "false" ]] && set -euo pipefail

error() {
    echo "ERROR: $*" >&2
    [[ "${IS_SOURCED}" == "true" ]] && return 1 || exit 1
}

validate_profile() {
    [[ -n "$1" ]] || error "Profile required"
    aws configure list-profiles | grep -q "^$1$" || error "Profile '$1' not found"
}

main() {
    local profile="${1:-${AWS_PROFILE:-default}}"
    validate_profile "${profile}"
    aws sso login --profile "${profile}" || error "SSO login failed"
    export AWS_PROFILE="${profile}"
    echo "AWS_PROFILE=${profile}"
}

main "$@"
```

| Feature | Executed | Sourced |
|---------|----------|---------|
| Runs in | Subprocess | Current shell |
| `set -e` closes | Subprocess | Parent shell (BAD) |
| `exit` closes | Subprocess | Parent shell (BAD) |
| `return` returns | Function | Function |
| Exported vars | Not visible | Visible |

## SH-TEST-001

```
project/
├── script.sh
├── lib/
│   └── utils.sh
├── tests/
│   ├── test_script.bats
│   ├── test_utils.bats
│   ├── test_helper.bash     # Shared helpers
│   └── fixtures/            # Test data
└── .bats-version
```

```bash
#!/usr/bin/env bats
load 'test_helper/bats-support/load'
load 'test_helper/bats-assert/load'

setup() {
    TEST_TEMP_DIR="$(mktemp -d)"
    export TEST_TEMP_DIR
    source "${BATS_TEST_DIRNAME}/../script.sh"
}

teardown() {
    [[ -d "$TEST_TEMP_DIR" ]] && rm -rf "$TEST_TEMP_DIR"
}

@test "function returns expected output" {
    run my_function "test"
    assert_success
    assert_output "expected output"
}

@test "function handles empty input" {
    run my_function ""
    assert_failure
    assert_output --partial "Error: empty input"
}
```

## SH-TEST-007

```bash
setup_file() {
    export TEST_DB_DIR="$(mktemp -d)"
    ./scripts/init-test-db.sh "$TEST_DB_DIR"
}

teardown_file() {
    [[ -d "$TEST_DB_DIR" ]] && rm -rf "$TEST_DB_DIR"
}

setup() {
    ./scripts/reset-db.sh "$TEST_DB_DIR"
}

teardown() {
    rm -f "$TEST_TEMP_DIR"/*.tmp
}
```

## SH-TEST-009

```bash
@test "script succeeds with valid input" {
    run ./script.sh valid.txt
    assert_success
}

@test "script fails with missing file" {
    run ./script.sh nonexistent.txt
    assert_failure
}

@test "script exits with code 2 for invalid option" {
    run ./script.sh --invalid
    assert_equal "$status" 2
}
```

## SH-TEST-010

```bash
@test "output matches exact string" {
    run echo "Hello"
    assert_output "Hello"
}

@test "output contains substring" {
    run ./script.sh
    assert_output --partial "Processing"
}

@test "output matches regex" {
    run date
    assert_output --regexp "[0-9]{4}"
}
```

## SH-TEST-011

```bash
load 'test_helper/bats-file/load'

@test "script creates output file" {
    run ./script.sh --output "$TEST_TEMP_DIR/out.txt"
    assert_success
    assert_file_exists "$TEST_TEMP_DIR/out.txt"
    assert_file_contains "$TEST_TEMP_DIR/out.txt" "expected"
}
```

## SH-TEST-012

```bash
@test "validates multiple email formats" {
    local -a emails=("user@example.com" "user.name@example.co.uk" "user+tag@example.com")
    for email in "${emails[@]}"; do
        run validate_email "$email"
        assert_success "Failed for: $email"
    done
}
```

## SH-TEST-013

```bash
@test "script handles git failure" {
    function git() {
        echo "fatal: not a git repository" >&2
        return 128
    }
    export -f git

    run ./script.sh deploy
    assert_failure
    assert_output --partial "not a git repository"
}
```

## SH-TEST-014

```bash
@test "processes input file correctly" {
    local fixture="${BATS_TEST_DIRNAME}/fixtures"
    local out="$TEST_TEMP_DIR/output.txt"

    run ./script.sh process "$fixture/input.txt" "$out"
    assert_success
    run diff "$fixture/expected.txt" "$out"
    assert_success
}
```

## SH-TEST-015

```bash
@test "Linux-only test" {
    [[ "$OSTYPE" != "linux-gnu"* ]] && skip "Linux only"
    run ./linux-script.sh
    assert_success
}

@test "requires jq" {
    command -v jq &>/dev/null || skip "jq required"
    run ./process.sh
    assert_success
}
```

## SH-TEST-018

```yaml
name: Shell Tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sudo apt-get install -y bats shellcheck
      - run: shellcheck *.sh
      - run: bats --recursive --timing tests/
```

## SH-TEST-019

```bash
#!/bin/sh
. ./shunit2

setUp() {
    TEST_DIR="$(mktemp -d)"
}

tearDown() {
    rm -rf "$TEST_DIR"
}

testValidInput() {
    result=$(my_function "valid")
    assertEquals "expected output" "$result"
}

testInvalidInput() {
    my_function "" 2>/dev/null
    assertNotEquals 0 $?
}

. shunit2
```

## SH-DOC-001

```bash
#!/usr/bin/env bash
# Description: Process input data and generate reports
# Usage: ./process-data.sh <input_dir> <output_dir>

set -euo pipefail
```

## SH-DOC-002

```bash
validate_file() {
    # Args: $1 - file path
    # Returns: 0 if valid, 1 if invalid
    local file_path="$1"

    if [[ ! -f "$file_path" ]]; then
        echo "Error: File not found: $file_path" >&2
        return 1
    fi
    if [[ ! -r "$file_path" ]]; then
        echo "Error: File not readable: $file_path" >&2
        return 1
    fi
    return 0
}
```

## SH-DOC-003

```bash
#!/usr/bin/env bash
#
# Usage:
#   ./script.sh [args]       # Execute (vars not visible to caller)
#   source script.sh [args]  # Source (vars visible in current shell)
#
# When sourced, run in each terminal session where vars are needed.
```

## SH-SEC-003

```bash
# SAFE - Properly quoted
ls -la "$user_input"

# SAFE - Array for commands
files=("file1.txt" "file with spaces.txt")
tar_cmd=(tar czf backup.tar.gz "${files[@]}")
"${tar_cmd[@]}"
```

## SH-SEC-004

```bash
if [[ -f "/etc/secrets/api_key" ]]; then
    API_KEY=$(cat /etc/secrets/api_key)
    perms=$(stat -c %a "/etc/secrets/api_key" 2>/dev/null || stat -f %Lp "/etc/secrets/api_key")
    if [[ "$perms" != "600" && "$perms" != "400" ]]; then
        log_error "Insecure permissions: /etc/secrets/api_key (should be 600 or 400)"
        exit 1
    fi
fi
```

## SH-SEC-005

```bash
temp_file=$(mktemp) || { log_error "Failed to create temp file"; exit 1; }
trap 'rm -f "$temp_file"' EXIT

temp_dir=$(mktemp -d) || { log_error "Failed to create temp dir"; exit 1; }
trap 'rm -rf "$temp_dir"' EXIT
```

## SH-PERF-003

```bash
# WRONG: Runs on every shell startup
# ~/.zshrc
source ~/scripts/aws-sso-login.sh

# CORRECT: On-demand via wrapper
# ~/.zshrc
aws-sso() { source ~/scripts/aws-sso-login.sh "$@"; }
```
