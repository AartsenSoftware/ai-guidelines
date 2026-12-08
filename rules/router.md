## AI guidelines {{version}}

This project follows the organisation's AI guidelines. The rules are in `.ai-guidelines/rules/`.

**Before you start work, read every file below whose condition matches the task, and follow it.**
Do not read files that do not match. Read a file again when the task changes.

Whatever the task, follow this rule, unless a project override below waives or replaces it:

- {{BASE-ARCH-002}}

| When | Read first |
|---|---|
{{routes}}

### How the rules work

- Every rule has an ID such as `PY-ERR-001`. Cite the ID when you apply or discuss a rule.
- `must` rules are required. `should` rules are expected: if you deviate, state the rule ID and
  the reason in your summary. `may` rules are permitted options.
- A framework file takes precedence over its language file, and a language file over a base
  file, for `should` and `may` rules. A `must` rule always stands.
- A rule may link to reference material with examples. Read it only when you need it.

### Project overrides

These take precedence over the rule files. A locked rule cannot be overridden.

{{overrides}}
