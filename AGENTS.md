# WebshopNew Agent Guide

This is a new, independent webshop modernization and DevOps learning project.

## Read first

1. `README.md`
2. `docs/implementation-status.md`
3. `docs/session-handoff.md`
4. `docs/changelog.md`
5. `docs/project-plan.md`
6. `docs/devops-plan.md`
7. `docs/reference-notes.md`
8. `docs/codex-startup.md`

## Current decisions and authorized scope

North Trade already implements catalogue, Google accounts/profiles, browser cart, transactional
checkout/orders/history/cancellation and admin management. The user authorized this local app
work and verification. React/TypeScript/Vite replaces AngularJS; Gradle replaces Maven;
Spring shared/local/google configuration uses `.properties`, not YAML. Preserve those decisions.
Read current status before selecting work; do not scaffold the app again.

First-commit verification: all 19 unit/API plus 15 MySQL tests passed in one approved Gradle run;
20 frontend tests and the frontend build passed separately. Both artifacts were built.
Google login and earlier catalogue operation are user-confirmed, not agent-observed browser
checks. Google secret replacement resolved the earlier credential rejection. Credential migration and
a fresh safe JAR were completed for the first commit; remaining app work is browser acceptance
and clean install/audit. The commit-preparation run passed 19 unit/API plus 15 MySQL tests,
20 frontend tests and both builds.

The user created private `ZininCode/north-webshop` and has now explicitly requested committing
and pushing this project, superseding the earlier no-repository-work instruction. Initial source commit `ba7c9c1` was pushed successfully. Local branch is `main`, tracking origin/main,
with SSH origin `git@github.com:ZininCode/north-webshop.git`. The user subsequently authorized GitHub Actions CI setup and pushing its workflow.
Provisioning and deployment remain unauthorized. See docs/ci.md and current status.
CI preparation passed 15 rerun MySQL tests, clean frontend install, 21 frontend tests/build, and
workflow actionlint validation; Gradle reused 19 unit/API results and rebuilt the JAR. Fresh npm
audit found eight vulnerable packages, unresolved. The user subsequently reported the first hosted CI run green; no agent-observed remote result.
The user reports local testing without specifying scenarios; do not infer all browser checks passed.

Latest implementation (30 November): GET /api/health checks Spring readiness and MySQL with
status-only 200/503 JSON, no-store, a two-second database-operation wait and one worker/no queue.
Fresh checks passed 32 unit/API, 16 isolated MySQL tests, 21 frontend tests and both builds.
See docs/health.md for cancellation/concurrency limits. No deployment/CD/remote access occurred.
User-supplied staging details are in current status, not agent-verified. Dependency fixes are deferred.

Latest local routing change replaced hashbang links with browser history paths and `/account`
Google return URLs. Passed 21 frontend tests/build and 19 backend unit/API tests; MySQL was not
rerun. Browser checks remain pending. Restart backend for redirect changes; the JAR was subsequently rebuilt during CI preparation. Routing source/docs are included in the user-requested follow-up commit. Future static hosting needs index.html
fallback for frontend routes while preserving API/OAuth routes.

## Credential and artifact handling

- Shared Google configuration now contains environment placeholders and optional imports from
  `backend/.private/google.properties`, a Git-ignored file outside packaged resources. It preserves
  the user's working credentials; never print, stage, copy into artifacts or overwrite its values.
- Private imports support launch from backend/ or the project root and were verified with Spring's
  configuration loader. Environment-only setups can omit the private file. Do not package literals
  if new edits put them back into shared resources.
- A fresh backend JAR passed a credential-content check after this migration. Keep build outputs,
  `.tools/`, node_modules, dist, IDE/agent private settings and screenshots out of Git.
- Do not repeat old credential probes without a new authorized diagnostic need. Google login was
  user-confirmed after secret replacement; no secret belongs in chat, logs or progress records.

## Workspace boundaries

- Write project work only within `/home/q/app/webshopnew` (temporary work under `/tmp` is fine).
- `/home/q/app/snpvars` is a READ-ONLY reference. Reading source, tests, and non-secret docs for
  comparison is authorized. Do not edit, build, test, clean, reset, stage, commit, push, deploy,
  install dependencies in, or otherwise mutate SNPVars. Its tests/builds can write generated files.
- Do not change SNPVars' production resources, database, domain, services, AWS settings, or VPS files.
- Do not read or copy secret-bearing configuration, credentials, raw uploaded files, database
  dumps, customer data, or private runtime files from any reference project.
- Do not copy SNPVars history, genetic datasets, logos/branding, or generated artifacts into this app.
  Specific user-authorized exception: the existing North Trade emblem was adapted from the
  reference emblem, and its wordmark font/top-panel styling were matched. Preserve that work;
  this does not authorize other asset copying or any write to SNPVars.
- The old webshop repositories are references, not targets for unsolicited edits or pushes.
- Do not push to GitHub or deploy externally without an explicit request. The user wants clear,
  simple descriptions of Git commands and what branch/repository will be affected.
- Use a workspace-write sandbox rooted here. Do not add SNPVars as an extra writable directory,
  request escalated writes there, or disable the sandbox for comparisons. See startup instructions.
- The user selected Ask for approval for specific blocked WebshopNew commands. Check the effective
  policy each session; do not assume persistence or unrestricted access. Approved execution is
  still limited by the user's task scope and the read-only reference boundary.

## Intended app

- One repository with `backend/`, `frontend/`, `script/`, `docs/`, and later `.github/workflows/`.
- Recreate the original NZ online shop's recognizable layout and shopping workflows, modernized.
- Modern Java/Spring Boot backend, Gradle wrapper, MySQL, JPA, Flyway, executable JAR.
- Confirmed frontend: React with TypeScript and Vite, explicitly requested by the user to
  replace AngularJS. Preserve the North Trade design and existing catalogue/API behaviour.
- Google-only OpenID Connect login, backend sessions, CSRF, secure cookies, and customer/admin roles.
- No local password/email registration, password reset, payment gateway, or real payment collection.
- Transactional orders, validated quantities, concurrency-safe stock handling, BigDecimal/DECIMAL
  prices, server-calculated totals, order-line price snapshots, and duplicate-submission protection.
- Admin dashboard for products, categories, stock, and orders.
- Adapt only these agreed SNPVars operational features: Flyway migrations, deployment backups,
  health checks/watchdog, versioned releases, and the admin-dashboard pattern.
- Do not add support mailboxes, PDF/TSV exports, visitor tracking, a separate public-demo mode,
  AI interpretation, genetics functionality, queues, or microservices.
- No Docker or Kubernetes by default. Discuss them separately if useful for a later learning step.

## Working practices

Inspect code/tests and `git status --short` before edits once a repository exists. Preserve user
changes. Use `rg` for search. Keep architecture focused and code in conventional Spring/React
layers. Treat DTOs, validation, ownership, transactions, and useful failure handling as core work.
Use Flyway for schema evolution; do not use Hibernate `ddl-auto=update`.

Preserve meaningful tests for ownership/admin authorization, exact money/snapshots, order
atomicity, stock races, duplicate checkout and cancellation. Add deployment/recovery tests when
those operational features are authorized. Keep fixtures synthetic. Never point integrationTest
at the running shop database: it migrates/seeds/deletes fixtures. localIntegrationTest owns its
own temporary MySQL process/database; no Docker is required.
Run checks appropriate to actual changes; distinguish existing report inspection from a new run.

Follow the phased plan rather than adding every possible DevOps tool at once. Reuse patterns
from SNPVars selectively; do not claim that all of its controls are audited or production-verified.
Prefer one deployable backend and a static React frontend. Frontend and backend need separate
artifacts even though their source is in one repository.

Before an admin bootstrap, explicitly identify the intended account; never guess, promote all
accounts or infer administrator rights from Google email. Existing admin feature authorization
does not identify which live account to elevate.

Before external actions, identify the target project/environment and protect the existing SNPVars
installation. Keep secrets backend-only and out of Git, logs, frontend bundles, and artifacts.

## Documentation and progress records

- Keep `docs/implementation-status.md` as the current implementation snapshot. Reconcile it
  with source, configuration, migrations and tests; do not append contradictory historical
  descriptions or leave superseded designs listed as current.
- After meaningful feature, architecture, security, visual-design or operational changes,
  update the affected status/setup documents in the same task. Consolidate related styling
  tweaks rather than logging every CSS adjustment separately.
- Keep `docs/changelog.md` as dated summaries of meaningful changes, separate from current
  status. Do not invent dates, releases, commit IDs, deployments or test results.
- Record implemented work, verified results, pending checks and known limitations separately.
  For verification, name the command/environment and result, or identify the source of evidence.
  Distinguish agent-run checks, inspected older reports and user-reported runtime observations.
- Never equate a successful build with passing tests, a mocked component test with browser
  verification, or a dependency-risk decision with a security fix. Record failures and blockers.
- When source and documentation disagree, inspect the source and correct the documentation.
  Mark superseded planning recommendations explicitly; plans do not authorize external actions.
- Keep `README.md` focused on current setup/run/build instructions and link to status and history.
  Keep this guide useful for the next session. Read current status before choosing the next work.
- Do not put passwords, credentials, customer data or private runtime output in progress records.
  These records are maintained by the agent/developer; no automatic progress-logging service exists.
- For documentation-only changes, validate local links, consistency and formatting. Application
  tests need not be rerun unless source/configuration also changes; state when results are historical.
