# Contributing

Changes to these guidelines reach every project that installs them. The process below keeps the
rules consistent and reviewable.

## Proposing a change

1. Open an issue that describes the problem the rule solves, or the problem with an existing rule.
2. Open a pull request once the direction is agreed. Small corrections can skip the issue.

A maintainer reviews every pull request. Changes to `must` rules need particular care, because
they force every project to update.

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

The same checks run on every pull request, on Linux and on Windows. The installer tests run
`install.sh` under Bash and `install.ps1` under PowerShell, and skip the ones your machine does
not have. The two installers must give the same result, so change them together.

To preview the documentation site after changing a page:

```sh
python -m pip install -e "tools[docs]"
aig site && zensical serve
```

## Changelog and versions

Add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) and say which bump the change needs:

| Bump | When |
|---|---|
| Major | Every project must update: a `must` rule added or tightened, a harmful rule removed |
| Minor | New or changed content that can wait |
| Patch | Wording, typos, examples |

## Licence of contributions

By contributing you agree that your contribution is licensed under the licences of this
repository: MIT for scripts and tooling, CC BY 4.0 for rule text.
