---
id: BASE-SEC
dimension: base
title: Security and operations
load-when: Handling secrets, credentials, user input or deployment configuration
---

# Security and operations

## Secrets

- **BASE-SEC-001** (must, locked): Keep secrets out of source control; load them from the environment or a secret store.

## Input

- **BASE-SEC-002** (must): Treat all external input as untrusted and validate it at the boundary.

## Logging

- **BASE-SEC-003** (should): Log security-relevant events without recording secrets or personal data.
