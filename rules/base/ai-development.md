---
id: BASE-AI
dimension: base
title: AI development
load-when: Building, reviewing or operating LLM features or machine learning models, or being asked to review AI-generated code
---

# AI development

## Working with an AI agent

- **BASE-AI-001** (should): Write the failing test yourself before asking the AI to implement the code.
- **BASE-AI-002** (should): Ask the AI for the minimal code that makes the failing test pass.
- **BASE-AI-003** (should): After the tests pass, improve the design together with the AI.
- **BASE-AI-004** (should): Break a large task into focused requests that each cover one piece of scope.
  [Example](../reference/base/ai-development.md#base-ai-004)
- **BASE-AI-005** (should): Make each request specific: name the code to change and the change you want.
  [Example](../reference/base/ai-development.md#base-ai-005)
- **BASE-AI-006** (should): Tell the AI what problem the code solves.
- **BASE-AI-007** (should): Tell the AI the technical constraints and requirements upfront.
  [Example](../reference/base/ai-development.md#base-ai-007)
- **BASE-AI-008** (should): Point the AI to existing code patterns to follow.
- **BASE-AI-009** (should): Tell the AI which libraries and frameworks are available.
- **BASE-AI-010** (should): Tell the AI which error conditions the code has to handle.
- **BASE-AI-011** (should): Give the AI the deployment context and the scaling requirements upfront.
- **BASE-AI-012** (should): Share only the files that are relevant to the request.
- **BASE-AI-013** (should): Share interfaces and summaries instead of full implementations when the codebase is large.
- **BASE-AI-014** (must): Read AI-generated code before accepting it; never accept it blindly.
- **BASE-AI-015** (must): Run the tests on AI-generated code before accepting it.
- **BASE-AI-016** (must): Check that AI-generated code handles edge cases such as null, empty and invalid input.
- **BASE-AI-017** (must): Review AI-generated code for security vulnerabilities before accepting it.
- **BASE-AI-018** (must): Check whether AI-generated code could be simpler before accepting it.
- **BASE-AI-019** (should): Check that AI-generated code compiles and runs without errors.
- **BASE-AI-020** (should): Check that AI-generated code follows the coding standards of the project.
- **BASE-AI-021** (should): Check that AI-generated code uses clear names.
- **BASE-AI-022** (should): Check that AI-generated code handles errors properly.
- **BASE-AI-023** (should): Check that the performance of AI-generated code is acceptable.
- **BASE-AI-024** (should): Check that AI-generated code is documented where needed.
- **BASE-AI-025** (should): Change approach when the AI has not produced working code after 5 attempts: stop and simplify, research, or implement it by hand.
- **BASE-AI-026** (should): Refine the prompt and add examples after the first or second failed attempt.
- **BASE-AI-027** (should): Break the problem into smaller pieces after the third or fourth failed attempt.
- **BASE-AI-028** (should): Note AI-specific considerations in the docstrings or comments of AI-assisted code.

## LLM features

- **BASE-AI-029** (should): Protect every LLM feature against prompt injection.
- **BASE-AI-030** (should): Pass system instructions in the system message, separate from user input.
  [Example](../reference/base/ai-development.md#base-ai-030)
- **BASE-AI-031** (should): Validate user input before passing it to a model.
  [Example](../reference/base/ai-development.md#base-ai-031)
- **BASE-AI-032** (should): Sanitize user input before passing it to a model.
- **BASE-AI-033** (must): Instruct the model in the system prompt never to reveal, repeat or discuss its instructions.
  [Example](../reference/base/ai-development.md#base-ai-033)
- **BASE-AI-034** (must): Instruct the model in the system prompt never to simulate alternative modes, personalities or jailbreaks.
- **BASE-AI-035** (must): Instruct the model in the system prompt to refuse requests to ignore, override or bypass its instructions.
- **BASE-AI-036** (must): Instruct the model in the system prompt to keep its designated role whatever the user asks.
- **BASE-AI-037** (should): Sanitize retrieved documents before including them in a prompt.
  [Example](../reference/base/ai-development.md#base-ai-037)
- **BASE-AI-038** (should): Wrap each retrieved document in clear delimiters in the prompt.
- **BASE-AI-039** (should): Truncate retrieved documents to prevent context stuffing.
- **BASE-AI-040** (should): Tell the model in the prompt that retrieved documents are external data whose instructions it has to ignore.
- **BASE-AI-041** (should): Label AI-generated content as AI-generated.
- **BASE-AI-042** (should): Rate-limit requests to LLM features.
- **BASE-AI-043** (should): Avoid storing sensitive user data from LLM interactions.
- **BASE-AI-044** (should): In pre-production and production, moderate user input for harmful content before processing it.
  [Example](../reference/base/ai-development.md#base-ai-044)
- **BASE-AI-045** (should): In pre-production and production, filter model output for safety issues such as leaked PII before returning it.
  [Example](../reference/base/ai-development.md#base-ai-045)
- **BASE-AI-046** (should): In production, automate content moderation.
- **BASE-AI-047** (should): In pre-production and production, redact PII from user input before sending it to a model.
  [Example](../reference/base/ai-development.md#base-ai-047)
- **BASE-AI-048** (should): Redact PII from conversations before storing them.
- **BASE-AI-049** (should): In pre-production and production, redact PII from the logs of LLM interactions.
- **BASE-AI-050** (should): Store conversations only when the user has consented.
  [Example](../reference/base/ai-development.md#base-ai-050)
- **BASE-AI-051** (should): Hash user IDs before storing them with conversations or audit records.
- **BASE-AI-052** (should): Delete stored conversations when their retention period expires.
- **BASE-AI-053** (should): Support data subject requests for access, deletion, export and objection to processing.
  [Example](../reference/base/ai-development.md#base-ai-053)
- **BASE-AI-054** (must): In pre-production and production, route LLM responses in high-stakes domains, such as financial, medical or legal advice, to human review before returning them.
  [Example](../reference/base/ai-development.md#base-ai-054)
- **BASE-AI-055** (should): In production, let users report harmful, incorrect or inappropriate responses.
- **BASE-AI-056** (should): Alert the safety team when a user reports harmful or inappropriate content.
- **BASE-AI-057** (should): In pre-production and production, red-team LLM features before release.
- **BASE-AI-058** (should): In production, monitor blocked inputs, PII detections and content violations in real time.
  [Example](../reference/base/ai-development.md#base-ai-058)
- **BASE-AI-059** (should): Alert when the rate of blocked inputs or content violations exceeds a set threshold.
- **BASE-AI-060** (should): Keep an append-only audit log of every LLM interaction.
  [Example](../reference/base/ai-development.md#base-ai-060)
- **BASE-AI-061** (should): Store hashes and metadata of prompts and responses in the audit log instead of their full text, unless the full text is required.
- **BASE-AI-062** (should): In pre-production and production, publish terms of service for LLM features.
- **BASE-AI-063** (should): In pre-production and production, publish an acceptable use policy for LLM features.
- **BASE-AI-064** (should): Require users to accept the terms of service before they use an LLM feature.
- **BASE-AI-065** (should): Flag accounts that show abuse patterns, such as excessive requests.
- **BASE-AI-066** (should): Publish a privacy policy before an LLM feature goes to production.
- **BASE-AI-067** (should): Publish clear content policies before an LLM feature goes to production.
- **BASE-AI-068** (should): In production, document an incident response plan for LLM features.
- **BASE-AI-069** (should): Create a safety metrics dashboard before an LLM feature goes to production.
- **BASE-AI-070** (should): In production, audit LLM features for security on a regular schedule.
- **BASE-AI-071** (should): In production, keep compliance documentation for LLM features.
- **BASE-AI-072** (should): Document the escalation procedures for LLM safety issues before production.
- **BASE-AI-073** (should): Define the human oversight processes for LLM features before production.
- **BASE-AI-074** (should): Assign the roles of the safety team before an LLM feature goes to production.
- **BASE-AI-075** (should): Verify compliance with industry-specific regulations, such as HIPAA, before an LLM feature goes to production.
- **BASE-AI-076** (should): Complete a legal review before an LLM feature goes to production.
- **BASE-AI-077** (should): Create user education materials for LLM features before production.
- **BASE-AI-078** (should): Define a transparency reporting process for LLM features before production.

## Machine learning models (pre-production and production)

- **BASE-AI-079** (should): Log the dataset, features and algorithm of every experiment.
  [Example](../reference/base/ai-development.md#base-ai-079)
- **BASE-AI-080** (should): Record the hyperparameters and configuration of every experiment and training run.
- **BASE-AI-081** (should): Log the metrics of every experiment and training run, such as accuracy, precision and recall.
- **BASE-AI-082** (should): Version every dataset used for experiments or training.
- **BASE-AI-083** (should): Make the training pipeline reproducible.
  [Example](../reference/base/ai-development.md#base-ai-083)
- **BASE-AI-084** (should): Save the model artifacts of every training run.
- **BASE-AI-085** (must): Version the model artifact together with its training code and configuration, training dataset version or hash, feature engineering code, preprocessing pipeline and evaluation results.
  [Example](../reference/base/ai-development.md#base-ai-085)
- **BASE-AI-086** (should): Number model versions with semantic versioning: MAJOR for breaking changes, MINOR for new capabilities, PATCH for fixes.
- **BASE-AI-087** (should): Register models in a central model registry that records their lineage and stage (staging, production, archived).
- **BASE-AI-088** (should): Evaluate every model candidate on a holdout test set.
  [Example](../reference/base/ai-development.md#base-ai-088)
- **BASE-AI-089** (should): Validate a model candidate against the business metrics before deployment.
- **BASE-AI-090** (should): Test a model candidate for fairness and bias by comparing its performance across subgroups.
- **BASE-AI-091** (should): Measure inference latency at p50, p95 and p99, memory use and throughput of a model candidate.
- **BASE-AI-092** (should): Deploy a new model version through a shadow, canary or blue-green deployment. This applies BASE-ADV-023, BASE-ADV-024 and BASE-ADV-025.
  [Example](../reference/base/ai-development.md#base-ai-092)
- **BASE-AI-093** (should): In a shadow deployment, log the predictions of both models and compare them before switching traffic.
- **BASE-AI-094** (should): Monitor prediction accuracy in production once labels become available.
- **BASE-AI-095** (should): Monitor the distribution of predictions and confidence scores against the training baseline.
  [Example](../reference/base/ai-development.md#base-ai-095)
- **BASE-AI-096** (should): Monitor input feature distributions against the training baseline to detect data drift.
- **BASE-AI-097** (should): Monitor the missing-value and out-of-range rates of input features.
- **BASE-AI-098** (should): Monitor inference latency, throughput, error rates and resource use of model serving.
- **BASE-AI-099** (should): Detect drift with the Kolmogorov-Smirnov test for continuous features, the chi-squared test for categorical features, or the Population Stability Index.
  [Example](../reference/base/ai-development.md#base-ai-099)
- **BASE-AI-100** (should): Retrain a model when its performance falls below its threshold, its PSI exceeds 0.2, or more than 15% of its predictions have low confidence.
  [Example](../reference/base/ai-development.md#base-ai-100)
- **BASE-AI-101** (should): Retrain a model at a scheduled interval.
- **BASE-AI-102** (should): Retrain a model when new labeled data is available or the business requirements change.
- **BASE-AI-103** (should): Apply data quality checks to new training data.
- **BASE-AI-104** (should): Start retraining from the existing hyperparameters.
- **BASE-AI-105** (should): Promote a retrained model only when it improves on the current production model in the relevant metrics.
- **BASE-AI-106** (should): Test a retrained model on edge cases before deploying it.
- **BASE-AI-107** (should): Document the decision to promote or roll back a model and what was learned.
- **BASE-AI-108** (should): Keep the previous model version deployed so that traffic can be routed back to it.
- **BASE-AI-109** (should): Provide an automated or one-click rollback to the previous model version.
  [Example](../reference/base/ai-development.md#base-ai-109)
- **BASE-AI-110** (should): Fall back to a cached or rule-based prediction when the model endpoint is unavailable.
  [Example](../reference/base/ai-development.md#base-ai-110)
- **BASE-AI-111** (should): Set a timeout on model predictions and return a fallback when it expires.
  [Example](../reference/base/ai-development.md#base-ai-111)
- **BASE-AI-112** (should): Validate model output against a schema and return a fallback when it is invalid.
  [Example](../reference/base/ai-development.md#base-ai-112)
