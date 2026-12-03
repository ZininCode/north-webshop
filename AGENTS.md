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

Current direction: the user approved a small manual native replacement alongside the frozen legacy
framework. script/native is implemented/tested locally; docs/native-deployment.md owns commands,
security/rollback limits and the transition plan. Keep legacy scripts and installed environments
functional through successful remote acceptance; do not extend their advanced features. Optional native Actions CD
and AWS OIDC are deferred. Docker CI/CD, then standard Kubernetes, remain the training direction.
The user approved the implementation/complexity and requested publication to feature/docker.
Inspect Git log/upstream for publication state; future writes require current user authorization.
No VPS/AWS/database changes, legacy removal or main merge are authorized. Remote validation must
precede any legacy retirement or main merge; do not treat this publication as deployment approval.

## Current decisions and authorized scope

Latest local UI (2 December): smaller titles/lighter buttons, aligned profile/Edit/Delete actions,
Google-only sign-in dialog (desktop popup/mobile-Safari same tab/session polling/fallback), modal
product Edit and separate admin pages. /admin lists products; /admin/products/new creates;
/admin/categories manages categories; /admin/orders manages existing status actions. Shared links,
roles/CSRF/expectedStock preserved. Add draft is page-local; the inline/scroll-to-edit approach is
superseded. Docker commit-review checks passed 32 backend unit/API,16 isolated MySQL and31frontend
tests plus JAR/TypeScript/Vite builds; provenance/commands are in docs/implementation-status.md.
Documentation-only upkeep need not rerun these. Scenario-level native-dialog/CRUD/browser checks
remain manual. UI work is committed; both Docker/OAuth deployments are operator-confirmed working.
Native/AWS publication needs successful CI artifacts. Inventory
restore/stock 100 request still needs local-vs-staging target; do not mutate a guessed database.

Current snapshot (3 December 2026): North Trade implements catalogue, Google/customer/admin access,
browser cart, transactional checkout/orders/history/cancellation and admin management. Preserve
React/TypeScript/Vite, Java21/Spring .properties/Gradle, standalone JAR, static frontend and Flyway;
do not scaffold again. Full scenario-level browser acceptance remains distinct from broad user reports.

CI exists at .github/workflows/ci.yml, with backend/frontend jobs only. Docker work is maintained
on feature/docker for private ZininCode/north-webshop; inspect Git history/status/upstream for
current publication state. Earlier operational/UI work is committed. Preserve the worktree. Historical
commit/push requests do not authorize a new commit/push in a documentation-only task. Operational
regressions are local tests, not yet hosted CI jobs.

Delivery phases 1–5 implement artifact provenance/retrieval, subsequent backend/rollback, private
configuration, restricted SSH and unified orchestration. The operator confirms staging app/OAuth/
catalogue/admin, both identities' live authorization/denials, helper directory repair and boot
enablement. First unified operation 945c70e2a01e461aa968d500dac2675f completed: backend already current,
readiness passed, frontend/invalidation/27 public checks passed; diagnostic confirmed completed record,
no active reservation and correct pointers. These are operator reports, not a new agent remote check.

Prepared follow-ups, execution unconfirmed: helper-only install of the stdout-to-stderr progress
fix; separate guarded root:root 0711 identity-home parent repair, preserving both empty 0755 homes.
Do not redeploy/replay finish/abandon/rollback the successful run or full-reprovision/regenerate keys.
Commands and invariants: docs/unified-staging-deployment.md. Future full provisioning explicitly
sets0711 despite umask077; helper-only mode must preserve directory permissions.

Historical tests:204 pass/1 optional SQL skip for phase 5; targeted repair14 pass includes4 completion
and2 helper-only tests already reported separately. Never sum overlapping reports or call them fresh
runs. Do not rerun tests/builds for docs-only edits. No SQL, application rebuild or dependency update
was part of the recent operational fixes. Vulnerabilities remain deferred, not resolved.

Current GHCR work: .github/workflows/docker-publish.yml runs on feature/docker pushes plus
optional workflow_dispatch. Every job requires that exact ref and an allowed event. Push execution
needs no main merge/default-branch registration; optional manual dispatch retains that GitHub
prerequisite. Native CI remains unchanged. Tests precede linux/amd64 backend/remote frontend builds;
full SHA tags use built-in token with contents:read and publisher-only packages:write. The earlier
feature/docker publication authorization applied to that completed task; future staging, commits
and pushes require current user authorization. Inspect Git/upstream
for source-publication state. The user reports GHCR publishing succeeded on its second attempt
after temporary Maven Central rate limiting; this is operator evidence, not an agent-inspected run.
Do not infer registry success from a source push. Setup/evidence: docs/docker-publishing.md and implementation status.
Automatic VPS delivery and Kubernetes remain future steps; native/AWS phase 6 and further native framework development are frozen.

Current state/evidence: docs/implementation-status.md; goals: docs/devops-plan.md and project-plan.md;
chronology: docs/changelog.md; next-session details: docs/session-handoff.md. Keep current documents
consistent and historical task details in changelog, not contradictory 'latest' notes here.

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
- Docker is implemented at the user's request: local northtrade-local on loopback 3001 and remote
  northtrade-remote on loopback 8083 behind HTTPS Caddy; independent MySQL volumes and private env
  files. Both Docker/OAuth deployments and both existing native remote apps are operator-confirmed
  working. See docs/docker-remote-deployment.md. No new remote action follows from that report.
  Kubernetes is a later planned learning step after GHCR/Docker CI/CD, not an implemented system.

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
