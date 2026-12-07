# Security

The files in this repository become instructions for AI agents in many projects. A malicious or
careless change can therefore affect all of them.

## What to report

- Rule text that makes an agent leak data, fetch from the network, weaken security controls or
  ignore other rules.
- Hidden or misleading content in rule files.
- Weaknesses in the installer, the `check` command or the release process that would let someone
  deliver altered rules to a project.
- Vulnerabilities in the tooling under `tools/`.

## How to report

Use GitHub's private vulnerability reporting: open the **Security** tab of this repository and
choose **Report a vulnerability**. Please do not open a public issue for a security problem.

## How changes reach a project

- **Review.** Every change to `main` goes through a pull request that the other maintainer
  approves after its last push, and the lint, test and site checks must pass. Nobody can push to
  `main` directly, rewrite its history or delete it.
- **Checks on the rule text.** The linter refuses characters a reviewer cannot see (E050), and
  text that makes an agent fetch from the network, read credentials or set other rules aside
  (E070); see the [rule style guide](docs/rule-style-guide.md#11-the-linter).
- **Releases.** Only administrators can create a release tag, and no one can move or delete one.
  The maintainers publish releases only through the Release workflow, from a tag on `main`; it
  attests that it built the assets from the tagged commit, and checks those attestations after
  publishing. Releases are immutable: their assets cannot be replaced.
- **Installation.** The installer checks the release archive against its published checksum, and
  `lock.json` records the version, the commit and a checksum of each installed file, which
  `check` compares.
- **Workflows.** Every action is pinned to a commit, and Dependabot proposes updates.

## Verify a release

You can check with the [GitHub CLI](https://cli.github.com/) that
a file belongs to a release of this repository, and that the Release workflow built it from the
commit of that release's tag on a GitHub-hosted runner. For `install.sh` of version 1.2.0:

```sh
gh release download v1.2.0 --repo AartsenSoftware/ai-guidelines --pattern install.sh
gh release verify-asset v1.2.0 install.sh --repo AartsenSoftware/ai-guidelines
gh attestation verify install.sh --repo AartsenSoftware/ai-guidelines \
  --signer-workflow AartsenSoftware/ai-guidelines/.github/workflows/release.yml \
  --source-ref refs/tags/v1.2.0 --deny-self-hosted-runners
```

The same works for `install.ps1`, the release archive `ai-guidelines.tar.gz` and the release
list. The installers do not need the GitHub CLI and do not run these checks themselves.

## Supported versions

Security fixes are released as a new version. Projects are expected to run the latest major
version; see the versioning section of the [project plan](docs/PLAN.md).
