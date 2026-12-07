# AI Guidelines

One set of rules for coding agents, review agents and developers. The rules are written once, in
a neutral format, and work with any popular coding agent.

!!! note "Status: pilot"
    The rules are being written from scratch for Aartsen. Until they are, the rule files in the
    repository hold boilerplate: six base files, nine languages (Python, TypeScript, Go, C#,
    Rust, Java, Bash, HTML, CSS) and five frameworks (Django, FastAPI, React, Express, Spring
    Boot), each with one placeholder rule. The
    guidelines install and update with a Bash or a PowerShell script. It works with Codex, Claude Code and
    other agents that read `AGENTS.md`; the [project plan](PLAN.md) shows what comes when.

## Who this is for

| You are | Start with |
|---|---|
| Setting up a project | [Get started](get-started.md) |
| Keeping a project up to date, or checking it in CI | [Keep up to date](keep-up-to-date.md) and [CI](ci.md) |
| A developer in a project that uses the guidelines | [Concepts](concepts.md), then the [rules](rules/index.md) |
| Adapting a rule that does not fit your project | [Customise](customise.md) |
| A reviewer, human or agent | The [rules](rules/index.md); cite them by ID |
| Someone who wants to add or change a rule | [How to contribute](contributing.md) and the [rule style guide](rule-style-guide.md) |
| An external collaborator | [Concepts](concepts.md); the same rules apply to your work |

## The idea in three points

1. **Agents load only what the task needs.** A short, always-loaded block tells the agent which
   rule file to read for the work at hand. Loading every rule at once makes agents follow none of
   them well.
2. **Every rule lives in exactly one place.** Universal rules are in the base files, a language
   file adds only what is specific to that language, and a framework file does the same for its
   language.
3. **Rules are installed into each project.** A project carries a pinned copy, so every agent and
   every contributor sees the same rules, and a check reports when the copy is out of date.

[Concepts](concepts.md) explains each point.
