---
id: BASE-ARCH
dimension: base
title: Architecture and design
load-when: Designing, structuring or refactoring code, services or command-line tools
---

# Architecture and design

## Design principles

- **BASE-ARCH-001** (should): Give each function and class a single responsibility, so that it has only one reason to change.
- **BASE-ARCH-002** (should): Extend behaviour by adding code, such as a new strategy, instead of modifying existing code with another `if`/`else` branch per case.
- **BASE-ARCH-003** (must): Make subtypes substitutable for their base types without breaking the contract of the type they extend.
- **BASE-ARCH-004** (should): Prefer several specific interfaces over one general interface, so that no implementer has to provide methods it does not use.
- **BASE-ARCH-005** (should): Depend on abstractions, not on concrete implementations.
  [Example](../reference/base/architecture-design.md#base-arch-005)
- **BASE-ARCH-006** (should): Inject dependencies from outside instead of constructing concrete implementations inside the class that uses them.
  [Example](../reference/base/architecture-design.md#base-arch-006)
- **BASE-ARCH-007** (should): Wire dependencies together at the application's entry point.
- **BASE-ARCH-008** (should): Avoid circular dependencies; break one by introducing an abstraction, merging the modules, extracting common code or using events.
- **BASE-ARCH-009** (should): Prefer composition over inheritance.
- **BASE-ARCH-010** (should): Use a factory to create objects when the caller should not have to specify the exact class.
- **BASE-ARCH-011** (should): Use a builder to construct complex objects step by step.
- **BASE-ARCH-012** (should): Use an observer (publish/subscribe) to notify several objects of a state change.
- **BASE-ARCH-013** (should): Use an adapter to make an incompatible interface, such as that of a legacy system, fit the one your code expects.

## Domain model and structure

- **BASE-ARCH-014** (should): Name code after the terminology of the business domain (ubiquitous language).
- **BASE-ARCH-015** (should): Give each domain model an explicit boundary (bounded context).
- **BASE-ARCH-016** (should): Compare entities by their identity (ID), not by their attributes.
- **BASE-ARCH-017** (should): Make value objects immutable.
- **BASE-ARCH-018** (should): Compare value objects by value.
- **BASE-ARCH-019** (must): Represent money with a decimal type or integer cents, never with floating point.
  [Example](../reference/base/architecture-design.md#base-arch-019)
- **BASE-ARCH-020** (should): Change the objects inside an aggregate only through its root entity.
- **BASE-ARCH-021** (should): Access persistence through repository abstractions that the domain depends on.
- **BASE-ARCH-022** (should): Keep UI, API controllers and input validation in the presentation layer, use cases and transaction boundaries in the application layer, business logic in the domain layer, and database, external API and file system access in the infrastructure layer.
- **BASE-ARCH-023** (should): Let domain code depend on ports (interfaces) and put technology-specific implementations in adapters.
  [Example](../reference/base/architecture-design.md#base-arch-023)
- **BASE-ARCH-024** (should): Organize code by feature (business capability), not by technical layer.
- **BASE-ARCH-025** (should): Give each module or package one concept; do not mix unrelated concerns in it.
- **BASE-ARCH-026** (should): Write an architecture decision record (ADR) in `docs/architecture/adr/` for each decision that is expensive to reverse, cross-cutting, or a choice between real alternatives that a future reader will question.
- **BASE-ARCH-027** (must): Number ADRs sequentially and never reuse a number, including the number of a Rejected ADR.
- **BASE-ARCH-028** (should): Name ADR files `NNNN-title-with-dashes.md` and title each ADR with a short noun phrase, such as `ADR-0007: Use PostgreSQL for Orders`.
- **BASE-ARCH-029** (should): Write each ADR with the sections Status, Context, Decision, Consequences, Alternatives Considered and Related.
  [Example](../reference/base/architecture-design.md#base-arch-029)
- **BASE-ARCH-030** (should): Once an ADR is Accepted, change only its Status line; to revise the decision, write a new ADR that supersedes it and link the two ADRs to each other.
- **BASE-ARCH-031** (should): Commit an ADR in the same pull request as the change it governs, with status Proposed during review and Accepted when merged.
- **BASE-ARCH-032** (should): When a change contradicts an Accepted ADR, draft a superseding ADR for human review instead of silently diverging from the recorded decision.

## Tracer bullets

- **BASE-ARCH-033** (should): When building a new system with unfamiliar technology, with uncertain architecture or integration, or with distributed services, build a minimal end-to-end implementation (tracer bullet) first and add features afterwards.
  [Example](../reference/base/architecture-design.md#base-arch-033)
- **BASE-ARCH-034** (must): Keep a tracer bullet minimal instead of making it complex.
- **BASE-ARCH-035** (must): Write tracer bullet code at production quality, not as throwaway code.
- **BASE-ARCH-036** (must): Make a tracer bullet touch every layer of the system.
- **BASE-ARCH-037** (must): Test a tracer bullet end to end.

## Services and processes

- **BASE-ARCH-038** (should): Deploy every environment from one codebase in revision control, instead of separate repositories, environment branches or copied files.
- **BASE-ARCH-039** (should): Use the same code path for local and third-party backing services.
- **BASE-ARCH-040** (should): Run the application as stateless processes that share nothing, and keep persistent data in backing services.
  [Example](../reference/base/architecture-design.md#base-arch-040)
- **BASE-ARCH-041** (should): Store uploaded files in object storage, not on the local disk.
- **BASE-ARCH-042** (should): Make the application self-contained and export its service by binding to a port, instead of relying on a pre-installed web server such as Apache or Nginx.
- **BASE-ARCH-043** (should): Read the listening port from configuration, for example `PORT`, instead of hardcoding it.
- **BASE-ARCH-044** (should): Scale out by running more process instances, not by using bigger instances.
- **BASE-ARCH-045** (should): Split the workload into process types, such as web, worker and scheduler, instead of one monolithic process.
- **BASE-ARCH-046** (should): Keep process startup fast.
- **BASE-ARCH-047** (should): Handle `SIGTERM` by finishing current requests, closing connections and flushing logs before exiting.
  [Example](../reference/base/architecture-design.md#base-arch-047)
- **BASE-ARCH-048** (should): Make operations idempotent, so that they are safe to re-run after a process stops.
- **BASE-ARCH-049** (should): Use the same backing services in development as in production, instead of substitutes such as SQLite for PostgreSQL or mocks for real services.
- **BASE-ARCH-050** (should): Automate the setup of development environments, for example with `docker-compose`, instead of setting them up by hand.

## Machine learning systems

- **BASE-ARCH-051** (should): Separate data loading, feature engineering, model training and model serving into distinct components and bounded contexts.
- **BASE-ARCH-052** (should): Serve features from a feature store with a low-latency online store for serving and an offline store for training.
- **BASE-ARCH-053** (should): Select the training data version through configuration.
- **BASE-ARCH-054** (should): Release model artifacts as immutable releases.
- **BASE-ARCH-055** (should): Set the model version in use through environment variables.
- **BASE-ARCH-056** (must): Never keep prediction history in process memory; store it in a database.
- **BASE-ARCH-057** (should): Log every prediction with its model version, latency and confidence to stdout.
- **BASE-ARCH-058** (should): Roll out new models gradually with A/B testing.
- **BASE-ARCH-059** (should): Run automated model retraining as an admin process.

## Refactoring

- **BASE-ARCH-060** (should): Keep external behaviour unchanged when refactoring.
- **BASE-ARCH-061** (should): Refactor in tiny, incremental steps of seconds to minutes each.
- **BASE-ARCH-062** (should): Run the tests after every refactoring step.
- **BASE-ARCH-063** (should): Check that a refactoring does not increase lines of code, cyclomatic complexity or coupling, does not reduce cohesion, and keeps test coverage the same or higher.
- **BASE-ARCH-064** (must): Never mix refactoring and feature work in the same step; refactor first, then add the feature.
- **BASE-ARCH-065** (must): Apply one refactoring at a time.
- **BASE-ARCH-066** (should): Tidy the code that a feature will touch before implementing the feature.
- **BASE-ARCH-067** (should): Refactor when fixing a bug, during code review and in scheduled cleanup sessions.
- **BASE-ARCH-068** (should): Tolerate duplicated code at its second occurrence and remove the duplication at the third.
- **BASE-ARCH-069** (must): Do not refactor code that is about to be deleted.
- **BASE-ARCH-070** (must): Do not refactor under extreme time pressure.
- **BASE-ARCH-071** (must): Do not refactor code without tests; first write characterization tests that document its current behaviour.
- **BASE-ARCH-072** (must): Do not refactor an unstable system; stabilize it first.
- **BASE-ARCH-073** (should): Before refactoring, make sure that integration tests cover the critical paths.
- **BASE-ARCH-074** (should): Before refactoring, make sure that all tests pass.
- **BASE-ARCH-075** (should): Understand the behaviour of code before refactoring it.
- **BASE-ARCH-076** (should): Use the IDE's automated refactorings, such as rename, extract, inline, move and change signature, instead of editing by hand.
- **BASE-ARCH-077** (should): Use guard clauses instead of nested conditionals.
  [Example](../reference/base/architecture-design.md#base-arch-077)
- **BASE-ARCH-078** (should): Use one naming pattern for operations of the same kind.
- **BASE-ARCH-079** (should): Order methods top to bottom in reading order, like a newspaper.
- **BASE-ARCH-080** (should): Put a complex condition or expression in an explaining variable with a meaningful name.

## Code smells

- **BASE-ARCH-081** (should): Extract a class when a class is longer than 200 lines.
- **BASE-ARCH-082** (should): Introduce a parameter object when a function takes more than three or four parameters or a group of parameters always travels together.
- **BASE-ARCH-083** (should): Replace primitives that represent a domain concept with small objects.
- **BASE-ARCH-084** (should): Replace conditionals on a type code with polymorphism.
- **BASE-ARCH-085** (should): Move fields that are only set in certain circumstances into a class of their own.
- **BASE-ARCH-086** (should): Replace inheritance with delegation when a subclass uses only a small part of its parent.
- **BASE-ARCH-087** (should): Give classes that serve the same purpose the same interface.
- **BASE-ARCH-088** (should): Move methods and fields so that one change does not require edits across many classes.
- **BASE-ARCH-089** (should): When a comment explains what code does, extract a method or rename instead.
- **BASE-ARCH-090** (should): Remove abstractions that were added for needs that might arise someday.
- **BASE-ARCH-091** (should): Inline a class that does not do enough to justify itself.
- **BASE-ARCH-092** (should): Move behaviour into classes that only hold fields, getters and setters.
- **BASE-ARCH-093** (should): Move a method or field to the class that uses it more than its own.
  [Example](../reference/base/architecture-design.md#base-arch-093)
- **BASE-ARCH-094** (should): Hide delegates so that clients do not call message chains such as `a.getB().getC().getD()`.
- **BASE-ARCH-095** (should): Call the delegate directly when a class mostly delegates.
- **BASE-ARCH-096** (should): Move methods or extract a class when two classes are too tightly coupled to each other's internals.
- **BASE-ARCH-097** (should): Collapse parallel inheritance hierarchies, where adding a class to one requires adding a class to the other, by moving methods.
- **BASE-ARCH-098** (should): Introduce a local extension when a library class lacks a method you need.
- **BASE-ARCH-099** (should): Split a method that both returns a value and changes state into a query and a modifier.
- **BASE-ARCH-100** (should): Return a read-only view of a collection field and provide methods to add and remove elements.
- **BASE-ARCH-101** (should): Remove parameters that a method does not use.

## Command-line tools

- **BASE-ARCH-102** (should): Infer what the tool can work out instead of making users configure it, and give every option a sensible default.
  [Example](../reference/base/architecture-design.md#base-arch-102)
- **BASE-ARCH-103** (should): Auto-detect context such as the project root and the environment.
- **BASE-ARCH-104** (should): Keep the simplest usage free of options and offer advanced options progressively.
- **BASE-ARCH-105** (should): Give every command built-in help with a description and examples.
- **BASE-ARCH-106** (should): When the user names something that does not exist, list the valid choices and suggest the closest match.
- **BASE-ARCH-107** (should): Let users customize behaviour through hooks without modifying the tool.
- **BASE-ARCH-108** (should): Split a tool into focused commands that can be composed, instead of one command with a flag for every step.
- **BASE-ARCH-109** (should): Write output that works in pipes with other tools.
- **BASE-ARCH-110** (should): Support several output formats, such as table, JSON and CSV.
- **BASE-ARCH-111** (should): Write error messages that explain the problem, its context and possible solutions.
  [Example](../reference/base/architecture-design.md#base-arch-111)
- **BASE-ARCH-112** (should): Show progress for long-running operations.
