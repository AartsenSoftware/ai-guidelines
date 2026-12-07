# Keep up to date

A project carries its own copy of the guidelines. `check` tells you when that copy is changed or
behind, and `update` brings it to the latest release.

## Versions

Each release has a version number such as 1.4.2. The part that changes says how soon a project
must follow:

| Release | What changed | What a project does |
|---|---|---|
| Major (2.0.0) | A rule a project must follow was added or tightened, a rule was locked, a harmful rule was removed, or `check` itself was fixed | Updates within the grace period of the release |
| Minor (1.5.0) | New or changed content that can wait: a new framework, new `should` rules, a new language | Updates when convenient |
| Patch (1.4.3) | The same rules in better words | Updates when convenient |

A major release is a *required* release. Its grace period is 7 days unless the release says
otherwise, and 0 days for an urgent one. Required changes are collected into scheduled major
releases, so they do not arrive every week. The [changelog](changelog.md) says what each release
changed and why.

Releases before 1.0.0 are the pilot: a required release before 1.0.0 only gives a warning, also
after its grace period. A required release from 1.0.0 on makes `check` fail once its grace period
is over, also for a project that is still on a 0.x version.

## Check the installation

`check` tells you whether the project's installation is intact and up to date. In Bash:

```sh
bash .ai-guidelines/ai-guidelines.sh check
```

In PowerShell:

```powershell
.ai-guidelines\ai-guidelines.ps1 check
```

It changes nothing. It checks that:

- the installed files are the ones the installer wrote, compared with the checksums in
  `lock.json`. Rules for your project go in `config.yml` as overrides, not into the rule files;
- `config.yml` is valid, and its overrides name existing rules that are not locked, each with a
  reason;
- the router in `AGENTS.md` is what `config.yml` gives, so a change to the configuration that
  changes the router was applied;
- the installed version is not behind. It downloads the release list of the latest release
  (`releases.tsv`); pass `--releases PATH` to read a copy on disk instead.

| Situation | Result | Exit code |
|---|---|---|
| On the latest version | Passes | 0 |
| Behind on a minor or patch release | Warning, with the age of the installed version | 0 |
| Behind on a required release, inside its grace period | Warning, with the date the grace period ends | 0 |
| Behind on a required release before 1.0.0, grace period over | Warning, with the reason | 0 |
| Behind on a required release from 1.0.0 on, grace period over | Error, with the reason and the update command | 1 |
| Installed files changed, missing or added | Error | 2 |
| Invalid configuration or override, the router not applied, or its markers damaged | Error | 2 |
| Release list cannot be downloaded or read | Warning: "could not check for a newer release" | 0 |

The exit codes let any CI system run `check`; see [CI](ci.md).

## Update

In Bash:

```sh
bash .ai-guidelines/ai-guidelines.sh update
```

In PowerShell:

```powershell
.ai-guidelines\ai-guidelines.ps1 update
```

`update` installs the latest release with the project's `config.yml`: it replaces the rule files
with those of the new release, rewrites the router and says which version it moved from and to.
It takes `--version` and `--from` as the installer does; to change the languages, frameworks or
agents, edit `config.yml`. An `AGENTS.md` or `CLAUDE.md` with Windows line endings keeps them.

It restores rule files that were edited by hand, so put project-specific changes in `config.yml`
as [overrides](customise.md). When an override names a rule that the new release no longer has,
`update` stops and changes nothing; fix the override first. Running the installer again does the
same as `update`.

Review the change as any other: run `git diff`, read the [changelog](changelog.md) entries since
your version, and commit. On GitHub, a weekly workflow can open this pull request for you; see
[CI](ci.md#update-pull-requests).

## Check before every push

When your project has no CI check, each developer can let Git run `check` before every push.
In Bash:

```sh
bash .ai-guidelines/ai-guidelines.sh hook
```

In PowerShell:

```powershell
.ai-guidelines\ai-guidelines.ps1 hook
```

`hook` writes a `pre-push` hook into the clone's hooks folder, or the folder that
`core.hooksPath` names. Git does not push hooks, so each developer chooses this for their own
clone. The hook applies to every worktree of that clone, and to every clone that shares the same
`core.hooksPath`; `hook --remove` removes it for all of them. A push stops when `check` fails;
`git push --no-verify` skips the hook once.

One hook checks one installation. In a repository with installations in several folders, the
hook checks the one `hook` was last run from. The hook runs `check` with Bash, also on Windows,
where Git for Windows provides it.

`hook` replaces a hook it wrote before. If the clone has a `pre-push` hook that another tool or
a person wrote, `hook` leaves it alone and stops. Add this line to that hook instead, or to the configuration of a hook manager such as Husky or Lefthook:

```sh
bash .ai-guidelines/ai-guidelines.sh check
```

Git runs hooks in the top folder of the repository; for a project in a subfolder, change to
that folder first.
