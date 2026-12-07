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

## Engineering principles

- This is a small webshop and practical DevOps training project, not an enterprise infrastructure
  platform.
- Prefer simple, standard, maintainable implementations.
- Prefer established platform functionality over custom implementations.
- Do not reimplement functionality already provided by GitHub Actions, Docker Compose,
  Kubernetes, Flyway, systemd or standard CLI tools without a compelling reason.
- Keep deployment scripts and operational tests proportionate to actual project requirements.
- Avoid speculative edge-case handling, excessive abstractions, custom protocols and unnecessary
  recovery mechanisms.
- Prefer focused tests of essential functionality and security boundaries over extensive mocked
  infrastructure.
- Never use potentially destructive commands against unrelated applications as security tests.
- Before introducing substantial architectural complexity, explain why it is necessary and obtain
  the user's explicit approval.
- Maintain relevant documentation when implementing significant changes.

Preserve essential security, deployment isolation, health checks and basic rollback capabilities
when simplifying or extending the project.

## Current decisions and authorized scope

Read [current status](docs/implementation-status.md) for implemented features, recorded test
provenance and last reported runtime versions; [handoff](docs/session-handoff.md) owns next-session
work. On 7 December 2026 the user authorized the backend restructure in [the
plan](docs/backend-restructure-plan.md); it is committed on local branch `refactor/layered-backend`;
the user-requested Spring Boot 4.2.0 upgrade and small backend fixes continue on local
`upgrade/spring-boot-4`; the user-approved frontend restructure (React Router, Vitest, ESLint,
Prettier) and the user-requested merge of image publishing into ci.yml continue on local
`refactor/frontend-structure`. All three were merged into `main` and pushed on 7 December 2026 at
the user's request; none is deployed.
Merging, pushing and deployment need a new explicit request. Other
code/configuration/script/workflow edits and remote deployment are not authorized. Earlier Git or
runtime approvals do not authorize a new action. Main is active; feature/docker is retained. Backend
layers and their rule are in [architecture](docs/architecture.md).

Application, native Steps 1–7, Docker delivery and Kubernetes training are complete. Native/AWS
last verified baseline is 783546a / CI 46966168058; remote Docker 24e961b; Kubernetes bf34334e.
Both Kubernetes manifest image references match that runtime. Operator verified Kubernetes
HTTPS/OAuth, three frontend replicas, Service registration, self-healing, rolling updates,
new-version deployment/rollback/redeployment. Do not repeat completed acceptance exercises.

Routine commands are in [README Quick Deployment](README.md#quick-deployment) (default Git HEAD,
optional SHA; the user runs live deployments).
[Native guide](docs/native-deployment.md), [Docker CD](docs/docker-cd.md) and
[Kubernetes guide](docs/kubernetes.md) own commands, access and rollback limits. Actions tests/
builds/publishes; Docker/Kubernetes deployments are automated with manual triggering. Native
Actions CD/AWS OIDC remain deferred. No new framework, scripts/tests or unsolicited infrastructure.

Native legacy retirement removed 58 local files, installed legacy helpers, two legacy public
keys and legacy sudo rule. Access/denial/health checks passed. Do not repeat cleanup or reinstall
legacy access. Preserve all of script/native and check-local.sh, grant-staging-admin.sh,
grant_staging_admin.py, test_staging_admin.py and staging.env.example, plus the native
(`deploy-native.sh`), Docker and Kubernetes launchers and `deploy-all.sh` (user-requested 7 December
2026; SHA optional, default Git HEAD). Keep locked legacy accounts/homes/restrictive SSH policy, administrator/new-role access,
releases (including /opt/northtrade/releases), backups/state and runtime credentials. Protected
retirement backup: /var/backups/northtrade/legacy-retirement.sJA2XGk6. Legacy runbooks are history.

Frontend has a Google-only popup/same-tab sign-in dialog, modal product Edit and separate admin
pages. No scaffolding or inline/scroll-to-edit reintroduction. User display decisions: prices end
in `:-` (for example `24.90:-`) with no `NZD` suffix, and the checkout button says **Place order**. Broad user reports do not establish
all browser scenarios passed. Remaining browser/recovery/security work is in status/checklist;
inventory restore/stock 100 still needs a target environment. Do not guess or mutate a DB.
One operator/no concurrent publishers. Preserve all running applications and independently scoped
native/Docker/Kubernetes storage, credentials and access.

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

## Accepted application scope

- One repository with `backend/`, `frontend/`, `script/`, `docs/`, `k8s/` and `.github/workflows/`.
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
- Docker is implemented at the user's request: local northtrade-local on loopback 3001 and remote
  northtrade-remote on loopback 8083 behind HTTPS Caddy; independent MySQL volumes and private env
  files. Both Docker/OAuth deployments and both existing native remote apps are operator-confirmed
  working. See docs/docker-remote-deployment.md. No new remote action follows from that report.
  Kubernetes training is complete; docs/kubernetes.md owns its separate environment and evidence.

## Working practices

Inspect code/tests and `git status --short` before edits once a repository exists. Preserve user
changes. Use `rg` for search. Keep architecture focused and code in conventional Spring/React
layers: backend `controller/service/repository/model/dto/exception/config`, frontend
`api/pages/components` (see [architecture](docs/architecture.md)); no catalogue grouping. Treat DTOs, validation, ownership, transactions, and useful failure handling as core work.
Use Flyway for schema evolution; do not use Hibernate `ddl-auto=update`.

Preserve meaningful tests for ownership/admin authorization, exact money/snapshots, order
atomicity, stock races, duplicate checkout and cancellation. Add deployment/recovery tests when
those operational features are authorized. Keep fixtures synthetic. Never point integrationTest
at the running shop database: it migrates/seeds/deletes fixtures. localIntegrationTest owns its
own temporary MySQL process/database; no Docker is required.
Run checks appropriate to actual changes; distinguish existing report inspection from a new run.
Backend: `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest --no-daemon`. Frontend:
`npm run lint`, `npm test`, `npm run build`. Workflows: actionlint. CI does not run lint yet;
adding it needs an explicit request.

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
  It shows on GitHub: no dates, change log, verification evidence, deployment state or
  remaining/deferred work there (user decision, 7 December 2026); those belong in docs/.
  Keep this guide useful for the next session. Read current status before choosing the next work.
- Do not put passwords, credentials, customer data or private runtime output in progress records.
  These records are maintained by the agent/developer; no automatic progress-logging service exists.
- For documentation-only changes, validate local links, consistency and formatting. Application
  tests need not be rerun unless source/configuration also changes; state when results are historical.
