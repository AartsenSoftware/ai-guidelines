#!/usr/bin/env bash
# AI Guidelines installer.
#
# Run from the root of a project:
#
#   install.sh [install] [--version X.Y.Z] [--from PATH] [--agents LIST]
#       Install or update the guidelines. Downloads the release unless --from
#       names a release directory or archive on disk.
#
#   bash .ai-guidelines/ai-guidelines.sh apply
#       Re-apply .ai-guidelines/config.yml after editing it. Works offline.
#
# Exit codes: 0 done, 1 failure, 2 invalid configuration or override.
#
# install.ps1 is the same installer for PowerShell. The two must behave
# identically; the test suite compares their results.
#
# Documentation: https://aartsensoftware.github.io/ai-guidelines/

set -euo pipefail

REPO_SLUG="AartsenSoftware/ai-guidelines"
TARGET=".ai-guidelines"
CONFIG="$TARGET/config.yml"
START_MARK="<!-- ai-guidelines:start -->"
END_MARK="<!-- ai-guidelines:end -->"
TAB=$'\t'
CR=$'\r'

WORK=""
SRC=""          # directory holding VERSION, router.md and the .tsv tables
CONF_LANGUAGES=""
CONF_FRAMEWORKS=""
CONF_AGENTS=""
SELECTED=""     # ids of the rule files this project uses, in router order

note() { printf 'ai-guidelines: %s\n' "$*" >&2; }
die() { note "$*"; exit 1; }
invalid() { note "$*"; exit 2; }

cleanup() { if [ -n "$WORK" ] && [ -d "$WORK" ]; then rm -rf "$WORK"; fi; }
trap cleanup EXIT

usage() {
  cat <<'USAGE'
AI Guidelines installer. Run from the root of a project.

  install.sh [install] [--version X.Y.Z] [--from PATH] [--agents LIST]
      Install or update the guidelines. Downloads the release unless --from
      names a release directory or archive on disk.

  bash .ai-guidelines/ai-guidelines.sh apply
      Re-apply .ai-guidelines/config.yml after editing it. Works offline.

Exit codes: 0 done, 1 failure, 2 invalid configuration or override.
Documentation: https://aartsensoftware.github.io/ai-guidelines/
USAGE
}

# Starting a program is slow in Git Bash on Windows, so the helpers below use Bash itself where
# they can, and checksums are computed for many files at once.

sha256() { # prints "<checksum> <file>" for every file given
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -- "$@"
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 -- "$@"
  else
    die "neither sha256sum nor shasum is available"
  fi
}

trim() { # prints $1 without the white space around it
  local value="$1"
  value="${value#"${value%%[![:space:]]*}"}"
  printf '%s' "${value%"${value##*[![:space:]]}"}"
}

# --- release payload ---------------------------------------------------------

unpack() { # $1 = archive; prints the payload directory
  # The archive goes in through standard input: GNU tar reads the colon of C:/... as a host name.
  tar -xzf - -C "$WORK" < "$1" || die "could not unpack $1"
  printf '%s' "$WORK/ai-guidelines"
}

verify() { # $1 = archive, $2 = checksum file
  local expected actual
  expected="$(cut -d' ' -f1 < "$2")"
  actual="$(sha256 "$1")"
  # sha256sum puts a backslash in front of the checksum when the file name has one.
  actual="${actual%% *}"
  actual="${actual#\\}"
  [ -n "$actual" ] || die "could not compute the checksum of $1"
  if [ "$expected" != "$actual" ]; then
    die "checksum mismatch for $1: expected $expected, got $actual"
  fi
}

locate_payload() { # $1 = --from value or "", $2 = version or "latest"; sets SRC
  local from="$1" version="$2" base
  WORK="$(mktemp -d)"
  if [ -n "$from" ]; then
    if [ -d "$from" ]; then
      SRC="$from"
    elif [ -f "$from" ]; then
      if [ -f "$from.sha256" ]; then verify "$from" "$from.sha256"; fi
      SRC="$(unpack "$from")"
    else
      die "--from $from: no such file or directory"
    fi
  else
    command -v curl >/dev/null 2>&1 || die "curl is needed to download a release; or pass --from PATH"
    if [ "$version" = "latest" ]; then
      base="https://github.com/$REPO_SLUG/releases/latest/download"
    else
      base="https://github.com/$REPO_SLUG/releases/download/v$version"
    fi
    note "downloading $base/ai-guidelines.tar.gz"
    curl -fsSL -o "$WORK/ai-guidelines.tar.gz" "$base/ai-guidelines.tar.gz" \
      || die "could not download the release ($version)"
    curl -fsSL -o "$WORK/ai-guidelines.tar.gz.sha256" "$base/ai-guidelines.tar.gz.sha256" \
      || die "could not download the release checksum ($version)"
    verify "$WORK/ai-guidelines.tar.gz" "$WORK/ai-guidelines.tar.gz.sha256"
    SRC="$(unpack "$WORK/ai-guidelines.tar.gz")"
  fi
  check_source
}

check_source() {
  local name
  for name in VERSION COMMIT router.md files.tsv detect.tsv rules.tsv; do
    [ -f "$SRC/$name" ] || die "$SRC is not a release of the guidelines: $name is missing"
  done
}

file_field() { # $1 = file id, $2 = column number in files.tsv
  local id dimension path condition extends
  while IFS="$TAB" read -r id dimension path condition extends || [ -n "$id" ]; do
    if [ "$id" = "$1" ]; then
      case "$2" in
        1) printf '%s\n' "$id" ;;
        2) printf '%s\n' "$dimension" ;;
        3) printf '%s\n' "$path" ;;
        4) printf '%s\n' "$condition" ;;
        5) printf '%s\n' "$extends" ;;
      esac
      return
    fi
  done < "$SRC/files.tsv"
}

read_version() { # sets VERSION_TEXT to the first line of $SRC/VERSION
  IFS= read -r VERSION_TEXT < "$SRC/VERSION" || true
}

# --- detection ---------------------------------------------------------------

project_find() { # remaining arguments: a find expression
  find . \( -name .git -o -name node_modules -o -name .venv -o -name venv -o -name __pycache__ \
    -o -name vendor -o -name dist -o -name build -o -name "$TARGET" \) -prune -o -type f "$@"
}

detect() { # prints the ids of the languages and frameworks found in the project
  local id kind pattern regex file
  while IFS="$TAB" read -r id kind pattern regex; do
    case "$kind" in
      name)
        if [ -n "$(project_find -name "$pattern" -print -quit)" ]; then printf '%s\n' "$id"; fi ;;
      path)
        if [ -n "$(project_find -path "./$pattern" -print -quit)" ]; then printf '%s\n' "$id"; fi ;;
      contains-name | contains-path)
        if [ "$kind" = contains-name ]; then
          set -- -name "$pattern"
        else
          set -- -path "./$pattern"
        fi
        file="$(project_find "$@" -exec grep -E -i -l -- "$regex" {} + 2>/dev/null || true)"
        if [ -n "$file" ]; then printf '%s\n' "$id"; fi ;;
    esac
  done < "$SRC/detect.tsv" | LC_ALL=C sort -u
}

# --- configuration -----------------------------------------------------------

parse_list() { # "[A, B]" -> "A B"; fails on anything else
  local value="$1"
  case "$value" in "["*"]") ;; *) return 1 ;; esac
  value="${value#\[}"
  value="${value%\]}"
  value="${value//,/ }"
  while [[ "$value" == *"  "* ]]; do value="${value//  / }"; done
  trim "$value"
}

unquote() {
  local value="$1"
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  case "$value" in
    \"*\") value="${value#\"}"; value="${value%\"}" ;;
    \'*\') value="${value#\'}"; value="${value%\'}" ;;
  esac
  printf '%s' "${value//$TAB/ }"
}

flush_override() { # appends the override being read, if any, to the overrides table
  if [ "$o_open" = yes ]; then
    printf '%s\t%s\t%s\t%s\t%s\n' "$o_line" "${o_rule:--}" "${o_action:--}" "${o_with:--}" "${o_reason:--}" \
      >> "$WORK/overrides.tsv"
  fi
  o_open=no; o_rule=""; o_action=""; o_with=""; o_reason=""
}

read_config() { # fills CONF_* and $WORK/overrides.tsv from config.yml
  local line number=0 in_overrides=no key value bare
  local top='^([a-z]+):[[:space:]]*(.*)$'
  local item='^[[:space:]][[:space:]]-[[:space:]]rule:[[:space:]]*(.*)$'
  local field='^[[:space:]][[:space:]][[:space:]][[:space:]](action|with|reason):[[:space:]]*(.*)$'
  o_open=no; o_line=0; o_rule=""; o_action=""; o_with=""; o_reason=""
  : > "$WORK/overrides.tsv"

  while IFS= read -r line || [ -n "$line" ]; do
    number=$((number + 1))
    # An editor on Windows may have put a byte order mark in front of the first line.
    if [ "$number" = 1 ]; then line="${line#$'\xef\xbb\xbf'}"; fi
    line="${line%$'\r'}"
    bare="${line#"${line%%[![:space:]]*}"}"
    case "$bare" in "" | "#"*) continue ;; esac

    if [[ "$line" =~ $item ]]; then
      [ "$in_overrides" = yes ] || invalid "$CONFIG line $number: an override outside the overrides list"
      flush_override
      o_open=yes; o_line="$number"; o_rule="$(unquote "${BASH_REMATCH[1]}")"
    elif [[ "$line" =~ $field ]]; then
      [ "$o_open" = yes ] || invalid "$CONFIG line $number: '${BASH_REMATCH[1]}' does not belong to an override"
      key="${BASH_REMATCH[1]}"; value="$(unquote "${BASH_REMATCH[2]}")"
      case "$key" in
        action) o_action="$value" ;;
        with) o_with="$value" ;;
        reason) o_reason="$value" ;;
      esac
    elif [[ "$line" =~ $top ]]; then
      flush_override
      in_overrides=no
      key="${BASH_REMATCH[1]}"; value="$(trim "${BASH_REMATCH[2]}")"
      case "$key" in
        languages) CONF_LANGUAGES="$(parse_list "$value")" || invalid "$CONFIG line $number: write languages as a list, such as [PY, JS]" ;;
        frameworks) CONF_FRAMEWORKS="$(parse_list "$value")" || invalid "$CONFIG line $number: write frameworks as a list, such as [PY-FASTAPI]" ;;
        agents) CONF_AGENTS="$(parse_list "$value")" || invalid "$CONFIG line $number: write agents as a list, such as [claude]" ;;
        overrides)
          case "$value" in
            "") in_overrides=yes ;;
            "[]") ;;
            *) invalid "$CONFIG line $number: write overrides as a list of items, or as []" ;;
          esac ;;
        *) invalid "$CONFIG line $number: unknown setting '$key'" ;;
      esac
    else
      invalid "$CONFIG line $number: not understood: $(trim "$line")"
    fi
  done < "$CONFIG"
  flush_override
}

write_config() { # first installation only
  mkdir -p "$TARGET"
  {
    printf '# AI Guidelines configuration.\n'
    printf '# After editing this file, apply it:\n'
    printf '#   bash .ai-guidelines/ai-guidelines.sh apply\n'
    printf '#   PowerShell: .ai-guidelines/ai-guidelines.ps1 apply\n'
    printf '# Documentation: https://aartsensoftware.github.io/ai-guidelines/\n\n'
    printf 'languages: [%s]\n' "${CONF_LANGUAGES// /, }"
    printf 'frameworks: [%s]\n' "${CONF_FRAMEWORKS// /, }"
    printf 'agents: [%s]\n\n' "${CONF_AGENTS// /, }"
    printf '# Overrides waive or replace a rule for this project. Each needs a reason.\n'
    printf '# Locked rules cannot be overridden. Write every value on one line.\n'
    printf '#\n'
    printf '# overrides:\n'
    printf '#   - rule: PY-TOOL-001\n'
    printf '#     action: replace\n'
    printf '#     with: Lint the code with Flake8.\n'
    printf '#     reason: The code base predates Ruff.\n'
    printf '#   - rule: PY-DOC-001\n'
    printf '#     action: waive\n'
    printf '#     reason: Generated code that is documented at its source.\n'
    printf 'overrides: []\n'
  } > "$CONFIG"
}

select_files() { # sets SELECTED from the configuration, adding what the choices build on
  local wanted id dimension parents parent changed=yes missing=""
  wanted=" $CONF_LANGUAGES $CONF_FRAMEWORKS "
  for id in $CONF_LANGUAGES; do
    [ "$(file_field "$id" 2)" = language ] || missing="$missing language:$id"
  done
  for id in $CONF_FRAMEWORKS; do
    [ "$(file_field "$id" 2)" = framework ] || missing="$missing framework:$id"
  done
  if [ -n "$missing" ]; then
    read_version
    invalid "$CONFIG names rule files that version $VERSION_TEXT does not have:$missing"
  fi
  while [ "$changed" = yes ]; do
    changed=no
    for id in $wanted; do
      parents="$(file_field "$id" 5)"
      parents="${parents//,/ }"
      for parent in $parents; do
        [ "$parent" = "-" ] && continue
        case "$wanted" in *" $parent "*) ;; *) wanted="$wanted$parent "; changed=yes ;; esac
      done
    done
  done
  SELECTED=""
  while IFS="$TAB" read -r id dimension _; do
    if [ "$dimension" = base ]; then
      SELECTED="$SELECTED $id"
    else
      case "$wanted" in *" $id "*) SELECTED="$SELECTED $id" ;; esac
    fi
  done < "$SRC/files.tsv"
}

validate_agents() {
  local agent
  for agent in $CONF_AGENTS; do
    case "$agent" in
      claude) ;;
      *) invalid "$CONFIG: unknown agent '$agent'; this version supports: claude" ;;
    esac
  done
}

validate_overrides() {
  local line rule action with reason found locked problems=0 seen=" " r_id r_locked
  read_version
  while IFS="$TAB" read -r line rule action with reason; do
    found=""
    while IFS="$TAB" read -r r_id _ r_locked _ || [ -n "$r_id" ]; do
      if [ "$r_id" = "$rule" ]; then found="$r_locked"; break; fi
    done < "$SRC/rules.tsv"
    locked="$found"
    if [ "$rule" = "-" ]; then
      note "$CONFIG line $line: the override names no rule"; problems=$((problems + 1)); continue
    fi
    if [ -z "$found" ]; then
      note "$CONFIG line $line: override of $rule refused: version $VERSION_TEXT has no such rule"
      problems=$((problems + 1)); continue
    fi
    if [ "$locked" = yes ]; then
      note "$CONFIG line $line: override of $rule refused: the rule is locked and cannot be overridden"
      problems=$((problems + 1)); continue
    fi
    case "$seen" in *" $rule "*)
      note "$CONFIG line $line: $rule is overridden twice"; problems=$((problems + 1)) ;;
    esac
    seen="$seen$rule "
    if [ "$reason" = "-" ]; then
      note "$CONFIG line $line: override of $rule refused: it gives no reason"; problems=$((problems + 1))
    fi
    case "$action" in
      waive)
        if [ "$with" != "-" ]; then
          note "$CONFIG line $line: override of $rule: 'with' is only for action replace"; problems=$((problems + 1))
        fi ;;
      replace)
        if [ "$with" = "-" ]; then
          note "$CONFIG line $line: override of $rule: action replace needs 'with'"; problems=$((problems + 1))
        fi ;;
      *)
        note "$CONFIG line $line: override of $rule: action must be waive or replace"; problems=$((problems + 1)) ;;
    esac
  done < "$WORK/overrides.tsv"
  if [ "$problems" -gt 0 ]; then
    invalid "$problems problem(s) in the overrides; nothing was changed"
  fi
}

# --- writing into the project ------------------------------------------------

copy_release() { # copies the selected rule files and the release tables into the project
  local id path folder i
  local -a paths=() folders=("$TARGET/rules" "$TARGET/release")
  [ -f "$SRC/ai-guidelines.sh" ] || die "$SRC is not a release of the guidelines: ai-guidelines.sh is missing"
  rm -rf "$TARGET/rules" "$TARGET/release"
  for id in $SELECTED; do
    path="$(file_field "$id" 3)"
    case "$path" in */*) folder="${path%/*}" ;; *) folder="." ;; esac
    paths[${#paths[@]}]="$path"
    folders[${#folders[@]}]="$TARGET/rules/$folder"
    if [ -f "$SRC/rules/reference/$path" ]; then folders[${#folders[@]}]="$TARGET/rules/reference/$folder"; fi
  done
  mkdir -p "${folders[@]}"
  i=0
  while [ "$i" -lt "${#paths[@]}" ]; do
    path="${paths[$i]}"
    cp "$SRC/rules/$path" "$TARGET/rules/$path"
    if [ -f "$SRC/rules/reference/$path" ]; then
      cp "$SRC/rules/reference/$path" "$TARGET/rules/reference/$path"
    fi
    i=$((i + 1))
  done
  if [ -f "$SRC/rules/NOTICE" ]; then cp "$SRC/rules/NOTICE" "$TARGET/rules/NOTICE"; fi
  cp "$SRC/VERSION" "$SRC/COMMIT" "$SRC/router.md" "$SRC/files.tsv" "$SRC/detect.tsv" "$SRC/rules.tsv" "$TARGET/release/"
  # The script goes in by renaming: Bash may be reading this very file, and would carry on
  # at the same position in a file that was overwritten in place.
  cp "$SRC/ai-guidelines.sh" "$TARGET/ai-guidelines.sh.new"
  chmod +x "$TARGET/ai-guidelines.sh.new"
  mv -f "$TARGET/ai-guidelines.sh.new" "$TARGET/ai-guidelines.sh"
  if [ -f "$SRC/ai-guidelines.ps1" ]; then cp "$SRC/ai-guidelines.ps1" "$TARGET/ai-guidelines.ps1"; fi
  {
    printf '# Keep the installed files byte-identical on every platform, so their checksums stay valid.\n'
    printf '* -text\n'
  } > "$TARGET/.gitattributes"
}

render_block() { # prints the managed block for AGENTS.md
  local line id rule action with reason
  printf '%s\n' "$START_MARK"
  printf '<!-- Managed by AI Guidelines. Do not edit this block: change %s and apply it with %s/ai-guidelines.sh or .ps1. -->\n' "$CONFIG" "$TARGET"
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      "{{routes}}")
        for id in $SELECTED; do
          # shellcheck disable=SC2016  # the backticks are Markdown, not a command
          printf '| %s | `%s/rules/%s` |\n' "$(file_field "$id" 4)" "$TARGET" "$(file_field "$id" 3)"
        done ;;
      "{{overrides}}")
        if [ ! -s "$WORK/overrides.tsv" ]; then
          printf 'None.\n'
        else
          while IFS="$TAB" read -r _ rule action with reason; do
            if [ "$action" = replace ]; then
              printf -- '- **%s** is replaced by: %s Reason: %s\n' "$rule" "$with" "$reason"
            else
              printf -- '- **%s** does not apply in this project. Reason: %s\n' "$rule" "$reason"
            fi
          done < "$WORK/overrides.tsv"
        fi ;;
      *) printf '%s\n' "$line" ;;
    esac
  done < "$SRC/router.md"
  printf '%s\n' "$END_MARK"
}

has_crlf() { # $1 = file; does any line end in CR?
  local line
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in *"$CR") return 0 ;; esac
  done < "$1"
  return 1
}

# Puts the block into a file: in place of the block that is there, or else at the end.
# This is done with Bash itself and not with grep and awk: in Git Bash on Windows those
# drop the CR of a CRLF line ending.
write_block() { # $1 = file, $2 = file holding the block, $3 = text for a new file
  local file="$1" block="$2" eol="" line bare text starts=0 ends=0 inside=no bad=no
  if [ ! -f "$file" ]; then
    { if [ -n "$3" ]; then printf '%s\n\n' "$3"; fi; cat "$block"; } > "$file"
    return
  fi
  # A Windows checkout has CRLF line endings; keep whatever the file uses.
  if has_crlf "$file"; then eol="$CR"; fi
  : > "$WORK/block.eol"
  while IFS= read -r text || [ -n "$text" ]; do
    printf '%s%s\n' "$text" "$eol" >> "$WORK/block.eol"
  done < "$block"
  {
    while IFS= read -r line || [ -n "$line" ]; do
      bare="${line%"$CR"}"
      if [ "$bare" = "$START_MARK" ]; then
        starts=$((starts + 1))
        if [ "$starts" = 1 ]; then cat "$WORK/block.eol"; inside=yes; fi
      elif [ "$bare" = "$END_MARK" ]; then
        ends=$((ends + 1))
        if [ "$inside" = no ]; then bad=yes; fi
        inside=no
      elif [ "$inside" = no ]; then
        printf '%s\n' "$line"
      fi
    done < "$file"
    if [ "$starts" = 0 ] && [ "$ends" = 0 ]; then
      printf '%s\n' "$eol"
      cat "$WORK/block.eol"
    fi
  } > "$WORK/merged"
  if [ "$starts$ends" != 00 ] && { [ "$starts$ends" != 11 ] || [ "$inside" = yes ] || [ "$bad" = yes ]; }; then
    die "$file: the ai-guidelines markers are damaged; repair or remove them"
  fi
  cat "$WORK/merged" > "$file"
}

write_agent_files() {
  local agent
  render_block > "$WORK/block"
  write_block AGENTS.md "$WORK/block" "# Agent instructions

Project-specific instructions go outside the managed block below."
  for agent in $CONF_AGENTS; do
    case "$agent" in
      claude)
        # Claude Code ignores AGENTS.md when the project has a CLAUDE.md, so that file imports it.
        # The import is a plain line, without markers: Claude Code strips HTML comments from
        # CLAUDE.md, and an import between comment lines is not documented to work.
        if [ ! -f CLAUDE.md ]; then
          printf '@AGENTS.md\n' > CLAUDE.md
        elif ! tr -d '\r' < CLAUDE.md | grep -qxF -- "@AGENTS.md"; then
          if has_crlf CLAUDE.md; then
            printf '\r\n@AGENTS.md\r\n' >> CLAUDE.md
          else
            printf '\n@AGENTS.md\n' >> CLAUDE.md
          fi
        fi ;;
    esac
  done
}

write_lock() {
  local file digest commit i=0
  local -a files=()
  read_version
  IFS= read -r commit < "$SRC/COMMIT" || true
  find "$TARGET/rules" "$TARGET/release" "$TARGET"/ai-guidelines.* -type f | LC_ALL=C sort > "$WORK/lock.files"
  while IFS= read -r file; do files[${#files[@]}]="$file"; done < "$WORK/lock.files"
  {
    printf '{\n  "version": "%s",\n  "commit": "%s",\n  "files": {' "$VERSION_TEXT" "$commit"
    # sha256sum prints one line for each file, in the order the files were given.
    sha256 "${files[@]}" | while read -r digest _; do
      if [ "$i" -gt 0 ]; then printf ','; fi
      printf '\n    "%s": "%s"' "${files[$i]#"$TARGET"/}" "${digest#\\}"
      i=$((i + 1))
    done
    printf '\n  }\n}\n'
  } > "$TARGET/lock.json"
}

summary() {
  local id count=0 line
  read_version
  note "version $VERSION_TEXT is in place"
  for id in $SELECTED; do note "  $id  $TARGET/rules/$(file_field "$id" 3)"; done
  if [ -s "$WORK/overrides.tsv" ]; then
    while IFS= read -r line; do count=$((count + 1)); done < "$WORK/overrides.tsv"
    note "  $count override(s) written to AGENTS.md"
  fi
}

# --- commands ----------------------------------------------------------------

cmd_install() {
  local from="" version="latest" agents="" detected id
  while [ $# -gt 0 ]; do
    case "$1" in
      --from) [ $# -ge 2 ] || die "--from needs a path"; from="$2"; shift 2 ;;
      --version) [ $# -ge 2 ] || die "--version needs a version"; version="${2#v}"; shift 2 ;;
      --agents) [ $# -ge 2 ] || die "--agents needs a list"; agents="${2//,/ }"; shift 2 ;;
      *) die "unknown option $1; see: $0 help" ;;
    esac
  done
  locate_payload "$from" "$version"

  if [ -f "$CONFIG" ]; then
    read_config
    if [ -n "$agents" ]; then note "--agents is ignored because $CONFIG exists; edit that file to change agents"; fi
    detected="$(detect)"
    for id in $detected; do
      case " $CONF_LANGUAGES $CONF_FRAMEWORKS " in
        *" $id "*) ;;
        *) note "note: $id was detected in this project but is not listed in $CONFIG" ;;
      esac
    done
  else
    detected="$(detect)"
    for id in $detected; do
      if [ "$(file_field "$id" 2)" = language ]; then
        CONF_LANGUAGES="$(trim "$CONF_LANGUAGES $id")"
      else
        CONF_FRAMEWORKS="$(trim "$CONF_FRAMEWORKS $id")"
      fi
    done
    if [ -z "$agents" ] && { [ -f CLAUDE.md ] || [ -d .claude ]; }; then agents="claude"; fi
    CONF_AGENTS="$agents"
    : > "$WORK/overrides.tsv"
  fi

  select_files
  validate_agents
  validate_overrides
  if [ ! -f "$CONFIG" ]; then
    # Record what the choices build on as well, so the file shows everything that is installed.
    for id in $SELECTED; do
      if [ "$(file_field "$id" 2)" = language ]; then
        case " $CONF_LANGUAGES " in *" $id "*) ;; *) CONF_LANGUAGES="$(trim "$CONF_LANGUAGES $id")" ;; esac
      fi
    done
    write_config
  fi
  copy_release
  SRC="$TARGET/release"
  write_agent_files
  write_lock
  summary
}

cmd_apply() {
  local id path
  [ $# -eq 0 ] || die "apply takes no options"
  [ -f "$CONFIG" ] || die "$CONFIG not found; run the installer first"
  WORK="$(mktemp -d)"
  SRC="$TARGET/release"
  check_source
  read_config
  select_files
  for id in $SELECTED; do
    path="$(file_field "$id" 3)"
    [ -f "$TARGET/rules/$path" ] || die "$id is listed in $CONFIG but its rules are not installed; run the installer to fetch them"
  done
  validate_agents
  validate_overrides
  write_agent_files
  summary
}

main() {
  local command="install"
  if [ $# -gt 0 ]; then
    case "$1" in
      install | apply) command="$1"; shift ;;
      help | -h | --help) usage; exit 0 ;;
      -*) ;;
      *) die "unknown command $1; see: $0 help" ;;
    esac
  fi
  "cmd_$command" "$@"
}

main "$@"
