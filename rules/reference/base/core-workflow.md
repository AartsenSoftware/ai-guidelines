# Core workflow: reference

Rationale and examples for the rules in [`core-workflow.md`](../../base/core-workflow.md).

## BASE-FLOW-002

A refactoring changes the structure of code without changing what it does. A reviewer checks a
refactoring by confirming that behaviour stayed the same, and checks a behaviour change by
confirming that the new behaviour is right. In one commit, neither check is possible: a renamed
function and a fixed condition hide each other in the diff. Separate commits also let a team
revert a behaviour change without losing the refactoring that came before it.

The commits can be in the same pull request. Make the refactoring first, so the behaviour change
lands on code that is already shaped for it.

Bad, one commit:

```text
Fix rounding of invoice totals

- rename calc() to calculate_total()
- move tax logic into TaxRule
- round half up instead of half even
```

Good, two commits:

```text
Refactor: Move Function `apply_tax` into `TaxRule`; Rename Function `calc` to `calculate_total`
```

```text
Round invoice totals half up
```

`calc` is internal to the module. If it were part of a published interface, the rename would be a
change in behaviour under BASE-ARCH-003. `Rename Function` is the catalog's alias for
`Change Function Declaration`.

The rule applies when the task creates commits. A task that only produces a patch or a pull
request suggestion does not have to create commits for it.

## BASE-FLOW-003

The names in the catalog are a shared vocabulary: `Extract Function` tells a reviewer what to
expect in the diff, and that nothing else should be in it. Use the names of the 2nd edition
(2018). The 1st edition used other names for some refactorings, such as `Extract Method` for what
is now `Extract Function`.

A commit can name more than one refactoring:

```text
Refactor: Extract Function `parse_header` from `read_file`; Inline Variable `tmp`
```

Common names: `Extract Function`, `Inline Function`, `Extract Variable`, `Rename Variable`,
`Change Function Declaration`, `Introduce Parameter Object`, `Move Function`, `Move Field`,
`Extract Class`, `Replace Primitive with Object`, `Decompose Conditional`,
`Replace Nested Conditional with Guard Clauses`, `Replace Conditional with Polymorphism`,
`Split Phase`, `Split Loop`, `Replace Loop with Pipeline`, `Remove Flag Argument`.

## BASE-FLOW-004

A code smell is a sign that a refactoring may help, not a defect. Naming it keeps a review finding
short, and pairing it with the refactoring that removes it makes the finding actionable:

```text
Feature Envy: `Invoice.discount()` reads five fields of `Customer` and none of its own.
Move Function to `Customer`.
```

The smells of the 2nd edition: `Mysterious Name`, `Duplicated Code`, `Long Function`,
`Long Parameter List`, `Global Data`, `Mutable Data`, `Divergent Change`, `Shotgun Surgery`,
`Feature Envy`, `Data Clumps`, `Primitive Obsession`, `Repeated Switches`, `Loops`,
`Lazy Element`, `Speculative Generality`, `Temporary Field`, `Message Chains`, `Middle Man`,
`Insider Trading`, `Large Class`, `Alternative Classes with Different Interfaces`, `Data Class`,
`Refused Bequest`, `Comments`.

Naming a smell does not oblige anyone to remove it. A smell in code outside the task is reported,
not fixed; see BASE-ARCH-002.
