# Contributing

Changes to these guidelines reach every project that installs them. The process below keeps the
rules consistent and reviewable.

## Proposing a change

1. Open an issue that describes the problem the rule solves, or the problem with an existing rule.
2. Open a pull request once the direction is agreed. Small corrections can skip the issue.

A maintainer reviews every pull request, and `main` accepts it only with the approval of a
maintainer who did not write it and with the lint and site checks passing. The approval must
come after the last push, from someone other than the one who pushed it: the author pushes the
fixes a review asks for, and a new push needs a new approval. Changes to `must` rules need
particular care, because they force every project to update.

This repository is public. Set your own name and email in Git before you commit:

```sh
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Without them, Git makes an identity from your user name and your machine's host name, which can
be an internal one.

## Writing rules

Follow the [rule style guide](docs/rule-style-guide.md). In short:

- Put the rule in the most general file where it is true: base, then language, then framework.
- One requirement per rule, written as an instruction a reviewer can check.
- Refer to other rules by ID; never repeat them.
- Put examples and rationale in `rules/reference/`.

## Checking your change

```sh
python -m venv .venv
. .venv/bin/activate              # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e "tools[dev]"

aig lint                          # every file under rules/
cd tools && python -m pytest      # the tooling and the installers
```

The tests do not name rules: they take the rules they need from `rules/`, so you can add, change
and remove rules by hand without changing a test. They need a Python file with at least two
unlocked rules, one of them a `must` rule, and a router that quotes a rule.

The same checks run on every pull request, on Linux and on Windows. The installer tests run
`install.sh` under Bash and `install.ps1` under PowerShell, and skip the ones your machine does
not have. The two installers must give the same result, so change them together.

To preview the documentation site after changing a page:

```sh
python -m pip install -e "tools[docs]"
aig site && zensical serve
```

## Load test

The tests above check the files the installer writes, not whether a coding agent reads the right
rules. `aig load-test` checks that: it lets real coding agents do the tasks in
[tests/load/cases.toml](tests/load/cases.toml) in a copy of the sample project, with a release
built from your working tree installed. It checks:

- which rule files each agent read before its first edit;
- which files it changed, and what its diff adds;
- whether the project's tests still pass.

```sh
aig load-test                                # every case, with Codex and with Claude Code
aig load-test --agent claude --case docs     # one agent, one case
```

What it needs:

- Linux with [bubblewrap](https://github.com/containers/bubblewrap) (`bwrap`). Three things run
  in a bubblewrap sandbox: Claude Code, the project's tests, and the Git commands that read the
  result. The sandbox hides your home directory and passes a minimal environment. It can write only
  to the copy of the sample project, and Claude Code also to its load-test profile. The tests and
  Git run without network; Claude Code's commands can reach the network. Codex runs in its own
  `workspace-write` sandbox.
- The command-line tool of each agent you select (`codex`, `claude`). A run with `--agent` needs
  only that agent's tool. Codex uses your usual sign-in. Claude Code uses a profile of its own,
  so that the commands it runs cannot reach your usual profile. Sign it in once:

  ```sh
  CLAUDE_CONFIG_DIR=~/.config/aig/load-test-claude claude auth login
  ```
- `uv`, or a Python that can create a virtual environment with pip, to install the sample
  project's dependencies.

Each run costs money and takes several minutes, so it is not part of the pull request checks. Run
it before a release that changes any of these:

- the router;
- a `load-when`;
- the globs of a file;
- what the installer writes for an agent.

The results go to `~/.cache/aig-load-test/<time>/`, including each agent's events and diff, and
`summary.md` lists them. Agents do not always behave the same, so look at a failed case before you
change a rule because of it.

## Changelog and versions

Add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) and say which bump the change needs:

| Bump | When |
|---|---|
| Major | Every project must update: a `must` rule added or tightened, a harmful rule removed |
| Minor | New or changed content that can wait |
| Patch | Wording, typos, examples |

### Making a release

A release is a pull request that sets the new version, followed by a tag on `main`:

1. Set [VERSION](VERSION) to the new version and rename "Unreleased" in the changelog to it.
2. Add the release at the end of [releases.json](releases.json), with the day you will tag it (in UTC).
   The `check` command reads this list from the latest release to tell projects that they are
   behind. Give a major release (before 1.0.0: a minor release that would have been major) a
   `mandatory` entry with a one-sentence `reason`, and `grace-days` when the grace period is not
   the default 7 days; use 0 for an urgent release. `aig release` refuses a list that does not
   match VERSION and the changelog headings, or a date after the build day.
3. After the merge, an administrator tags the merge commit
   (`git tag v1.2.0 && git push origin v1.2.0`). The Release workflow builds the release,
   attests its assets and publishes it with `releases.json` and `releases.tsv`. Never publish a
   release by hand: it would lack the attestations. The release is immutable: to correct one,
   publish a new version.

## Licence of contributions

By contributing you agree that your contribution is licensed under the licences of this
repository: MIT for scripts and tooling, CC BY 4.0 for rule text.
