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

## Supported versions

Security fixes are released as a new version. Projects are expected to run the latest major
version; see the versioning section of the [project plan](docs/PLAN.md).
