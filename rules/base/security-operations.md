---
id: BASE-SEC
dimension: base
title: Security and operations
load-when: Handling secrets, authentication, external input, dependencies or deployment configuration
---

# Security and operations

## Secrets

- **BASE-SEC-001** (must, locked): Never commit passwords, tokens, keys or connection strings to source control; load them from the environment or a secret store.
- **BASE-SEC-002** (must, locked): Never write secrets or personal data to logs, error messages or commit messages.
- **BASE-SEC-003** (must): Rotate a secret that was committed or logged; removing it from the history is not enough.

## Input and output

- **BASE-SEC-004** (must, locked): Treat everything that enters the process from outside as untrusted, and validate it at the boundary before use.
- **BASE-SEC-005** (must, locked): Build database queries, shell commands and file paths with the platform's parameter or escaping mechanism, never by joining strings with input.
- **BASE-SEC-006** (must): Encode data for the context it is rendered in, such as HTML, before returning it to a client.

## Authentication and authorisation

- **BASE-SEC-007** (must, locked): Enforce authorisation on the server for every request; never rely on the client to hide or block an action.
- **BASE-SEC-008** (must): Use a maintained library for cryptography, password hashing and session handling; never write your own.
- **BASE-SEC-009** (should): Give code, services and credentials the least privilege they need.

## Dependencies

- **BASE-SEC-010** (must): Add dependencies only from the ecosystem's official registry, pinned through the project's lockfile.
- **BASE-SEC-011** (should): Check that a dependency is maintained and that its licence fits the project before adding it.
- **BASE-SEC-012** (must): Do not add or keep a dependency version with a known vulnerability of high or critical severity.

## Operations

- **BASE-SEC-013** (must, locked): Never disable or bypass a security control, such as TLS verification, authentication, access checks or a security scanner, to make something work.
- **BASE-SEC-014** (should): Fail closed: deny the action when a security check cannot be completed.
- **BASE-SEC-015** (should): Log sign-ins, permission changes and denied access with who, what and when.
- **BASE-SEC-016** (must): Keep debug modes, verbose error output and default credentials out of production configuration.
