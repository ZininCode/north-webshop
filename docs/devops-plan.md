# DevOps and CI/CD plan

> **First-commit update, 29 November 2026:** the user now authorizes Git commit/push to private
> `ZininCode/north-webshop`; the earlier hold on repository work is superseded. Local `main` has
> SSH origin configured. Google credentials moved to ignored `backend/.private/google.properties`,
> shared placeholders/imports restored, both launch directories verified. Fresh run passed
> 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds; JAR credential scan passed.
> Superseded for CI: the user subsequently authorized the CI workflow and push. Deployment remains
> unauthorized and unimplemented. See current status for verification and dependency findings.


Updated **29 November 2026**. Current stack is Java/Spring Boot/Gradle plus React/TypeScript/Vite
and MySQL. Earlier Maven/Angular recommendations are superseded. See
[application plan](project-plan.md) and [implemented evidence](implementation-status.md).

## Current position and authorization

The local app is implemented; basic Google login is user-confirmed. First-commit preparation
passed all 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds. Private credentials
were externalized and the fresh JAR scanned. Clean install/audit subsequently completed during CI
preparation; eight vulnerable packages remain unresolved. Browser results lack scenario-level detail.

The user has now authorized the first Git commit/push to private `ZininCode/north-webshop`.
Local main and SSH origin are configured. The user separately authorized CI creation and push.
The workflow is implemented; see [CI checks](ci.md). A hosted run has not yet been observed.
Staging, deployment, health service, backup/restore automation and releases remain unimplemented
and require separate authorization.

## Learning goals

Use a real stateful webshop to practise Git branches/pull requests, one CI system, Linux/Bash/
SSH/systemd, MySQL migrations, restricted deployment access, releases and recovery. Prefer one
backend and one static frontend. Tool count is not evidence of reliable delivery.

Git records local history; GitHub hosts source/reviews. GitHub Actions is the proposed first CI
system, not a requirement inherent to GitHub or a claim about every professional team. A local
check script is useful automation but is not a shared CI/CD pipeline. Choose one system initially;
GitLab CI/Jenkins/AWS-native alternatives remain alternatives, not additional tools to install.

## Phase 1 — finish local acceptance and release preparation

Partly complete. Preserve the pinned Gradle wrapper and npm lockfile, deterministic checks and
separate artifacts. See [README commands](../README.md#check-and-build) and
[browser checklist](app-verification.md).

Remaining gate:

- Verify clean URL direct loads, refresh, Back/Forward, bookmark conversion and Google returns
  after backend restart. Future static hosting must fall back to index.html for frontend paths
  while retaining API/OAuth routing. The JAR was rebuilt during CI preparation; use a fully passing CI build pair for future delivery.

- Verify session/logout, cart across login, profiles, checkout/failure/history/cancellation and
  admin flows in Chrome; check desktop/mobile/keyboard behaviour and fix findings.
- Clean frontend installation and audit completed during CI preparation; assess/fix the eight
  reported vulnerable packages before release (see ci.md).
- Preserve the completed private credential migration and fresh safe JAR. Shared placeholders and
  both local launch paths were verified; artifact/staged-content credential scans are part of the
  first commit. Keep private overrides out of source tracking and packaging.

Existing database tests already use temporary MySQL processes and synthetic data without Docker.
Run them through permitted command-specific execution; do not use the running webshop/SNPVars DB
as a convenient integration-test target. Do not rerun unchanged tests solely for documentation.

## Phase 2 — Git/GitHub connection and CI, when requested

Identify the destination as **ZininCode/north-webshop**, confirm remote/visibility and explain
ordinary Git commands and the affected branch. Preserve local user changes. Before tracking,
exclude secrets, IDE private run configurations, build outputs, runtime data, screenshots containing
private information and large/generated artifacts unsuitable for source history. A private repo
is not secret storage; `.gitignore` does not remove already tracked content/history.

Initialize/connect and push only when explicitly requested. Practise branch -> pull request ->
checks -> review -> merge. Do not rewrite history, force-push, reconnect old repos or repeat any
past SNPVars history cleanup. Inspect actual remotes and pending files/commits before each push.

Implemented GitHub Actions workflow is documented in [CI checks](ci.md). The original design
recommendations below remain guidance for future extensions:

- Backend and frontend jobs on pushes/PRs, with manual trigger if useful; operational-script job
  when those scripts exist. Pin compatible Java/Node and use Gradle/npm caching deliberately.
- Run meaningful unit/API, isolated MySQL and frontend tests/builds. Adapt the database fixture
  to the runner's available MySQL; do not introduce containers by default or use production data.
- Use limited workflow permissions, timeouts and cancellation of obsolete redundant runs.
- Preserve real test exit codes. Failures prevent artifact promotion/deployment.
- Save reports and commit-labelled backend JAR/static React artifacts with checksums/retention.
  Deliberately select build output, never publish the whole repository or private config.

Initially CI has no production access or deployment credentials. Check branch-protection and
environment-review capabilities for the actual private repository plan before promising them.

## Phase 3 — isolated staging and end-to-end checks

Create a separately authorized test environment with synthetic data, dedicated DB/service/account/
ports and OAuth client/callback configuration. Do not share/relabel SNPVars production as staging.
Confirm cost, names and access before provisioning. Add browser-level catalogue-to-order tests,
authentication/ownership/admin failures, insufficient stock, retries and migration smoke tests.

Deploy the exact artifacts that passed CI, identified by commit SHA, build run and checksums.
Do not rebuild different binaries after approval. Test frontend/backend API compatibility and
partial deployment failures before granting production access.

## Phase 4 — controlled delivery

Start with manually triggered deployment and supported environment approval controls. Design
non-interactive restricted SSH/sudo access, verified host identity and protected runtime configuration.
Prefer AWS OIDC for suitable AWS API access over permanent keys. Do not use unlimited root SSH
or print secrets into workflow output. Production secrets must not enter PR jobs.

Proposed release sequence:

1. Select a successful, verified release artifact; prevent overlapping deployments.
2. Validate target/configuration without displaying secrets.
3. Take the required consistent database backup; include mutable files only if introduced later.
4. Install versioned backend/frontend outputs and verify migration compatibility.
5. Activate backend, verify Flyway/startup/health and publish static frontend where agreed.
6. Check local/public API, frontend HTML/assets and Google callbacks; run safe smoke checks.
7. Record release outcome and handle backend/frontend partial failure deliberately.

The proposed hosting is VPS/systemd/Caddy/MySQL plus private S3/CloudFront static React hosting;
no such environment is configured. Adapt reference deployment ideas into this project, rather
than copying SNPVars scripts that assume local files, prompts or privileges.

## Phase 5 — recovery and operations

Implement/test versioned rollback, compatible migrations, backup scheduling/retention, off-server
copies, encryption, restore drills, health/watchdog, logs and useful failure notifications.
A code rollback does not undo a database migration. Pre-deployment backups alone do not cover
orders placed between releases; backup cadence and recovery objectives are separate decisions.
Retention must not silently expire every recovery copy if new backups stop arriving.

Test bad configuration, unavailable DB, backup failures, failed health checks, partial releases,
restart/reboot and restore recovery in staging. No disruption of SNPVars for learning exercises.
Basic current console logging is not a deployed watchdog, central log service or audit system.

## Later options and evidence

Terraform may follow a settled hosting/IAM/state design and explicit authorization. Do not import,
alter or destroy SNPVars resources. Docker is an optional separate learning choice; Kubernetes
and GitOps are not defaults.

Keep truthful CV evidence: implemented workflows, actual runs, released artifact identifiers,
health/recovery drills and measured improvements. Current project evidence supports local app
implementation and testing; it does not support claims of implemented CI/CD, production hosting,
Terraform or production reliability.
