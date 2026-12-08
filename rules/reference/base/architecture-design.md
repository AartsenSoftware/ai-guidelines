# Architecture and design: reference

Rationale and examples for the rules in
[`architecture-design.md`](../../base/architecture-design.md).

## BASE-ARCH-002

A refactoring outside the task makes the change bigger than the reviewer expects, mixes unrelated
risk into it, and conflicts with other work in the same code. Code the task changes or depends on
is fair game at any point in the task, also when the need only shows up halfway: if the feature
needs `Invoice` split before the new field fits, split it.

The rule is quoted in the router, so an agent sees it on every task, not only when it loads this
file.

In scope, for a task that adds a discount to invoices:

- `Extract Function` on the total calculation the discount changes.
- `Introduce Parameter Object` on a function the new code calls, to pass the discount.

Out of scope, so proposed to the user instead:

- Renaming variables in the unrelated `ShippingLabel` module the agent happened to read.
- `Replace Loop with Pipeline` throughout the package because the style looks dated.

## BASE-ARCH-003

A published interface has callers outside the change: other services, scripts, users, stored
files. Renaming a public function is a refactoring inside the repository and a breaking change
for everyone else. Treated as a change in behaviour, it goes through what such a change needs:
its own commit under BASE-FLOW-002, a changelog entry, and a deprecation path where the project
has one.

## BASE-ARCH-004

A refactoring is only safe if it keeps behaviour the same, and the tests are how that is shown. A
suite that fails before the refactoring cannot show it: a new failure is lost among the old
ones. Run the suite first; if it fails, fix it or report it before refactoring.

## BASE-ARCH-005

Tests that pin down current behaviour, also called characterization tests, record what the code
does now, right or wrong. They make a refactoring of untested code checkable. When such a test
exposes a bug, keep the test as it is, finish the refactoring, and fix the bug afterwards in a
commit of its own under BASE-FLOW-002.
