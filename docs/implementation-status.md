# Current implementation status

Reviewed 7 December 2026 against source, configuration, scripts, workflows, Git history and
recorded operator results. This is the current snapshot; [changelog](changelog.md) owns
chronology and historical diagnostics. No remote inspection was run for this review.

## Implemented application

Java 21 / Spring Boot 4.2.0 / Gradle 8.14.4, React 19.2.9 / React Router 8.5.3 / TypeScript 5.9.3 /
Vite 7.3.3, Node 22.22.2 and MySQL 8. Flyway owns schema evolution; Hibernate validates.
Backend executable JAR and static frontend remain separate artifacts. Spring configuration
uses `.properties`; Kubernetes/Compose use YAML.

| Area | Implemented behavior |
| --- | --- |
| Products | Search, categories, pagination, product details and stock; repeatable synthetic seed: 14 products/eight categories on a fresh DB |
| Accounts | Google-only OIDC, verified email and issuer/subject identity; profiles, backend sessions, CSRF, customer/admin roles |
| Shopping | Browser-local cart; exact NZD server totals, immutable order/delivery snapshots, transactional stock locks, duplicate checkout protection |
| Orders | Own history/details, shipping/cancellation states, stock restored once on cancellation |
| Admin | Products/modal edit, separate creation/categories/orders pages, stale-stock protection; explicit 409/404 messages for duplicate category names, categories with products, ordered products and unknown categories |
| Health | Public DB-aware `/api/health`, HTTP 200 UP / 503 DOWN, no-store, bounded DB wait |

### Merged branch work — 7 December 2026

Three stacked branches, fast-forwarded into `main` and pushed on 7 December 2026 at the user's
request; not yet deployed. All deployed environments still run Spring Boot 3.5.16 (open-source support ended
30 June 2026) with the earlier `catalogue`/`shop` packages and frontend files. No Flyway migration
or packaged SQL changed, so this is a code-only release for rollback purposes.

| Branch | Contents |
| --- | --- |
| `refactor/layered-backend` | Standard layers `controller/`, `service/`, `repository/`, `model/`, `dto/`, `exception/`, `config/`; Spring Data JPA for all tables; admin rights checked once with `@PreAuthorize` against the database role. See [architecture](architecture.md) and the [plan](backend-restructure-plan.md) |
| `upgrade/spring-boot-4` | Spring Boot 4.2.0 (Spring Framework 7.1, Spring Security 7.2, Hibernate 7.4, Jackson 3, Flyway 12); explicit admin 409/404 messages, stricter image paths, product lists loaded in one query |
| `refactor/frontend-structure` | `api/`, `pages/`, `components/`, `session.tsx`, `cart.ts`, `money.ts`, `hooks.ts`; React Router route table; Vitest with Testing Library; ESLint and Prettier ([plan](frontend-restructure-plan.md), [architecture](architecture.md#frontend)). Prices everywhere end in `:-` without `NZD`; the cart button says **Place order**; unknown paths show a not-found page; old `#!/` bookmarks are no longer converted. Image publishing merged into `ci.yml` |

Footer “NORTH TRADE · Edition 2” identifies application commit bf34334e. Shared Google
settings use placeholders/optional private imports outside packaged resources; no credentials
belong in Git or frontend. Each environment has its own permanent DB; tests use disposable DBs.
Seed preserves existing accounts, orders and stock; custom product-ID collisions can skip samples.
No real payments, password registration/reset, uploads, tax/shipping integration or microservices.

## Deployment state and evidence

Values below are the last verified/reported state, not a fresh live inventory.

| Environment | Last recorded version | Verification |
| --- | --- | --- |
| Native/AWS: https://trade.northgenetics.org | 783546ae3a05ccc97179287615b441801e80bcc8 / CI 46966168058 | Manual native Steps 1–7 complete; trial/previous-pair rollback, protected-file checks, Google/frontend sign-off and legacy retirement passed |
| Remote Docker: https://docker-trade.northgenetics.org | 24e961be4f6dcda077f9e27fd5ef7f046171c3e3 | Operator confirms launcher delivery, health and preservation of original MySQL container/start time/volume; agent recorded unrelated-app health/PID preservation |
| Kubernetes: https://k8s-trade.northgenetics.org | bf34334ea1a938b9fdd97b06351f7c3c4682a806 | Operator confirms HTTPS/OAuth, scaling/self-healing/rolling updates, new-version delivery, rollback to 24e961b and redeployment of bf34334e |
| Local Docker: http://127.0.0.1:3001 | No latest image SHA recorded | Operator confirms OAuth/runtime; earlier agent synthetic persistence check passed |

### Simplified native deployment — local replacement

The accepted [script/native](../script/native/) route retrieves an explicit successful main
CI artifact pair with gh, uploads by restricted SFTP, activates through systemd and publishes
static frontend with AWS CLI to S3/CloudFront. It retains a protected pre-release DB backup and
guarded previous-pair rollback. Since 7 December 2026 [script/deploy-native.sh](../script/deploy-native.sh)
runs this as one command (current HEAD or an explicit SHA), reusing verified local pairs; it is
not yet used live. [script/deploy-all.sh](../script/deploy-all.sh) runs Docker, Kubernetes and native
in turn for one SHA, stopping at the first failure. [Native guide](native-deployment.md) owns commands and evidence.

Steps 1–7 are complete. Fifty-eight legacy-only files and exclusive installed helpers/keys/sudo
rule were retired; fresh administrator/new-role access, legacy-key denials and other-app health
passed. Keep locked legacy accounts/homes, SSH restrictions, existing releases/backups/state and
runtime credentials. Protected retirement backup: `/var/backups/northtrade/legacy-retirement.sJA2XGk6`.
Do not repeat setup/cleanup or revive the legacy framework. Native Actions CD/AWS OIDC are deferred.

### Measured retirement reduction — 4 December 2026

Historical measurement at retirement: tracked script, test and configuration lines fell from 8,711 to 883
(89.9%); Python 7,429 → 490, Shell 1,190 → 306, supporting config 92 → 87. The 883 includes the
19-line env example. It excludes later Docker/Kubernetes launchers and is not today's total.
Method: physical lines from bytes.splitlines over the Git-tracked script/ files immediately
before/after retirement, excluding ignored/generated/private files, Gradle wrapper, app source,
workflows and docs. Detailed acceptance records remain in [native guide](native-deployment.md#step-7-legacy-retirement--complete)
and [changelog](changelog.md).

### Docker delivery — live validated

[WSL launcher](../script/deploy-docker.sh): 22 lines; [root-owned VPS helper](../script/deploy-docker-remote.sh):
83 lines. The operator checks successful publication/SHA; the launcher checks public tags and uses
the restricted SSH role. The helper pulls both app images, updates backend then frontend, waits
and verifies health. MySQL, env, volumes and other applications are unchanged by routine delivery.
[Docker CD guide](docker-cd.md) owns commands, installed access and administrator-only rollback.
Live Docker rollback and DB restore are **not verified**; Kubernetes rollback does not cover them.

### Kubernetes — training complete

[k8s/](../k8s/) specifies three frontend replicas with RollingUpdate (surge 1/unavailable 0),
one Recreate backend and a MySQL StatefulSet with retained static local storage. Private Secrets,
ConfigMaps, ClusterIP Services, probes and resource budgets are implemented. Both app image tags
match the reported runtime bf34334e. Caddy supplies public HTTPS; Google OAuth is working.
[Launcher](../script/deploy-k8s.sh) checks that both public images exist, uses administrator SSH/kubectl and checks public health.
[Kubernetes guide](kubernetes.md) owns verified experiments and routine/manual rollback commands.
Training is complete; single-node/local disk, backend downtime/session loss and manual rollback
remain accepted limitations. No database restoration was tested.

## CI and publication

Active branch: `main`; `feature/docker` is retained. [ci.yml](../.github/workflows/ci.yml) runs
backend/frontend tests and separate artifact builds on main pushes, PRs to main and manual dispatch.
On main push or main dispatch its publish job then builds linux/amd64 images and publishes
full-SHA GHCR tags. This replaced the separate `docker-publish.yml` on 7 December 2026; its
first hosted run (e4946d7, run 47885157673) passed all three jobs.
The workflow publishes outputs only; Docker/Kubernetes deployment is automated **with manual
triggering**, not automatic continuous deployment. No deployment SSH key is stored in Actions.

Earlier feature publishing run 47317800674 for ff6ed01 was agent-inspected as successful. Operator
live image delivery establishes runtime evidence for the SHAs above; this audit did not query newer
Actions runs/digests or exercise manual dispatch. Every future release needs its own successful run.
See [CI](ci.md) and [publishing](docker-publishing.md).

## Recorded validation — historical, not rerun here

| Scope / task | Evidence |
| --- | --- |
| GHCR implementation, 3 December | `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon --rerun-tasks`: 32 unit/API and 16 isolated MySQL tests passed; JAR built |
| Application bf34334e, 4 December | Frontend `npm test`: 31 passed; `npm run build`: TypeScript/Vite passed |
| Backend restructure, 7 December (agent-run, branch `refactor/layered-backend`) | `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest --no-daemon`: 36 unit/API and 16 isolated MySQL tests passed; `bootJar` built. Temporary scratch comparison of 45 API calls against `main` on fresh isolated MySQL: same status codes and JSON except `createdAt`, now an ISO-8601 UTC instant with microseconds (`…47.121877Z` instead of `…47.121+00:00`; same instant in JavaScript). No frontend rerun or browser check. Follow-up fixes (401 when not signed in, neutral parameter message, MySQL row-alias upsert): same backend counts, frontend `npm test` 31 passed and `npm run build` passed. User reports Google sign-in working on the branch when started from `127.0.0.1` |
| Small fixes and Spring Boot 4.2.0 upgrade, 7 December (agent-run, branch `upgrade/spring-boot-4`) | Same backend command: 39 unit/API and 18 isolated MySQL tests passed with no compiler deprecation warnings; `bootJar` built, contains Spring Boot 4.2.0 and no private Google file or secret. Scratch comparison of 45 API calls before/after the upgrade: same status codes and `detail` messages; error bodies no longer include `type` (`about:blank`) or `instance`. Flyway 11.7.2 and 12.11.0 give identical checksums for all migrations. Frontend `npm test` 31 passed, `npm run build` passed after the image-path pattern fix. No browser or Docker image check |
| Frontend restructure, 7 December (agent-run, branch `refactor/frontend-structure`) | From `frontend/`: `npm run lint` passed (ESLint 0 problems, Prettier clean); `npm test` 41 Vitest tests passed (TAP); `npm run build` passed including the TypeScript check of tests. Production build served by `vite preview` on a spare port against the user's running local backend: nine page routes returned the app, an asset and read-only API calls passed through the proxy, Google sign-in redirected with the `127.0.0.1:3000` callback. No browser click-through |
| CI merge and frontend wording, 7 December (agent-run, branch `refactor/frontend-structure`) | actionlint 1.7.12 (Docker image) on `ci.yml`: no errors, two existing shellcheck info notes. Frontend lint, 41 tests and build passed after the **Place order**/no-`NZD` change. Local `docker build` of `backend/` and `frontend/` succeeded on the branch; frontend `nginx -t` passed, backend image runs Java 21.0.13; test images removed. No hosted run, Compose start or deployment |
| Native retirement, 4 December | 19 synthetic native and five admin-helper tests; seven shell syntax checks passed |
| Operational implementation checks | Workflow lint/model, synthetic Compose/helper failures, launcher stubs, configuration/image/credential checks recorded in changelog; not hosted operational CI jobs |

Counts overlap earlier runs; do not sum them. Builds/mocks are not browser or live recovery tests.

## Remaining work and deferred scope

- On 7 December 2026 the user reported testing the restructured app at the local URL and asked to
  merge and push to `main`; this broad report does not tick individual checklist items. The first
  hosted run of the merged `ci.yml` (e4946d7, run 47885157673, agent-inspected via the public API)
  passed backend, frontend and publish. Native, Docker and Kubernetes deployment with the
  [Quick Deployment](../README.md#quick-deployment) commands is pending; the user runs it.
- Scenario-level browser/keyboard/mobile, session/logout/profile, checkout/retry/cancellation and
  multi-account/admin acceptance: [unchecked browser checklist](app-verification.md).
- Docker live rollback; DB restore, reboot/recovery, scheduled/off-server backups, retention and
  monitoring/alerting drills are unverified or unimplemented; no recovery readiness is claimed.
- The backend upgrade moves to a supported Spring Boot line but is not a security assessment.
  Dependency findings remain deferred. Historical npm audit reported eight vulnerable packages;
  current advisory status needs a fresh assessment, not an assumption that unchanged pins fixed it.
- MySQL 8.0 (Compose, Kubernetes, CI) reached end of support in April 2026; an upgrade to 8.4 LTS
  changes live databases and needs its own plan and backups. Not started.
- Inventory restore/stock-100 request still needs an explicit target environment before any mutation.
- Native Actions CD/AWS OIDC and unattended delivery remain deferred, not required to complete training.
- Manual publishing dispatch has no separate recorded acceptance; no fresh hosted run inspection
  is included in this audit. Operational script tests remain local, outside hosted CI.

Plans authorize no deployment, maintenance or data mutation. Preserve all working environments.
