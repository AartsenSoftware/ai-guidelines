# Architecture and design: reference

Rationale and examples for the rules in
[`architecture-design.md`](../../base/architecture-design.md).

## BASE-ARCH-002

A refactoring outside the task makes the change bigger than the reviewer expects, mixes unrelated
risk into it, and conflicts with other work in the same code. Code the task changes or depends on
is fair game at any point in the task, also when the need only shows up halfway: if the feature
needs `Invoice` split before the new field fits, split it.

The rule is quoted in the router, so an agent sees it on every task, not only when it loads this
file. A project override that waives or replaces the rule still applies; the router says so next
to the quote.

In scope, for a task that adds a discount to invoices:

- `Extract Function` on the total calculation the discount changes.
- `Introduce Parameter Object` on a function the new code calls, to pass the discount.

Out of scope, so proposed to the user instead:

- Renaming variables in the unrelated `ShippingLabel` module the agent happened to read.
- `Replace Loop with Pipeline` throughout the package because the style looks dated.

## BASE-ARCH-003

A published interface has callers outside the change: other services, scripts, users, stored
files. Examples are a public API, a command-line option, a configuration key, an environment
variable and a file format. Renaming a public function is a refactoring inside the repository and
a breaking change for everyone else. Treated as a change in behaviour, it goes through what such a
change needs: a changelog entry, a deprecation path where the project has one, and, when the task
creates commits, a commit apart from any refactoring under BASE-FLOW-002.

## BASE-ARCH-004

A refactoring is only safe if it keeps behaviour the same, and the tests are how that is shown. A
suite that fails before the refactoring cannot show it: a new failure is lost among the old
ones. Run the suite first. If it fails or cannot be run, do not refactor: report the failure, and
make the change the task needs without the refactoring, or fix the suite first when that is part
of the task. Refactor once the suite passes.

A project without a suite gets a passing baseline from the tests of BASE-ARCH-005: write tests
that pin down the current behaviour of the code you will refactor, and run them before you start.

## BASE-ARCH-005

Tests that pin down current behaviour, also called characterization tests, record what the code
does now, right or wrong. They make a refactoring of untested code checkable. When such a test
exposes a bug, keep the test as it is and finish the refactoring. Fix the bug afterwards only if
the task covers it, and then keep the fix apart from the refactoring under BASE-FLOW-002 when the
task creates commits. Otherwise report the bug.
