# Get started

Install the guidelines into a project, so every agent and every contributor works from the same
rules.

!!! note "Available from version 0.1.0"
    The installer is a Bash script. On Windows, run it in Git Bash or WSL; a PowerShell installer
    follows in a later release.

## Install

Run this in the root of your project:

```sh
curl -fsSL https://github.com/AartsenSoftware/ai-guidelines/releases/latest/download/install.sh | bash
```

To read the script before running it, download it first:

```sh
curl -fsSLO https://github.com/AartsenSoftware/ai-guidelines/releases/latest/download/install.sh
less install.sh
bash install.sh
```

The installer needs `bash`, `curl` and `tar`. It verifies the checksum of the release it downloads.

| Option | Effect |
|---|---|
| `--agents claude` | Also set up Claude Code; see [Agents](#agents) |
| `--version 0.1.0` | Install that release instead of the latest |
| `--from PATH` | Install from a release directory or archive on disk, without downloading |

Pass options after `bash -s --` when piping: `curl … | bash -s -- --agents claude`.

## What the installer does

1. **Detects** the languages and frameworks of the project from its files.
2. **Copies** the matching rule files, plus the base rules, into `.ai-guidelines/rules/`.
3. **Writes the router** into `AGENTS.md`: a short block that tells an agent which rule file to
   read for which work. Anything else in your `AGENTS.md` is left as it is.
4. **Records** what it installed.

| File | Purpose | Edit it? |
|---|---|---|
| `AGENTS.md` | Holds the router between two marker lines | Outside the markers only |
| `.ai-guidelines/config.yml` | Languages, frameworks, agents and overrides of this project | Yes |
| `.ai-guidelines/rules/` | The rule files of this project | No; they are overwritten on update |
| `.ai-guidelines/lock.json` | Installed version and a checksum of every installed file | No |
| `.ai-guidelines/ai-guidelines.sh` | The `apply` command | No |
| `.ai-guidelines/release/` | Data the `apply` command needs | No |
| `CLAUDE.md` | Imports `AGENTS.md` with the line `@AGENTS.md`; only with `--agents claude` | Yes, but keep that line |

**Commit all of it.** The rules travel with the repository, so cloud agents and external
collaborators see them without network access.

## Agents

Most coding agents read `AGENTS.md` and need nothing more.

Claude Code is the exception: when a project has a `CLAUDE.md`, it reads that file and ignores
`AGENTS.md`. With `--agents claude` the installer makes sure `CLAUDE.md` contains the line
`@AGENTS.md`, which imports the router, and creates the file when there is none. It selects this
automatically when the project already has a `CLAUDE.md` or a `.claude/` folder.

## Change the configuration

Edit `.ai-guidelines/config.yml`, then apply it:

```sh
.ai-guidelines/ai-guidelines.sh apply
```

`apply` rewrites the router from what is already installed and works offline. After adding a
language or framework to the configuration, run the installer instead, because it has to fetch
the rule files.

To switch a rule off or replace it for your project, see [Customise](customise.md).

## Update

Run the installer again. It keeps `config.yml`, replaces the rule files with those of the new
release and rewrites the router.

A command that tells you whether your project is behind arrives in a later release.
