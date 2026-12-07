#!/usr/bin/env bash
# AI Guidelines installer.
#
# Run from the root of a project:
#
#   install.sh [install] [--version X.Y.Z] [--from PATH] [--agents LIST]
#       Install the guidelines. Downloads the release unless --from names a
#       release directory or archive on disk.
#
#   bash .ai-guidelines/ai-guidelines.sh update [--version X.Y.Z] [--from PATH]
#       Update an installation to the latest release, or to the one named,
#       with the configuration it has.
#
#   bash .ai-guidelines/ai-guidelines.sh apply
#       Re-apply .ai-guidelines/config.yml after editing it. Works offline.
#
#   bash .ai-guidelines/ai-guidelines.sh check [--releases PATH]
#       Check the installation: installed files unchanged, configuration and
#       overrides valid, AGENTS.md up to date, and the version not behind.
#       Reads the release list of the latest release unless --releases names
#       a releases.tsv on disk.
#
#   bash .ai-guidelines/ai-guidelines.sh hook [--remove]
#       Write a Git pre-push hook that runs check before every push, or remove
#       it. Each developer chooses this for their own clone.
#
# Exit codes: 0 done (check: passed, perhaps with warnings), 1 failure (check:
# a required update is overdue), 2 invalid configuration or override (check:
# also installed files changed).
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
NL=$'\n'
RUN_SH="bash $TARGET/ai-guidelines.sh"
RUN_PS="$TARGET/ai-guidelines.ps1"
HOOK_MARK="# Written by AI Guidelines: runs its check before every push."

WORK=""
SRC=""          # directory holding VERSION, router.md and the .tsv tables
CONF_LANGUAGES=""
CONF_FRAMEWORKS=""
CONF_AGENTS=""
SELECTED=""     # ids of the rule files this project uses, in router order
PROBLEMS=0      # problems found by validate_overrides and by check
LOCK_VERSION="" # the version lock.json records, for check

note() { printf 'ai-guidelines: %s\n' "$*" >&2; }
die() { note "$*"; exit 1; }
invalid() { note "$*"; exit 2; }

cleanup() { if [ -n "$WORK" ] && [ -d "$WORK" ]; then rm -rf "$WORK"; fi; }
trap cleanup EXIT

usage() {
  cat <<'USAGE'
AI Guidelines installer. Run from the root of a project.

  install.sh [install] [--version X.Y.Z] [--from PATH] [--agents LIST]
      Install the guidelines. Downloads the release unless --from names a
      release directory or archive on disk.

  bash .ai-guidelines/ai-guidelines.sh update [--version X.Y.Z] [--from PATH]
      Update an installation to the latest release, or to the one named,
      with the configuration it has.

  bash .ai-guidelines/ai-guidelines.sh apply
      Re-apply .ai-guidelines/config.yml after editing it. Works offline.

  bash .ai-guidelines/ai-guidelines.sh check [--releases PATH]
      Check the installation: installed files unchanged, configuration and
      overrides valid, AGENTS.md up to date, and the version not behind.
      Reads the release list of the latest release unless --releases names
      a releases.tsv on disk.

  bash .ai-guidelines/ai-guidelines.sh hook [--remove]
      Write a Git pre-push hook that runs check before every push, or remove
      it. Each developer chooses this for their own clone.

Exit codes: 0 done (check: passed, perhaps with warnings), 1 failure (check:
a required update is overdue), 2 invalid configuration or override (check:
also installed files changed).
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

validate_overrides() { # reports every problem in the overrides and adds them to PROBLEMS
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
  PROBLEMS=$((PROBLEMS + problems))
}

refuse_invalid_overrides() {
  PROBLEMS=0
  validate_overrides
  if [ "$PROBLEMS" -gt 0 ]; then
    invalid "$PROBLEMS problem(s) in the overrides; nothing was changed"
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

# --- checking an installation ------------------------------------------------

regular_lock() { [ -f "$TARGET/lock.json" ] && [ ! -L "$TARGET/lock.json" ]; }

check_files() { # reports installed files that differ from lock.json; sets LOCK_VERSION
  local line entry='^    "([^"]+)": "([0-9a-f]+)",?$' version='^  "version": "([^"]*)",?$'
  local i=0 j=0 digest file regular="$NL" other="$NL" listed="$NL" hint
  local -a paths=() digests=() present=() actual=() roots=()
  LOCK_VERSION=""
  for file in "$TARGET/rules" "$TARGET/release" "$TARGET"/ai-guidelines.*; do
    if [ -e "$file" ] || [ -L "$file" ]; then roots[${#roots[@]}]="$file"; fi
  done
  # Every entry that is not a directory, without following links: a link is never what the
  # installer wrote.
  : > "$WORK/found"
  if [ "${#roots[@]}" -gt 0 ]; then
    find "${roots[@]}" ! -type d > "$WORK/found" || die "could not tell which files are regular: find failed"
  fi
  LC_ALL=C sort < "$WORK/found" > "$WORK/files"
  while IFS= read -r file; do
    if [ -f "$file" ] && [ ! -L "$file" ]; then regular="$regular$file$NL"; else other="$other$file$NL"; fi
  done < "$WORK/files"
  if ! regular_lock; then
    if [ -e "$TARGET/lock.json" ] || [ -L "$TARGET/lock.json" ]; then
      note "$TARGET/lock.json is not a regular file"
    else
      note "$TARGET/lock.json is missing"
    fi
    PROBLEMS=$((PROBLEMS + 1))
  else
    while IFS= read -r line || [ -n "$line" ]; do
      line="${line%"$CR"}"
      if [[ "$line" =~ $entry ]]; then
        paths[${#paths[@]}]="$TARGET/${BASH_REMATCH[1]}"
        digests[${#digests[@]}]="${BASH_REMATCH[2]}"
        listed="$listed$TARGET/${BASH_REMATCH[1]}$NL"
      elif [[ "$line" =~ $version ]]; then
        LOCK_VERSION="${BASH_REMATCH[1]}"
      fi
    done < "$TARGET/lock.json"
  fi
  while [ "$i" -lt "${#paths[@]}" ]; do
    case "$regular" in *"$NL${paths[$i]}$NL"*) present[${#present[@]}]="${paths[$i]}" ;; esac
    i=$((i + 1))
  done
  if [ "${#present[@]}" -gt 0 ]; then
    sha256 "${present[@]}" > "$WORK/digests"
    while read -r digest _; do actual[${#actual[@]}]="${digest#\\}"; done < "$WORK/digests"
  fi
  i=0
  while [ "$i" -lt "${#paths[@]}" ]; do
    file="${paths[$i]}"
    case "$regular" in
      *"$NL$file$NL"*)
        if [ "${actual[$j]}" != "${digests[$i]}" ]; then
          note "$file was changed after it was installed"
          PROBLEMS=$((PROBLEMS + 1))
        fi
        j=$((j + 1)) ;;
      *)
        case "$other" in
          *"$NL$file$NL"*) note "$file was changed after it was installed" ;;
          *) note "$file is missing" ;;
        esac
        PROBLEMS=$((PROBLEMS + 1)) ;;
    esac
    i=$((i + 1))
  done
  # Without lock.json there is no telling which files the installer wrote.
  if regular_lock; then
    while IFS= read -r file; do
      case "$listed" in
        *"$NL$file$NL"*) ;;
        *) note "$file was not installed by the guidelines"; PROBLEMS=$((PROBLEMS + 1)) ;;
      esac
    done < "$WORK/files"
  fi
  if [ "$PROBLEMS" -gt 0 ]; then
    hint="update"
    if [ -n "$LOCK_VERSION" ]; then hint="update --version $LOCK_VERSION"; fi
    note "put project-specific changes in $CONFIG, and restore the installed files with: $RUN_SH $hint (PowerShell: $RUN_PS $hint)"
  fi
}

check_block() { # reports a managed block in AGENTS.md that config.yml would not give
  local line bare starts=0 ends=0 inside=no bad=no wanted="" current=""
  render_block > "$WORK/block"
  {
    if [ -f AGENTS.md ]; then
      while IFS= read -r line || [ -n "$line" ]; do
        bare="${line%"$CR"}"
        if [ "$bare" = "$START_MARK" ]; then
          starts=$((starts + 1))
          if [ "$inside" = yes ]; then bad=yes; fi
          inside=yes
        fi
        if [ "$inside" = yes ] && [ "$starts" = 1 ]; then printf '%s\n' "$bare"; fi
        if [ "$bare" = "$END_MARK" ]; then
          ends=$((ends + 1))
          if [ "$inside" = no ]; then bad=yes; fi
          inside=no
        fi
      done < AGENTS.md
    fi
  } > "$WORK/current"
  if [ "$starts$ends" != 00 ] && { [ "$starts$ends" != 11 ] || [ "$inside" = yes ] || [ "$bad" = yes ]; }; then
    note "AGENTS.md: the ai-guidelines markers are damaged; repair or remove them, then apply $CONFIG with: $RUN_SH apply (PowerShell: $RUN_PS apply)"
    PROBLEMS=$((PROBLEMS + 1))
    return
  fi
  # Each file is read whole: up to a NUL byte, which neither has.
  IFS= read -r -d '' wanted < "$WORK/block" || true
  IFS= read -r -d '' current < "$WORK/current" || true
  if [ "$wanted" != "$current" ]; then
    note "AGENTS.md: the managed block is not what $CONFIG gives; apply it with: $RUN_SH apply (PowerShell: $RUN_PS apply)"
    PROBLEMS=$((PROBLEMS + 1))
  fi
}

days_from_date() { # $1 = YYYY-MM-DD; sets DAYS to the days since 1970-01-01
  local y m d era yoe doy
  y=$((10#${1%%-*}))
  m="${1#*-}"
  m=$((10#${m%-*}))
  d=$((10#${1##*-}))
  if [ "$m" -le 2 ]; then y=$((y - 1)); doy=$(((153 * (m + 9) + 2) / 5 + d - 1)); else doy=$(((153 * (m - 3) + 2) / 5 + d - 1)); fi
  era=$((y / 400))
  yoe=$((y - era * 400))
  DAYS=$((era * 146097 + yoe * 365 + yoe / 4 - yoe / 100 + doy - 719468))
}

date_from_days() { # $1 = days since 1970-01-01; sets DATE to YYYY-MM-DD
  local z=$(($1 + 719468)) era doe yoe y doy mp d m
  era=$((z / 146097))
  doe=$((z - era * 146097))
  yoe=$(((doe - doe / 1460 + doe / 36524 - doe / 146096) / 365))
  y=$((yoe + era * 400))
  doy=$((doe - (365 * yoe + yoe / 4 - yoe / 100)))
  mp=$(((5 * doy + 2) / 153))
  d=$((doy - (153 * mp + 2) / 5 + 1))
  if [ "$mp" -lt 10 ]; then m=$((mp + 3)); else m=$((mp - 9)); fi
  if [ "$m" -le 2 ]; then y=$((y + 1)); fi
  DATE="$(printf '%04d-%02d-%02d' "$y" "$m" "$d")"
}

valid_date() { # $1 = text; is it a real date written as YYYY-MM-DD?
  local pattern='^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
  [[ "$1" =~ $pattern ]] || return 1
  days_from_date "$1"
  date_from_days "$DAYS"
  [ "$DATE" = "$1" ]
}

valid_version() {
  local pattern='^[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}$'
  [[ "$1" =~ $pattern ]]
}

older() { # is version $1 older than version $2?
  local a1="${1%%.*}" a2 a3="${1##*.}" b1="${2%%.*}" b2 b3="${2##*.}"
  a2="${1#*.}"; a2="${a2%.*}"
  b2="${2#*.}"; b2="${b2%.*}"
  [ $((10#$a1)) -lt $((10#$b1)) ] && return 0
  [ $((10#$a1)) -gt $((10#$b1)) ] && return 1
  [ $((10#$a2)) -lt $((10#$b2)) ] && return 0
  [ $((10#$a2)) -gt $((10#$b2)) ] && return 1
  [ $((10#$a3)) -lt $((10#$b3)) ]
}

split_row() { # $1 = a line of releases.tsv; sets FIELDS to the number of fields and F1..F5
  local rest="$1" tabs="${1//[!$TAB]/}"
  FIELDS=$((${#tabs} + 1))
  F1=""; F2=""; F3=""; F4=""; F5=""
  F1="${rest%%"$TAB"*}"; rest="${rest#*"$TAB"}"
  if [ "$FIELDS" -ge 2 ]; then F2="${rest%%"$TAB"*}"; rest="${rest#*"$TAB"}"; fi
  if [ "$FIELDS" -ge 3 ]; then F3="${rest%%"$TAB"*}"; rest="${rest#*"$TAB"}"; fi
  if [ "$FIELDS" -ge 4 ]; then F4="${rest%%"$TAB"*}"; rest="${rest#*"$TAB"}"; fi
  if [ "$FIELDS" -ge 5 ]; then F5="${rest%%"$TAB"*}"; fi
}

check_version() { # $1 = releases.tsv on disk, or "" to download it; sets VERSION_CODE
  local list="$1" url line format="" latest="" bad=no installed released="" today due major
  local enforced="" enforced_due=0 enforced_reason="" pilot="" pilot_due=0 pilot_reason="" newest="0.0.0"
  local next_pilot="" next_pilot_due=0 next_pilot_reason="" next="" next_due=0 next_reason=""
  local grace_pattern='^[0-9]{1,4}$'
  VERSION_CODE=0
  read_version
  installed="$VERSION_TEXT"
  if [ -z "$list" ]; then
    url="https://github.com/$REPO_SLUG/releases/latest/download/releases.tsv"
    if ! command -v curl >/dev/null 2>&1; then
      note "warning: could not check for a newer release: curl is not available"
      return
    fi
    if ! curl -fsL --max-time 30 -o "$WORK/releases.tsv" "$url" 2>/dev/null; then
      note "warning: could not check for a newer release: could not download $url"
      return
    fi
    list="$WORK/releases.tsv"
  elif [ ! -f "$list" ] || [ ! -r "$list" ]; then
    note "warning: could not check for a newer release: could not read $list"
    return
  fi
  days_from_date "$(date -u +%Y-%m-%d)"
  today="$DAYS"
  while IFS= read -r line || [ -n "$line" ]; do
    split_row "$line"
    case "$F1" in
      format) if [ "$FIELDS" = 2 ]; then format="$F2"; else bad=yes; fi ;;
      latest) if [ "$FIELDS" = 2 ]; then latest="$F2"; else bad=yes; fi ;;
      release)
        if [ "$FIELDS" != 5 ] || ! valid_version "$F2" || ! valid_date "$F3" \
          || { [ "$F4" = "-" ] && [ "$F5" != "-" ]; } \
          || { [ "$F4" != "-" ] && { ! [[ "$F4" =~ $grace_pattern ]] || [ -z "$F5" ] || [ "$F5" = "-" ]; }; }; then
          bad=yes
          continue
        fi
        if [ "$F2" = "$installed" ]; then released="$F3"; fi
        if older "$newest" "$F2"; then newest="$F2"; fi
        if [ "$F4" != "-" ] && valid_version "$installed" && older "$installed" "$F2"; then
          days_from_date "$F3"
          due=$((DAYS + 10#$F4))
          major="${F2%%.*}"
          if [ "$due" -gt "$today" ] && [ $((10#$major)) -eq 0 ]; then
            if [ -z "$next_pilot" ] || [ "$due" -lt "$next_pilot_due" ]; then
              next_pilot="$F2"; next_pilot_due="$due"; next_pilot_reason="$F5"
            fi
          elif [ "$due" -gt "$today" ]; then
            if [ -z "$next" ] || [ "$due" -lt "$next_due" ]; then
              next="$F2"; next_due="$due"; next_reason="$F5"
            fi
          elif [ $((10#$major)) -eq 0 ]; then
            if [ -z "$pilot" ] || [ "$due" -lt "$pilot_due" ]; then
              pilot="$F2"; pilot_due="$due"; pilot_reason="$F5"
            fi
          elif [ -z "$enforced" ] || [ "$due" -lt "$enforced_due" ]; then
            enforced="$F2"; enforced_due="$due"; enforced_reason="$F5"
          fi
        fi ;;
    esac
  done < "$list"
  # A release newer than the latest one cannot be updated to.
  if [ "$format" != 1 ] || [ "$bad" = yes ] || ! valid_version "$latest" || ! valid_version "$installed" || older "$latest" "$newest"; then
    note "warning: could not check for a newer release: the release list is not in a form this version understands"
    return
  fi
  if [ "$installed" = "$latest" ]; then
    note "version $installed is the latest release"
    return
  fi
  if older "$latest" "$installed"; then
    note "version $installed is newer than the latest release, $latest"
    return
  fi
  if [ -n "$released" ]; then
    days_from_date "$released"
    note "warning: version $installed is behind the latest release, $latest; it was released $((today - DAYS)) day(s) ago"
  else
    note "warning: version $installed is behind the latest release, $latest"
  fi
  if [ -n "$enforced" ]; then
    date_from_days "$enforced_due"
    note "error: version $enforced or later has been required since $DATE: $enforced_reason"
    VERSION_CODE=1
  else
    if [ -n "$pilot" ]; then
      date_from_days "$pilot_due"
      note "warning: version $pilot or later has been required since $DATE: $pilot_reason"
    fi
    if [ -n "$next_pilot" ]; then
      date_from_days "$next_pilot_due"
      note "warning: version $next_pilot or later is required from $DATE: $next_pilot_reason"
    fi
    if [ -n "$pilot$next_pilot" ]; then
      note "warning: before version 1.0.0 of the guidelines this is a warning; from 1.0.0 on, check fails"
    fi
    if [ -n "$next" ]; then
      date_from_days "$next_due"
      note "warning: version $next or later is required from $DATE: $next_reason"
    fi
  fi
  note "update with: $RUN_SH update (PowerShell: $RUN_PS update)"
}

# --- pre-push hook -----------------------------------------------------------

git_out() { # runs git with "$@" and sets GIT_OUT to its output, less the line ending git adds
  GIT_OUT="$(git "$@" 2>/dev/null && printf x)" || return 1
  GIT_OUT="${GIT_OUT%x}"
  GIT_OUT="${GIT_OUT%"$NL"}"
}
hook_text() { # $1 = the project's folder in the repository, or ""; prints the hook
  printf '#!/bin/sh\n'
  printf '%s\n' "$HOOK_MARK"
  printf '# Remove it with: %s hook --remove (PowerShell: %s hook --remove)\n' "$RUN_SH" "$RUN_PS"
  printf '# Skip it once with: git push --no-verify\n'
  # Git runs a hook in the top folder of the working tree. The ./ keeps cd from reading the
  # folder as an option or looking for it in CDPATH.
  if [ -n "$1" ]; then printf "cd './%s' || exit 1\n" "${1//\'/\'\\\'\'}"; fi
  printf 'exec bash %s/ai-guidelines.sh check\n' "$TARGET"
}
written_by_us() { # $1 = hook file; did AI Guidelines write it? A link is never ours.
  local second="" size
  [ ! -L "$1" ] && [ -f "$1" ] && [ -r "$1" ] || return 1
  # read drops NUL bytes, so a file that has one is not ours.
  size="$(wc -c < "$1")" && [ "$(tr -d '\000' < "$1" | wc -c)" -eq "$size" ] || return 1
  { IFS= read -r _ || true; IFS= read -r second || true; } < "$1"
  [ "${second%"$CR"}" = "$HOOK_MARK" ]
}
unstage() { # $1 = the private folder the new hook was written in
  rm -f -- "$1/pre-push"
  rmdir -- "$1" 2>/dev/null || true
}
by_name() { # $1 = path; sets BY_NAME to it with . and .. taken away by name, as Windows does
  local rest="$1" part lead="" last="" IFS=/
  local -a parts=()
  # A root stays: C:/, //server/share/ or /; .. does not go above it.
  case "$rest" in
    [A-Za-z]:/*) lead="${rest%%/*}/"; rest="${rest#*/}" ;;
    //*/*)
      rest="${rest#//}"
      lead="//${rest%%/*}/"; rest="${rest#*/}"
      case "$rest" in */*) lead="$lead${rest%%/*}/"; rest="${rest#*/}" ;; *) lead="$lead$rest"; rest="" ;; esac
      ;;
    /*) lead=/ ;;
  esac
  while [ -z "$last" ]; do
    case "$rest" in
      */*) part="${rest%%/*}"; rest="${rest#*/}" ;;
      *) part="$rest"; last=yes ;;
    esac
    case "$part" in
      "" | .) ;;
      ..)
        if [ ${#parts[@]} -gt 0 ] && [ "${parts[${#parts[@]}-1]}" != .. ]; then
          unset "parts[${#parts[@]}-1]"
        elif [ -z "$lead" ]; then
          parts+=(..)
        fi
        ;;
      *) parts+=("$part") ;;
    esac
  done
  BY_NAME="$lead${parts[*]+"${parts[*]}"}"
  [ -n "$BY_NAME" ] || BY_NAME=.
}
cmd_hook() {
  local remove=no path file prefix dir stage foreign
  while [ $# -gt 0 ]; do
    case "$1" in
      --remove) remove=yes; shift ;;
      *) die "unknown option $1 for hook" ;;
    esac
  done
  command -v git >/dev/null 2>&1 || die "git is needed and is not on the path"
  [ -f "$CONFIG" ] || die "$CONFIG not found; run the installer first"
  git_out rev-parse --git-path hooks/pre-push || die "this project is not in a Git repository"
  path="$GIT_OUT"
  # Git for Windows takes .. away by name before it follows links; Git Bash's tools do not.
  file="$path"
  case "${OSTYPE:-}" in msys* | cygwin*) by_name "$path"; file="$BY_NAME" ;; esac
  git_out rev-parse --show-prefix || die "this project is not in a Git repository"
  prefix="${GIT_OUT%/}"
  if [ "$remove" = yes ]; then
    if [ ! -e "$file" ] && [ ! -L "$file" ]; then
      note "there is no pre-push hook to remove"
    elif written_by_us "$file"; then
      rm -f -- "$file"
      note "removed the pre-push hook $path"
    else
      die "$path was not written by AI Guidelines; it is left as it is"
    fi
    return
  fi
  foreign="$path exists and was not written by AI Guidelines; call $RUN_SH check from it, or remove it first"
  if { [ -e "$file" ] || [ -L "$file" ]; } && ! written_by_us "$file"; then die "$foreign"; fi
  dir=.
  case "$file" in */*) dir="${file%/*}"; [ -n "$dir" ] || dir=/ ;; esac
  mkdir -p -- "$dir" || die "could not write the pre-push hook $path"
  # The new hook is written as pre-push in a private folder nobody can guess, so no link or file
  # put there beforehand is written to, and ln links it into the hooks folder under its own name.
  stage="$(mktemp -d -- "$dir/pre-push.XXXXXX")" || die "could not write the pre-push hook $path"
  if ! { hook_text "$prefix" > "$stage/pre-push" && chmod 755 -- "$stage/pre-push"; }; then
    unstage "$stage"
    die "could not write the pre-push hook $path"
  fi
  # Look again: the hook may have changed while the new one was staged.
  if [ -e "$file" ] || [ -L "$file" ]; then
    written_by_us "$file" || { unstage "$stage"; die "$foreign"; }
    mv -f -- "$stage/pre-push" "$file" || { unstage "$stage"; die "could not write the pre-push hook $path"; }
  elif ! ln -- "$stage/pre-push" "$dir" 2>/dev/null; then
    # ln makes the link only where nothing exists, so a hook that appeared meanwhile stays.
    unstage "$stage"
    if [ -e "$file" ] || [ -L "$file" ]; then die "$foreign"; fi
    die "could not write the pre-push hook $path"
  fi
  unstage "$stage"
  note "wrote the pre-push hook $path: it runs check before every push"
  note "skip it once with: git push --no-verify"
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
  refuse_invalid_overrides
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
  refuse_invalid_overrides
  write_agent_files
  summary
}

cmd_check() {
  local releases="" name missing=no
  while [ $# -gt 0 ]; do
    case "$1" in
      --releases) [ $# -ge 2 ] || die "--releases needs a path"; releases="$2"; shift 2 ;;
      *) die "unknown option $1 for check" ;;
    esac
  done
  command -v find >/dev/null 2>&1 || die "find is needed and is not on the path"
  if [ ! -f "$CONFIG" ]; then
    if [ -e "$TARGET/lock.json" ] || [ -e "$TARGET/release" ]; then
      invalid "$CONFIG is missing; restore it, or run the installer to write a new one"
    fi
    die "$CONFIG not found; run the installer first"
  fi
  WORK="$(mktemp -d)"
  SRC="$TARGET/release"
  PROBLEMS=0
  check_files
  for name in VERSION COMMIT router.md files.tsv detect.tsv rules.tsv; do
    if [ ! -f "$SRC/$name" ] || [ -L "$SRC/$name" ]; then
      missing=yes
      # Without lock.json, check_files could not report it.
      if ! regular_lock; then note "$SRC/$name is missing"; PROBLEMS=$((PROBLEMS + 1)); fi
    fi
  done
  if [ "$missing" = yes ]; then invalid "check failed: $PROBLEMS problem(s) in the installation"; fi
  read_config
  select_files
  validate_agents
  validate_overrides
  check_block
  check_version "$releases"
  if [ "$PROBLEMS" -gt 0 ]; then invalid "check failed: $PROBLEMS problem(s) in the installation"; fi
  if [ "$VERSION_CODE" -ne 0 ]; then die "check failed: a required update is overdue"; fi
  note "check passed"
}

installed_version() { # prints the version installed now, from release/VERSION or else lock.json
  local line="" found pattern='^  "version": "([^"]*)",?$'
  if [ -f "$TARGET/release/VERSION" ] && [ -r "$TARGET/release/VERSION" ]; then
    IFS= read -r line < "$TARGET/release/VERSION" || true
    line="${line%"$CR"}"
    if valid_version "$line"; then printf '%s' "$line"; return; fi
  fi
  if [ -f "$TARGET/lock.json" ] && [ -r "$TARGET/lock.json" ]; then
    line=""
    while IFS= read -r line || [ -n "$line" ]; do
      line="${line%"$CR"}"
      if [[ "$line" =~ $pattern ]]; then
        # valid_version matches a pattern of its own, which replaces BASH_REMATCH.
        found="${BASH_REMATCH[1]}"
        if valid_version "$found"; then printf '%s' "$found"; return; fi
      fi
    done < "$TARGET/lock.json"
  fi
}

cmd_update() {
  local args=() previous=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --from | --version)
        [ $# -ge 2 ] || die "$1 needs a value"
        args[${#args[@]}]="$1"; args[${#args[@]}]="$2"; shift 2 ;;
      --agents) die "update keeps the agents in $CONFIG; edit that file to change them" ;;
      *) die "unknown option $1 for update" ;;
    esac
  done
  # Detection needs find, and PowerShell needs it to tell a named pipe from a file.
  command -v find >/dev/null 2>&1 || die "find is needed and is not on the path"
  [ -f "$CONFIG" ] || die "$CONFIG not found; run the installer first"
  previous="$(installed_version)"
  if [ "${#args[@]}" -gt 0 ]; then cmd_install "${args[@]}"; else cmd_install; fi
  read_version
  if [ -z "$previous" ]; then
    : # nothing to compare with
  elif [ "$previous" = "$VERSION_TEXT" ]; then
    note "version $VERSION_TEXT was installed already"
  else
    note "updated from version $previous to $VERSION_TEXT"
  fi
}

main() {
  local command="install"
  if [ $# -gt 0 ]; then
    case "$1" in
      install | update | apply | check | hook) command="$1"; shift ;;
      help | -h | --help) usage; exit 0 ;;
      -*) ;;
      *) die "unknown command $1; see: $0 help" ;;
    esac
  fi
  "cmd_$command" "$@"
}

main "$@"
