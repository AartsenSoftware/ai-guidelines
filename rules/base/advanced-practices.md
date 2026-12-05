---
id: BASE-ADV
dimension: base
title: Advanced practices
load-when: Changing CI/CD pipelines, builds, deployment, infrastructure, monitoring, alerting or operations
---

# Advanced practices

## CI/CD pipelines

- **BASE-ADV-001** (should): Store the pipeline configuration in version control.
- **BASE-ADV-002** (should): Order pipeline jobs so that quick checks such as linting run first and expensive tests last.
  [Example](../reference/base/advanced-practices.md#base-adv-002)
- **BASE-ADV-003** (should): Run independent pipeline jobs in parallel.
- **BASE-ADV-004** (should): Run builds as a matrix across the supported operating systems and runtime versions.
- **BASE-ADV-005** (must): In pre-production and production, build automatically in CI.
- **BASE-ADV-006** (must): In pre-production and production, run the automated tests in CI.
- **BASE-ADV-007** (must): In production, run linters in CI.
- **BASE-ADV-008** (should): In production, run performance tests in CI.
- **BASE-ADV-009** (must): In production, monitor CI/CD pipelines with metrics such as duration and status.
- **BASE-ADV-010** (should): Run tests in parallel in CI.
- **BASE-ADV-011** (should): Cache dependencies in CI, keyed on a hash of the lockfile.

## Builds and artifacts

- **BASE-ADV-012** (should): Provide a single command that builds the project.
- **BASE-ADV-013** (should): Make builds reproducible, so that the same inputs give the same outputs.
- **BASE-ADV-014** (should): Pin base images to a specific version instead of `latest`.
- **BASE-ADV-015** (must): In production, publish build artifacts from CI.
- **BASE-ADV-016** (should): Version every build artifact with semantic versioning.
- **BASE-ADV-017** (should): Build an artifact once and promote that same artifact through every environment.
  [Example](../reference/base/advanced-practices.md#base-adv-017)
- **BASE-ADV-018** (should): Use multi-stage Docker builds so that the runtime image holds only what it needs.
  [Example](../reference/base/advanced-practices.md#base-adv-018)

## Deployment and rollback

- **BASE-ADV-019** (must): In production, deploy automatically through the CI/CD pipeline instead of by hand.
- **BASE-ADV-020** (must): In production, gate deployments with an approval step.
- **BASE-ADV-021** (should): Use blue-green deployment where zero downtime is required.
- **BASE-ADV-022** (should): Use canary deployment to roll out a change gradually.
- **BASE-ADV-023** (should): In a blue-green deployment, run health checks on the new environment before switching traffic to it.
- **BASE-ADV-024** (should): Keep the old environment of a blue-green deployment running for quick rollback.
- **BASE-ADV-025** (should): Start a canary at about 5% of traffic and increase it gradually, for example 5%, 25%, 50%, 100%, while monitoring it.
  [Example](../reference/base/advanced-practices.md#base-adv-025)
- **BASE-ADV-026** (must): Roll back automatically when a deployment fails.
  [Example](../reference/base/advanced-practices.md#base-adv-026)
- **BASE-ADV-027** (must): Save the previous version before each deployment.
- **BASE-ADV-028** (must): Monitor error rate and latency during each deployment.
- **BASE-ADV-029** (must): Roll back automatically when error rate or latency exceeds its threshold.
- **BASE-ADV-030** (must): Alert the team when a rollback happens.
- **BASE-ADV-031** (should): Run smoke tests after each deployment.
- **BASE-ADV-032** (should): Verify each deployment with a health check once it completes.
- **BASE-ADV-033** (should): Notify the team of every production deployment with its status and version.
- **BASE-ADV-034** (must): In production, keep a staging environment that mirrors production.
- **BASE-ADV-035** (must): In MVP projects, do not build Kubernetes auto-scaling, multi-region deployment, 24/7 on-call or a full disaster recovery plan; use a simple deployment in a single region.

## Infrastructure as code (pre-production and production)

- **BASE-ADV-036** (must): Replace instances instead of modifying running ones.
  [Example](../reference/base/advanced-practices.md#base-adv-036)
- **BASE-ADV-037** (should): Define all infrastructure in version-controlled code, with Terraform, CloudFormation or a similar tool.
- **BASE-ADV-038** (should): Tag infrastructure resources with `ManagedBy` metadata.
- **BASE-ADV-039** (should): Organize infrastructure code by environment: dev, staging and production.
- **BASE-ADV-040** (should): Put reusable infrastructure components in modules.
- **BASE-ADV-041** (should): Save the plan with `terraform plan -out=tfplan`, review it, and apply exactly that plan with `terraform apply tfplan`.
  [Example](../reference/base/advanced-practices.md#base-adv-041)
- **BASE-ADV-042** (should): Store infrastructure state remotely, for example in S3 or Azure Blob Storage.
- **BASE-ADV-043** (should): Enable state locking to prevent concurrent modifications.
- **BASE-ADV-044** (should): Version infrastructure state so that it can be rolled back.

## Operations (pre-production and production)

- **BASE-ADV-045** (must): In production, keep runbooks for common incidents.
- **BASE-ADV-046** (should): Write each runbook with the sections Symptoms, Impact, Diagnosis, Mitigation and Prevention.
  [Example](../reference/base/advanced-practices.md#base-adv-046)
- **BASE-ADV-047** (should): Codify runbooks as executable scripts.
- **BASE-ADV-048** (should): Give every step of an automated runbook a rollback action.
- **BASE-ADV-049** (should): Run automated runbooks with timeout limits.
- **BASE-ADV-050** (should): Roll back an automated runbook automatically when it fails.
- **BASE-ADV-051** (should): Log every action of an automated runbook for audit.
- **BASE-ADV-052** (should): Automate the remediation of routine alerts that have a known fix.
- **BASE-ADV-053** (should): Escalate to a human when an alert has no known fix, auto-remediation failed or the incident needs judgment.
- **BASE-ADV-054** (must): In production, take database backups.
- **BASE-ADV-055** (must): In production, keep database recovery procedures and test them.
- **BASE-ADV-056** (should): In production, keep a disaster recovery plan and test it regularly.
- **BASE-ADV-057** (must): In production, run an on-call rotation with escalation.

## Monitoring and alerting

- **BASE-ADV-058** (must): In production, monitor the key metrics of the service.
- **BASE-ADV-059** (must): In production, alert automatically on failures and anomalies.
- **BASE-ADV-060** (should): In production, collect metrics, logs and traces.
- **BASE-ADV-061** (should): In pre-production and production, track application errors with error tracking.
- **BASE-ADV-062** (should): Use distributed tracing in production distributed systems.
- **BASE-ADV-063** (should): Establish a baseline of normal ranges for each key metric.
- **BASE-ADV-064** (must): Report latency as percentiles (p50, p95, p99), never as averages.
- **BASE-ADV-065** (should): Give every alert a severity: critical pages immediately, high within 15 minutes, medium within 1 hour, low by the next business day.
- **BASE-ADV-066** (should): Make every alert actionable, so that it is clear what to do.
- **BASE-ADV-067** (should): Make every alert name the precise problem.
- **BASE-ADV-068** (should): Include the relevant data in every alert.
- **BASE-ADV-069** (should): Set alert thresholds and durations that avoid false positives and flapping.
  [Example](../reference/base/advanced-practices.md#base-adv-069)
- **BASE-ADV-070** (should): Provide a service health dashboard with request rate, error rate, response time (p50, p95, p99) and Apdex score.
- **BASE-ADV-071** (should): Provide an infrastructure dashboard with CPU, memory, disk, network throughput, database connections and cache hit rate.
- **BASE-ADV-072** (should): Provide a business dashboard with active users, conversions, revenue and feature adoption.
- **BASE-ADV-073** (should): Treat resource use as a warning or critical above CPU 70% or 90%, memory 80% or 90%, disk 80% or 90%, and database connections 80% or 95% of the pool.
- **BASE-ADV-074** (should): Auto-scale when CPU use stays above 80% for 5 minutes.
- **BASE-ADV-075** (should): Alert when memory or disk use exceeds 95%.
- **BASE-ADV-076** (should): Log database queries that take longer than 1 second.
  [Example](../reference/base/advanced-practices.md#base-adv-076)

## Performance targets and limits

- **BASE-ADV-077** (should): Keep API read latency under 100 ms at p50, 200 ms at p95, 500 ms at p99 and 2 s at most.
- **BASE-ADV-078** (should): Keep API write latency under 200 ms at p50, 500 ms at p95, 1 s at p99 and 5 s at most.
- **BASE-ADV-079** (should): Keep web page response time under 1 s at p50, 2 s at p95, 3 s at p99 and 5 s at most.
- **BASE-ADV-080** (should): Keep background jobs under 30 seconds.
- **BASE-ADV-081** (should): Keep the success rate above 99.9%, which is an error rate below 0.1%.
- **BASE-ADV-082** (should): Keep the rate of 5xx server errors below 0.01%.
- **BASE-ADV-083** (should): Keep the rate of 4xx client errors below 1%.
- **BASE-ADV-084** (should): Keep p95 database query time under 100 ms and p99 under 500 ms.
- **BASE-ADV-085** (should): Add indexes to frequently queried and filtered fields.
- **BASE-ADV-086** (should): Size database connection pools at 20 to 100 connections.
- **BASE-ADV-087** (should): Keep the cache hit rate above 80%.
- **BASE-ADV-088** (should): Keep queue processing time under 1 second per message.
- **BASE-ADV-089** (should): Keep queue depth under 100 messages.
- **BASE-ADV-090** (should): Keep the dead-letter queue empty.
- **BASE-ADV-091** (should): Rate-limit requests per user per minute, hour and day: anonymous 10, 100 and 1,000; authenticated 60, 1,000 and 10,000; premium 300, 5,000 and 50,000.
  [Example](../reference/base/advanced-practices.md#base-adv-091)
- **BASE-ADV-092** (should): Limit HTTP headers to 8 KB, URLs to 2 KB, JSON bodies to 1 MB, file uploads to 10 MB and multipart forms to 25 MB.
- **BASE-ADV-093** (should): Time out database queries after 30 s, external API calls after 10 s, cache reads after 100 ms, file I/O after 60 s and background jobs after 5 minutes.
- **BASE-ADV-094** (should): Retry external API calls up to 3 times and file I/O up to 2 times, background jobs with exponential backoff, and database queries not at all.
  [Example](../reference/base/advanced-practices.md#base-adv-094)
- **BASE-ADV-095** (should): Fall back to the source when a cache read times out.

## Chaos engineering (production only)

- **BASE-ADV-096** (must): Run chaos experiments on production systems with SLAs, distributed systems with several dependencies, high-stakes applications and AI or ML systems with model dependencies.
- **BASE-ADV-097** (should): Keep chaos experiments out of MVP, proof-of-concept and pre-production systems.
- **BASE-ADV-098** (should): Write a hypothesis for each chaos experiment that states the steady state, the injected failure, the expected result and the blast radius.
  [Example](../reference/base/advanced-practices.md#base-adv-098)
- **BASE-ADV-099** (should): Inject real-world failures such as instance failures, network latency, dependency outages and model endpoint failures.
- **BASE-ADV-100** (should): Run chaos experiments in production.
- **BASE-ADV-101** (should): Start with the smallest blast radius and widen it step by step.
- **BASE-ADV-102** (should): Limit a chaos experiment to at most 20% of production traffic.
- **BASE-ADV-103** (should): Run chaos experiments during low-traffic periods at first.
- **BASE-ADV-104** (should): Have a rollback script ready before a chaos experiment starts.
- **BASE-ADV-105** (should): Abort a chaos experiment automatically when error rate exceeds 5%, p99 latency exceeds 5000 ms, success rate falls below 90% or revenue drops more than 10%.
- **BASE-ADV-106** (should): Set up monitoring dashboards before a chaos experiment.
- **BASE-ADV-107** (should): Watch the metrics in real time during a chaos experiment.
- **BASE-ADV-108** (should): Alert the on-call team before a chaos experiment starts.
- **BASE-ADV-109** (should): Verify that the system has fully recovered after a chaos experiment.
- **BASE-ADV-110** (should): Document the observations and findings of each chaos experiment.
- **BASE-ADV-111** (should): Create action items for the improvements that a chaos experiment shows.
