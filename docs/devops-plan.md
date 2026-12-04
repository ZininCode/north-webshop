# DevOps and CI/CD plan

Current Kubernetes scope: operator confirms HTTPS/Google OAuth and frontend scaling,
self-healing, rolling restart and frontend rollback. Three frontend replicas/RollingUpdate
are reflected in source. [Minimal Kubernetes launcher](kubernetes.md#kubernetes-deployment-launcher)
is implemented using existing SHA-tagged GHCR images, SSH and kubectl; operator confirms
live checks passed with the existing SHA (both rollouts, health UP). New-image delivery
remains separate. Existing workflows
remain unchanged. This supersedes later-only Kubernetes planning below.

Updated 4 December 2026. This is the current agreed delivery plan; it supersedes the older
29 November roadmap whose phase numbers and hosting assumptions no longer match the project.
See [current evidence](implementation-status.md) and [operating guide](native-deployment.md).
A plan is not authorization to run external changes.

## Accepted manual native deployment and completed retirement

The accepted [manual native route](native-deployment.md) uses trusted successful main CI artifacts,
SFTP/SSH, systemd, AWS CLI and existing Flyway. Preserve isolation, secrets, health, backups and basic
migration-aware rollback. Custom protocols, durable orchestration, configuration transactions and
historical repair utilities are outside the replacement. Native Actions CD/OIDC remain deferred.

Steps 1–6 passed remotely, including a real trial/previous-pair rollback and final operator protected
metadata/Google/frontend verification. Baseline 783546a / CI 46966168058 is active; no DB restore.
Step 7 is complete: 58 obsolete local files and exclusive installed legacy helpers/keys/sudo rule
removed. Operator terminal checks plus independent fresh access/key-denial/health checks passed. Preserve locked old accounts/
homes/restrictive SSH rules, runtime credentials, all releases, backups/state, new roles and running
apps. [Current evidence](implementation-status.md#simplified-native-deployment--local-replacement)
records exact measurements: 8,711 → 883 script/test/config lines, including Python 7,429 → 490 and
Shell 1,190 → 306. The preserved env example explains the 19-line difference from the earlier estimate.

The user accepted completion and approved fast-forward integration into main. Main is the active
development branch; feature/docker remains retained. No deployment/rollback, app restart or
database/AWS change is authorized by this source integration.
Fresh administrator/new-role access, legacy-key denial and health passed after cleanup.
Use standard tools and retained tests. Do not expand the native framework or add recovery scripts.

## Current Docker training track

| Step | State / next outcome |
| --- | --- |
| Local and remote Docker Compose | Completed: Google OAuth, remote HTTPS, persistent MySQL volumes and health checks; runtime operation confirmed by the operator |
| GHCR | main push-triggered workflow implemented: tested backend/remote frontend, SHA tags and job-scoped package write; operator reports publication succeeded on attempt two after temporary Maven Central rate limiting |
| Docker delivery | Installed 18-line WSL launcher/83-line helper; first exact-SHA live delivery and health passed per operator; rollback/restore drills remain separate |
| Kubernetes | Later, after Docker CI/CD: learn workloads, services/ingress, configuration/secrets and persistent storage in a separate learning environment |

[GHCR workflow/setup](docker-publishing.md) uses main pushes; publishing jobs guard refs/heads/main
and push/workflow_dispatch events. Native CI remains unchanged and runs on main pushes/PRs. The
retained feature/docker branch no longer publishes. Earlier feature run 47317800674 for ff6ed01
was independently inspected as successful; main publication requires its own successful run. Manual
dispatch can select main once the workflow is on default main; that path remains separately unverified.
The publishing guide owns image names, tagging and publishing instructions. Keep runtime secrets
out of images/registry/Git and preserve database volumes. Current architecture/URLs and manual
commands are in [README](../README.md#local-docker-compose-optional) and
[the Docker guide](docker-remote-deployment.md).

## Operator-initiated Docker delivery boundary

The revised approved implementation preserves both GitHub workflows and the 83-line root-owned
helper. An 18-line WSL launcher checks both public SHA tags before restricted SSH. The operator
verifies the successful main Actions run and selected SHA manually in the browser; Docker delivery
needs no gh authentication or API calls. Native gh artifact retrieval stays unchanged. Dedicated deployment
key/agent and verified host pin stay in WSL, following native practice. GitHub stores no extra
secrets and never initiates delivery. Public pulls need no registry credentials. Root-owned code/
configuration, exact SHA, existing private env/volume, health, flock and administrator-only rollback
are preserved. [Setup and operator command](docker-cd.md) own instructions. No framework or automatic DB restore. Installation/access is complete and first live delivery at
24e961b passed by operator report. No native/AWS changes or repeat deployment in final verification.
Future deployments remain operator-initiated; live rollback/restore drills need separate approval.
Kubernetes follows this working delivery route.

## Native deployment complexity audit and freeze

The read-only audit at `0200cfb` found the custom operational tooling disproportionate to this
small webshop and practical training project:

| Category | Files | Physical lines | Bytes |
| --- | ---: | ---: | ---: |
| Operational Python | 26 | 4,239 | 256,195 |
| Operational shell | 19 | 909 | 57,526 |
| Python tests, including embedded mocks/fixtures | 16 | 2,815 | 175,806 |
| Total custom tooling | 61 | 7,963 | 489,527 |

The standard Gradle wrapper is excluded. Python totals 432,001 bytes; about 41% is test code.
Neither Actions workflow calls the custom Python/shell tooling; it supports documented native
VPS/S3 procedures, not the application request path or Docker publishing. Most modules have
runbook/import dependencies, so large file size alone does not establish that they are unused.

The main excess is layered orchestration, SSH/upload protocols, durable operation reservations,
configuration transactions and paired frontend/backend recovery. Health polling, permission and
checksum handling are repeated. Historical first-deployment diagnostics and incident-specific
wrappers remain alongside current procedures. Custom configuration/CLI-output parsers and broad
mocked infrastructure add maintenance cost. Native deployment also depends on unrelated SNPVars
health, and denied-access tests include potentially destructive commands against that unrelated
service; do not run those commands as security tests.

The earlier focused-consolidation estimate was 25–40% (roughly
2,000–3,200 lines) while retaining essential security, isolation, health checks and basic rollback.
That conservative cleanup estimate is superseded by the approved replacement architecture above;
it was not a validated refactor plan or evidence that these lines could safely be deleted.

**Historical decision:** freeze further development of the conventional framework and replace it
with the small manual native route. That replacement now passed live acceptance; Step 7 retirement
is approved as recorded above. Preserve historical runbooks/Git history, backups and applications;
the old source/tests are removed locally. Do not port their advanced features or reinstall access.

Follow [the permanent engineering principles](../AGENTS.md#engineering-principles): prefer GitHub
Actions triggers/permissions/concurrency, Docker Compose lifecycle/health checks, Flyway migrations,
systemd services and standard CLI tools over custom equivalents. Keep tests focused on essential
behavior and security boundaries, with synthetic fixtures and harmless denial probes. Explain and
obtain approval before substantial architectural complexity; maintain affected documentation.

Next implement a simple reviewed Docker delivery step using the published image pair, private
runtime configuration, health verification and a retained previous pair for basic rollback. Keep
MySQL storage independent; application rollback does not undo schema/data changes. Then learn
standard Kubernetes workloads, Services/Ingress, Secrets/configuration and persistent storage in a
separate learning environment. Avoid custom deployment frameworks, operators and speculative
recovery layers. Neither step is implemented or authorized for remote execution by this roadmap.

## Historical native framework phases and goals

The original phases below describe retired tooling and unimplemented ideas; they are not current
operating instructions or authorization. The current native route and Step 7 status are above.
Logging/identity-parent repair commands and advanced transaction/recovery scenarios are no longer
pending implementation work. Native CD/OIDC remain deferred; Docker CI/CD then Kubernetes are next.

<details>
<summary>Historical phases, results and deferred acceptance ideas</summary>

## Native/AWS goal and current position

Deliver the exact North Trade backend/frontend artifacts from successful GitHub Actions CI,
using the same reusable scripts locally and later from manually triggered CD. Preserve customer
accounts, orders, administrator access, stock, private runtime configuration and database isolation.
Learn CI/CD through this working stateful project; Jenkins/GitLab remain possible future callers,
not extra systems to introduce now.

CI exists and has produced verified artifacts. Staging is running on its dedicated VPS/systemd/
MySQL backend and S3/CloudFront frontend. The operator confirms Google OAuth, catalogue, admin,
restricted SSH authorization and boot enablement work. The first unified deployment completed;
its backend was already current, while frontend publication/invalidation and 27 public checks passed.
The saved operation was completed, its reservation absent and both release pointers correct.
These live results are operator-reported, not a new agent remote inspection.

Two local follow-up fixes are prepared: JSON progress logging to stderr, and a guarded identity-home
parent repair to root:root 0711. Operator execution/verification has not been reported. Do not treat
the earlier local response-parse error as a reason to redeploy, replay finish, abandon or roll back.

## Agreed implementation phases

| Phase | Deliverable | Current evidence and remaining gate |
| --- | --- | --- |
| 1 | CI run selection, artifact retrieval and provenance/checksum verification | Implemented; explicit run and latest-successful retrieval verified live and locally inspected. Exact CI binaries, no rebuild. |
| 2 | Subsequent backend releases and conservative rollback | Implemented and locally tested, including earlier isolated MySQL/Flyway exercise. First unified live run verified the already-current backend; a genuine unified upgrade/rollback remains unconfirmed. |
| 3 | Private optional environment replacement and configuration-only mode | Implemented/tested locally. Complete secret-free template, protected backups, atomic replacement and guarded recovery. Live unified env/config-only scenarios remain unconfirmed. |
| 4 | Restricted SSH identities and root-owned helpers | Operator confirms live permitted/forbidden checks passed for both identities and boot enablement succeeded. Initial helper-directory bug repaired. Home-parent traversal follow-up is prepared. |
| 5 | Unified local entry point, durable operation locking and frontend retention/recovery | Implemented; first live deployment and durable completion confirmed by operator. Logging/home-parent fixes await reported installation; live concurrency/interruption/paired rollback exercises remain. |
| 6 | Manually triggered native/AWS GitHub Actions CD | Deferred native track; no CD workflow or AWS OIDC provisioning exists. Preserve the acceptance goals below for separate authorization. |

## Local frontend follow-up

Current frontend work has smaller titles, lighter/aligned buttons, Google sign-in and
product-edit dialogs and separate admin creation/category/order pages. Its latest local check passed
31 frontend tests and TypeScript/Vite build; browser acceptance is pending. These are not the UI bytes
in the older verified/deployed CI pair. Review and commit only when requested, then use a new
successful CI artifact for any approved UI delivery. No pipeline/infrastructure change is needed
just to document these interfaces; no deployment is authorized by this update.

## Native follow-ups

Frozen reference; these are not the current implementation backlog.

1. Operator installs only the logging helper fix using --helpers-only, retaining its protected backup.
   Separately run the guarded parent-only 0711 repair. Preserve SSH/sudo policies, keys, credentials,
   homes and services. No full reprovisioning or application redeployment is required.
2. Record the targeted read-only verification: saved operation/pointers still correct, installed
   progress no longer on stdout, JSON status valid, no chdir warning, both identities can traverse.
3. Preserve existing native/frontend delivery code and verified artifacts while following the Docker
   roadmap above. Keep private configuration, downloads and generated archives out of Git.
4. Add the operational-script regression suite to hosted CI before CD relies on it. Current ci.yml
   has backend and frontend jobs only; local Python/Bash operational tests are not hosted CI jobs.
5. Run separately authorized config-only, concurrency/interruption and migration-compatible upgrade/
   rollback exercises. Keep ambiguous operations reserved and never restore/reset the DB automatically.

## Phase 6 acceptance goals

Frozen reference; phase 6 is not scheduled for implementation.

- workflow_dispatch selects one successful trusted main CI run; exact verified artifacts are reused.
- Reuse deploy-staging.sh, rather than duplicate deployment logic in workflow YAML. No application
  rebuild in CD and no secret-bearing configuration/artifact transfer from GitHub Actions.
- Dedicated CI SSH key, pinned host identity and existing closed gateway; CI cannot replace staging.env.
- AWS OIDC with temporary credentials and least-privilege S3/CloudFront permissions. No permanent AWS
  keys in workflow source. IAM/OIDC changes need explicit external authorization.
- GitHub concurrency plus the existing durable VPS reservation protect both Actions and local callers.
- Report selected run/commit/checksums, backend/frontend verification, invalidation and partial failure.
  Preserve existing Flyway/database rollback guards and retained artifacts/state.
- Test denied/failed run selection, missing artifacts, authorization failures and interrupted delivery
  locally first; perform live delivery only after review/approval. Repository environment approvals
  and branch-protection availability must be checked before promising those features.

After manual CD is reliable, consider automatic delivery after successful CI on main as a separate
step. CI passing, a no-op backend exercise or a successful frontend publication is not proof of all
rollback, disaster-recovery or production-readiness scenarios.


</details>

## Operational goals still open

Retained limitations, outside the current framework implementation scope.

Protected pre-deployment DB backups exist, but restore-tested recovery, scheduled backups, retention,
off-server copies/encryption and recovery objectives are not complete. Existing release/state/archive
retention intentionally has no cleanup. A code rollback cannot undo committed MySQL DDL or recover
orders created after a backup. Never bypass migration compatibility or expire every recovery copy.

Health/readiness exists; watchdog/scheduling, alerting and reboot recovery drills remain later work.
Cooperative script locking cannot fence raw AWS CLI activity or prove a disconnected publisher stopped.
Confirm workers stopped before acknowledging ambiguous recovery. Full production release/promotion
criteria and infrastructure-as-code are not implemented. Dependency advisories remain explicitly
deferred; no update or security fix is implied by these deployment changes.

## Boundaries

Use synthetic fixtures and isolated MySQL for tests, never the running shop or SNPVars database.
Do not inspect/print credentials without an authorized need, change SSH/sudo rules to bypass a problem, regenerate working keys,
rebuild approved artifacts or mutate SNPVars. The local Docker stack and [remote Docker environment](docker-remote-deployment.md) reuse the app
Dockerfiles and remain separate from the accepted manual native CI-artifact route. The operator confirms local/remote Docker and OAuth,
along with both existing native remote applications. These are operator reports, not a new remote
check in this documentation synchronization. Kubernetes is a later learning step, not current
implementation scope. Documentation/roadmap changes authorize no remote provisioning or deployment.
