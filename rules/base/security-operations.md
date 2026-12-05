---
id: BASE-SEC
dimension: base
title: Security and operations
load-when: Handling secrets, authentication, external input, dependencies, configuration or deployment
---

# Security and operations

## Secrets

- **BASE-SEC-001** (must): Never commit secrets, API keys, passwords or tokens to source control.
- **BASE-SEC-002** (must): Never commit `.env` files; list them in `.gitignore`.
- **BASE-SEC-003** (should): Commit a `.env.example` template that lists every variable with a placeholder value.
  [Example](../reference/base/security-operations.md#base-sec-003)
- **BASE-SEC-004** (must): In production, store secrets in a secret management service, such as AWS Secrets Manager or Vault, instead of `.env` files.
  [Example](../reference/base/security-operations.md#base-sec-004)
- **BASE-SEC-005** (should): Use IAM roles instead of stored credentials when the platform supports them, including in CI/CD pipelines.
  [Example](../reference/base/security-operations.md#base-sec-005)
- **BASE-SEC-006** (should): Use separate credentials and secrets for each environment.
  [Example](../reference/base/security-operations.md#base-sec-006)
- **BASE-SEC-007** (should): Rotate secrets every 30 to 90 days.
- **BASE-SEC-008** (should): Log access to secrets for auditing.
- **BASE-SEC-009** (must): Do not transmit secrets in URLs.

## Input and output

- **BASE-SEC-010** (must): Validate all external input at system boundaries, including user-provided data, file uploads and paths, URL parameters, form submissions, API requests and configuration files.
- **BASE-SEC-011** (must): Sanitize external input before processing it.
- **BASE-SEC-012** (should): Validate input against allowlists, not blocklists.
- **BASE-SEC-013** (should): Check the type, format, length and range of input values.
- **BASE-SEC-014** (should): Prevent path traversal when input is used in file paths.
- **BASE-SEC-015** (should): Use parameterized queries or prepared statements for database access.
- **BASE-SEC-016** (should): Use ORMs that handle escaping.
- **BASE-SEC-017** (must): Never concatenate user input into commands.
- **BASE-SEC-018** (should): Escape output for the context in which it is rendered.
- **BASE-SEC-019** (should): Use the framework's built-in protections against cross-site scripting.
- **BASE-SEC-020** (should): Protect against cross-site request forgery with CSRF tokens, origin header checks and the `SameSite` cookie attribute.
- **BASE-SEC-021** (must): Require re-authentication for sensitive operations.
- **BASE-SEC-022** (should): Configure an explicit CORS policy.
- **BASE-SEC-023** (must): In production, implement rate limiting.

## Authentication and authorization

- **BASE-SEC-024** (must): Require authentication on every entry point that is reachable over a network, MVPs included; only an entry point that must be public may go without.
  [Example](../reference/base/security-operations.md#base-sec-024)
- **BASE-SEC-025** (must): Implement basic authorization in every project, MVPs included: decide which users may use each authenticated entry point, and refuse everyone else.
- **BASE-SEC-103** (must): Before you add or change an entry point that BASE-SEC-024 requires to be authenticated, in a project that has no authentication yet, ask which authentication to add and make the change only after a mechanism is agreed or the project overrides BASE-SEC-024.
- **BASE-SEC-026** (must): Use established libraries for authentication and cryptography; never roll your own crypto.
- **BASE-SEC-027** (should): Hash passwords with bcrypt, Argon2 or scrypt.
- **BASE-SEC-028** (must): Never store plaintext passwords.
- **BASE-SEC-029** (should): Lock an account after repeated failed login attempts.
- **BASE-SEC-030** (should): Use secure session management.
- **BASE-SEC-031** (should): Support multi-factor authentication.
- **BASE-SEC-032** (must): In production, implement role-based access control (RBAC).
- **BASE-SEC-033** (should): Grant every user, service, credential and CI/CD role only the minimum permissions it needs.
  [Example](../reference/base/security-operations.md#base-sec-033)
- **BASE-SEC-034** (should): Check permissions on every protected operation.
- **BASE-SEC-035** (should): Deny access by default.
- **BASE-SEC-036** (should): Validate authorization on the server side only.
- **BASE-SEC-037** (must): Do not run services as root or administrator.
- **BASE-SEC-038** (should): Review access regularly and revoke access that is no longer needed.

## Data protection

- **BASE-SEC-039** (should): Encrypt sensitive data, including secrets, at rest.
  [Example](../reference/base/security-operations.md#base-sec-039)
- **BASE-SEC-040** (must): Do not store sensitive data that is not needed.
- **BASE-SEC-041** (must): Never expose sensitive data in responses.
- **BASE-SEC-042** (must): In pre-production and production, use HTTPS/TLS for all network communication and no insecure protocols such as HTTP, FTP or Telnet.
- **BASE-SEC-043** (should): Validate TLS certificates.
- **BASE-SEC-044** (should): Implement proper key management for encryption keys.
- **BASE-SEC-045** (should): Disable autocomplete on sensitive form fields.
- **BASE-SEC-046** (must): In production, configure security headers such as CSP, HSTS and `X-Frame-Options`.

## Logging and monitoring

- **BASE-SEC-047** (must): Do not expose internal details in error messages; return a generic message to users.
  [Example](../reference/base/security-operations.md#base-sec-047)
- **BASE-SEC-048** (should): Log detailed errors on the server side.
- **BASE-SEC-049** (should): Log security events, such as failed logins and access violations.
- **BASE-SEC-050** (must): Do not log secrets or sensitive data.
- **BASE-SEC-051** (should): Use structured logging with correlation IDs.
- **BASE-SEC-052** (should): Protect the integrity of logs.
- **BASE-SEC-053** (should): Monitor production for suspicious activity and alert on it.
- **BASE-SEC-054** (should): Review logs regularly.

## Dependencies and scanning

- **BASE-SEC-055** (must): Never rely on system-installed packages or tools; declare every dependency explicitly.
- **BASE-SEC-056** (should): Declare dependencies with exact versions.
- **BASE-SEC-057** (should): Use dependency lock files.
- **BASE-SEC-058** (should): Isolate dependencies per project instead of installing packages globally.
- **BASE-SEC-059** (must): Keep dependencies and other software up to date.
- **BASE-SEC-060** (should): Use only trusted packages.
- **BASE-SEC-061** (should): Remove unused dependencies.
- **BASE-SEC-062** (should): Monitor security advisories for the dependencies you use.
- **BASE-SEC-063** (should): Have a process for applying dependency updates and security patches.
- **BASE-SEC-064** (must): In pre-production and production, scan dependencies for known vulnerabilities automatically.
  [Example](../reference/base/security-operations.md#base-sec-064)
- **BASE-SEC-065** (must): In production, run static application security testing (SAST).
  [Example](../reference/base/security-operations.md#base-sec-065)
- **BASE-SEC-066** (must): In pre-production and production, run secret scanning, for example with `git-secrets`.
- **BASE-SEC-067** (should): Scan container images for vulnerabilities in the CI pipeline.
  [Example](../reference/base/security-operations.md#base-sec-067)
- **BASE-SEC-068** (should): Consider penetration testing for critical production systems.
- **BASE-SEC-069** (should): Include security tests in the test suite that cover authentication, authorization, input validation with malicious input, and error handling that leaks no information.
- **BASE-SEC-070** (should): Include security in code reviews.
- **BASE-SEC-071** (should): Fix known vulnerabilities before deploying.

## Configuration

- **BASE-SEC-072** (must): Store configuration that varies between environments, such as credentials, connection strings, API keys, service URLs, feature flags, timeouts, limits and resource identifiers, in environment variables, never in code.
- **BASE-SEC-073** (should): Externalize only values that vary between environments; keep internal constants, dependency declarations and route definitions in code.
- **BASE-SEC-074** (should): Put complex nested structures, application defaults, feature definitions and business-logic settings in configuration files.
- **BASE-SEC-075** (should): Layer configuration as defaults, then a file per environment, then environment variables, which override everything.
  [Example](../reference/base/security-operations.md#base-sec-075)
- **BASE-SEC-076** (should): Validate configuration at startup and exit with a clear error message when a value is missing or invalid.
  [Example](../reference/base/security-operations.md#base-sec-076)
- **BASE-SEC-077** (should): Load configuration into a typed settings object validated by a validation library.
  [Example](../reference/base/security-operations.md#base-sec-077)
- **BASE-SEC-078** (should): Test that configuration loading accepts valid values and rejects missing and invalid ones.
  [Example](../reference/base/security-operations.md#base-sec-078)
- **BASE-SEC-079** (should): Document the purpose of every required environment variable.
- **BASE-SEC-080** (should): Use feature flags, which environment variables can override, for gradual rollouts.
- **BASE-SEC-081** (should): Default to secure configurations.
- **BASE-SEC-082** (should): Disable features and services that are not needed.
- **BASE-SEC-083** (must): Require explicit opt-in for insecure options.
- **BASE-SEC-084** (should): Document the security implications of configuration options.
- **BASE-SEC-085** (should): Remove default accounts and credentials.
- **BASE-SEC-086** (should): Review the security configuration regularly.
- **BASE-SEC-087** (should): Disable debug mode in staging and production.
- **BASE-SEC-088** (should): Disable beta features in production.
- **BASE-SEC-089** (should): Set the log level to `debug` in development, `info` in staging and `warning` in production.

## Operations

- **BASE-SEC-090** (should): Keep the build, release and run stages strictly separate.
- **BASE-SEC-091** (must): Never modify code in the release or run stage, for example by recompiling or editing files on production servers.
- **BASE-SEC-092** (should): Give every release a unique version.
- **BASE-SEC-093** (must): Write logs to stdout/stderr as an event stream; never write to or rotate log files from the application.
- **BASE-SEC-094** (should): Use the same log format in every environment.
- **BASE-SEC-095** (should): Run admin tasks, such as migrations and one-time scripts, as one-off processes in the same environment and release as the application.
- **BASE-SEC-096** (should): Run admin work through one-off processes instead of over SSH on production servers or with manual SQL on the database.
- **BASE-SEC-097** (should): Document the differences between environments.
- **BASE-SEC-098** (should): Enable auto-scaling in staging and production.
- **BASE-SEC-099** (should): Meet the compliance requirements that apply to the system before it goes to production.
- **BASE-SEC-100** (should): Handle a discovered security issue in this order: assess its scope and impact, contain it, develop and test a fix, deploy the fix, and document it to prevent recurrence.
- **BASE-SEC-101** (should): Inform affected users of a security issue when that is required.
- **BASE-SEC-102** (should): Fix critical security issues (active exploitation or data breach) immediately, high-severity issues within days and medium-severity issues in the next release.
