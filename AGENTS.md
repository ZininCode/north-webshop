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

Current native direction: script/native is the accepted manual route. Steps 1–6 passed, including
live trial/previous-pair rollback, operator protected-file checks and post-rollback Google/frontend
verification. Baseline 783546a / CI 46966168058 is active (native PID 1684134 at latest inspection).
docs/native-deployment.md owns commands, security/rollback limits and the Step 7 record.

Step 7 retirement is complete. The 58 legacy-only local scripts/tests/config files are
removed. Operator terminal output confirms removal of /usr/local/libexec/northtrade, the two legacy
public-key files and /etc/sudoers.d/northtrade-deployment; SSH/sudo validation passed. Protected
retirement backup: /var/backups/northtrade/legacy-retirement.sJA2XGk6. Step 7 is complete: agent fresh
admin/new-role access, both legacy-key denials and all three app health/fingerprints passed; PIDs
unchanged. Do not repeat cleanup. The user accepted completion and approved fast-forward integration
into main. Main is the active development branch; feature/docker is retained. Future publication
needs current task authorization.
Preserve all of script/native and the five useful top-level files listed in the Step 7 record.
Preserve existing releases (including active /opt/northtrade/releases), backups/state, runtime
credentials, administrator/new-role access and all running applications. Keep the two locked legacy
accounts/homes and restrictive SSH block; do not reinstall their access. Legacy runbooks are history.
Do not repeat deployments, rollback, restore dumps or add replacement scripts. The approved branch
transition publishes source/images only; it does not authorize later deployment or infrastructure work.
One operator/no concurrent publishers. Native CD/OIDC remain deferred; Docker CI/CD then Kubernetes
remain the training direction. Earlier implementation publication does not authorize new Git writes.

## Kubernetes current stage

Operator confirms Kubernetes HTTPS/Google OAuth, three frontend replicas, Service endpoint
registration, Pod self-healing, RollingUpdate (maxSurge 1/maxUnavailable 0), rolling restart
and frontend rollback 3 → 2 recorded as revision 4. Backend/MySQL unchanged; health UP after
each experiment. Frontend manifest reflects that state. docs/kubernetes.md owns evidence
and script/deploy-k8s.sh usage/manual rollback. The SSH/kubectl launcher is implemented
using existing GHCR SHA tags; operator confirms live checks passed with the existing SHA
(both rollouts and health UP). No new workflow.
Preserve storage/Secrets/Services/Caddy and both existing workflows. Current task authorizes completed Kubernetes work and footer marker “NORTH TRADE · Edition 2”
commit/push to main, not another remote deployment. This supersedes older Kubernetes-later notes.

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

CI exists at .github/workflows/ci.yml, with backend/frontend jobs only. Active development is on
main for private ZininCode/north-webshop; feature/docker is retained; inspect Git history/status/upstream for
current publication state. Earlier operational/UI work is committed. Preserve the worktree. Historical
commit/push requests do not authorize a new commit/push in a documentation-only task. Operational
regressions are local tests, not yet hosted CI jobs.

Historical native phases 1–5, the first unified operation and subsequent repair evidence are
retained in docs/changelog.md and the marked historical legacy runbooks. They are not pending tasks
or operational commands. The native replacement supersedes the custom framework. Do not replay old
finish/abandon/repair/provisioning commands or regenerate keys. Historical test counts overlap; do
not sum them or call them fresh runs. Deferred dependency vulnerabilities remain unresolved.

Current GHCR work: .github/workflows/docker-publish.yml runs on main pushes plus optional
workflow_dispatch. All three publishing jobs require refs/heads/main and an allowed event. Main pushes also
run unchanged native CI; feature/docker pushes no longer publish. Tests precede linux/amd64
backend/remote frontend builds; full SHA tags use built-in token with contents:read and publisher-only
packages:write. Earlier feature publishing run 47317800674 for ff6ed01 was agent-inspected successful.
Inspect main Actions for the exact integration SHA/results; source push alone does not establish
registry success. Main manual dispatch is available once the workflow is on default main and remains
separately unverified. Setup/evidence: docs/docker-publishing.md and implementation status.
Local WSL Docker delivery is installed and first live delivery passed per operator; Kubernetes is later; native/AWS phase 6 and further native framework development are frozen.

Current state/evidence: docs/implementation-status.md; goals: docs/devops-plan.md and project-plan.md;
chronology: docs/changelog.md; next-session details: docs/session-handoff.md. Keep current documents
consistent and historical task details in changelog, not contradictory 'latest' notes here.

Current Docker delivery: installed and first live GHCR update passed per operator report, both
backend/frontend 24e961be4f6dcda077f9e27fd5ef7f046171c3e3 with passing health. 18-line WSL launcher,
83-line root-owned VPS helper. Browser Actions/SHA verification by operator, both public manifests
checked before restricted SSH; no Docker gh/API, extra GitHub secrets or deployment job. Existing
local encrypted key/agent/pin stay in WSL; native gh and both workflows unchanged. Installed
root-owned helper/configuration/parents, no Docker group/socket, shell/forwarding, arbitrary sudo
or privileged-file writes for the role. Setup/access accepted; do not regenerate keys/replay setup.
Native/other-app service PIDs and health independently unchanged after delivery. Operator confirms
final MySQL metadata verification passed: original container, start timestamp and persistent volume
preserved. Live Docker delivery verification is complete; live rollback/DB restore are not validated.
The user authorized final review/commit/push to main, not another deployment. Runtime stays at
24e961b after source push until a future approved operator invocation. Temporary installer stays
outside Git; no credentials, backups or generated artifacts in publication. docs/docker-cd.md owns
routine command/security/rollback; status/handoff own evidence. No new framework/scripts/tests.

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
