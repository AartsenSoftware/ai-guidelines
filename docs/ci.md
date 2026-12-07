# CI

Run `check` in the project's CI, so a pull request that edits a rule file, adds an invalid
override or leaves the router in `AGENTS.md` out of sync with the configuration fails before it
is merged, and the team hears
about new releases. `check` is part of every installation and needs only Bash and the usual Unix
tools, so any CI system can run it. What it checks and its exit codes are on
[Keep up to date](keep-up-to-date.md#check-the-installation).

## GitHub

This repository has two reusable workflows that run the project's own copy of the scripts:

- **check.yml** runs `check` on pull requests and pushes, and fails when `check` fails. Warnings,
  such as a newer release, show as annotations and in the job summary.
- **update.yml** runs `update` on a schedule. When that changes anything, it opens a pull
  request with the changes.

Add this file to the project as `.github/workflows/ai-guidelines.yml`:

```yaml
name: AI guidelines

on:
  pull_request:
  push:
    branches: [main]
  schedule:
    - cron: "17 6 * * 1" # Mondays at 06:17 UTC
  workflow_dispatch:

permissions:
  contents: read

jobs:
  check:
    if: github.event_name == 'pull_request' || github.event_name == 'push'
    uses: AartsenSoftware/ai-guidelines/.github/workflows/check.yml@v0.1.0

  update:
    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'
    uses: AartsenSoftware/ai-guidelines/.github/workflows/update.yml@v0.1.0
    permissions:
      contents: write
      pull-requests: write
```

To block merging when `check` fails, make the check a required status check in the branch
protection rules or rulesets of the default branch. Its name is `check / AI guidelines check`.

The `@v0.1.0` at the end of `uses` pins the workflows to a release. They only start the project's
own scripts, so they rarely change; the changelog says when a release changes them. A team that
pins every action by commit can use the commit of the release tag instead.

When the repository is a mirror of one hosted elsewhere, changes arrive as pushes and not as pull
requests. Leave out `branches: [main]` to check every pushed branch. The check then reports after
the push; it cannot stop it.

### Update pull requests

Each run of the `update` job runs `update` in the project. When that changes no file, the run
ends there. Otherwise it commits the change in a branch of its own, `ai-guidelines/update`, and
opens a pull request into the branch the workflow ran on. The pull request shows:

- the version it moves from and to, or that it restores the files of the installed version when
  they were edited by hand;
- what `check` said before the update, such as the date a required release is due;
- a changelog excerpt, or a link to the changelog.

A later run replaces the branch and updates the same pull request, so there is at most one.

Two settings matter:

- **GitHub must allow Actions to create pull requests**: in the repository or organisation
  settings, under Actions, General, Workflow permissions, select *Allow GitHub Actions to create
  and approve pull requests*.
- **Checks on the update pull request.** A pull request opened with the workflow's default token
  starts the project's pull request workflows only after someone with write access selects
  *Approve workflows to run* on it. To have them run at once, give the workflow a token of a
  GitHub App or a user, as the `token` secret. Add this to the `update` job:

  ```yaml
      secrets:
        token: ${{ secrets.AI_GUIDELINES_TOKEN }}
  ```

  The token needs permission to push branches and to create pull requests in the repository.

The update pull request restores rule files that were edited by hand. Put project rules in
`config.yml` as [overrides](customise.md) instead.

### Options

Both workflows take these inputs, under `with:` in the job:

| Input | Workflow | Default | Meaning |
|---|---|---|---|
| `working-directory` | both | `.` | The folder of the project in the repository, where `.ai-guidelines` is |
| `version` | update | the latest | The version to update to |
| `branch` | update | `ai-guidelines/update` | The branch of the update pull request |

The update branch belongs to one update pull request alone, and each run replaces it. Give each
project folder, and each branch the workflow runs on, an update branch of its own. The workflow
refuses the branch it runs on and the default branch. A repository with projects in several
folders calls each workflow once per folder, each with its own `working-directory` and, for
updates, its own `branch`:

```yaml
jobs:
  check-api:
    uses: AartsenSoftware/ai-guidelines/.github/workflows/check.yml@v0.1.0
    with:
      working-directory: services/api
  check-web:
    uses: AartsenSoftware/ai-guidelines/.github/workflows/check.yml@v0.1.0
    with:
      working-directory: services/web
```

## Other CI systems

Run `bash .ai-guidelines/ai-guidelines.sh check` in a job, in the project's folder. Every exit
code other than 0 fails the job. The job needs `bash` and the standard Unix tools, among them
`find`, `mktemp`, `sort`, `date`, and `sha256sum` or `shasum`. BusyBox provides the tools
`check` needs, including `sha256sum`. To check for a
newer release it also needs `curl` and network access; without them, `check` warns that it could
not check for a newer release, and still checks the installation.

On Windows build agents, run `.ai-guidelines\ai-guidelines.ps1 check` in PowerShell instead.

### GitLab CI

In `.gitlab-ci.yml`:

```yaml
ai-guidelines:
  image: alpine:3
  before_script:
    - apk add --no-cache bash curl
  script:
    - bash .ai-guidelines/ai-guidelines.sh check
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```

### Azure Pipelines

In `azure-pipelines.yml`, or as a step of an existing job:

```yaml
pool:
  vmImage: ubuntu-latest

steps:
  - checkout: self
  - script: bash .ai-guidelines/ai-guidelines.sh check
    displayName: AI guidelines check
```

For pull requests in Azure Repos, add the pipeline as a build validation in the branch policy of
the default branch.

### Jenkins

In the `Jenkinsfile` of a declarative pipeline:

```groovy
stage('AI guidelines') {
    steps {
        sh 'bash .ai-guidelines/ai-guidelines.sh check'
    }
}
```

On a Windows agent, use `pwsh '.ai-guidelines/ai-guidelines.ps1 check'` instead.

### Updates outside GitHub

There is no ready-made update job for other systems. Run `update` when `check` reports a newer
release, review the change and open a merge request as for any other change; see
[Keep up to date](keep-up-to-date.md#update).

## Without CI

Each developer can let Git run `check` before every push; see
[Check before every push](keep-up-to-date.md#check-before-every-push).
