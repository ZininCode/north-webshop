# Session handoff — 7 December 2026

## Current state

Work today was on three stacked branches. After the user tested the app locally, they were
fast-forwarded into `main` and pushed at the user's request; nothing is deployed yet:

1. `refactor/layered-backend`: user-approved layered backend ([plan](backend-restructure-plan.md),
   [architecture](architecture.md)).
2. `upgrade/spring-boot-4`: small admin/validation/query fixes and Spring Boot 4.2.0.
3. `refactor/frontend-structure`: user-approved [frontend restructure](frontend-restructure-plan.md);
   **Place order** and prices without `NZD`; image publishing merged from `docker-publish.yml`
   into `ci.yml` at the user's request.

Agent-run checks on the last branch: backend 39 unit/API + 18 isolated MySQL tests, frontend lint,
41 tests and build, actionlint, and local Docker builds of both images. See
[current status](implementation-status.md#recorded-validation--historical-not-rerun-here).

The user's local dev server on port 3000 serves the working tree, so it shows the new frontend.
The backend must be restarted (and Gradle refreshed in IntelliJ) to run Spring Boot 4.

Deployed environments are unchanged:

| Environment | Last recorded runtime / result |
| --- | --- |
| Native/AWS | 783546a / CI 46966168058; accepted manual route and Steps 1–7 complete |
| Remote Docker | 24e961b; launcher health passed, original MySQL container/volume preserved |
| Kubernetes | bf34334e; new-version deployment → rollback to 24e961b → redeployment verified by operator |

Kubernetes training, Docker delivery and GHCR publishing are complete. Kubernetes has three
frontend replicas/RollingUpdate, one Recreate backend, MySQL StatefulSet/static local PV. Both
manifest app tags match the reported Kubernetes runtime.

## Next steps, on user request only

1. The first run of the merged `ci.yml` (e4946d7, run 47885157673) passed backend, frontend and
   publish; check the run for the commit you deploy in the same way.
2. The user runs deployments from [README Quick Deployment](../README.md#quick-deployment):
   `bash script/deploy-all.sh`, or one environment at a time; without an argument each script
   deploys the current Git HEAD (added 7 December, not yet used live). Guides:
   [native](native-deployment.md#manual-commands-after-approved-installation),
   [Docker](docker-cd.md#routine-single-command-deployment), [Kubernetes](kubernetes.md#kubernetes-deployment-launcher).
   No migrations changed, so rollback to the previous pair stays eligible. After Kubernetes
   delivery, update the image tags in `k8s/` to the deployed SHA.

Suggested but not requested: `npm run lint` in CI, Dependabot, nginx caching for `assets/`, an
updated `script/check-local.sh`, and a planned MySQL 8.0 → 8.4 upgrade (8.0 support ended April 2026).

## Canonical records and commands

- [Current status](implementation-status.md): implementation, evidence and remaining work.
- [Native guide](native-deployment.md): `bash script/deploy-native.sh [FULL_SHA]` from WSL
  (gh login, AWS profile); successful CI artifacts, restricted SFTP/systemd, AWS frontend
  publication and guarded previous-pair rollback; legacy runbooks are history.
- [Docker CD](docker-cd.md): `bash script/deploy-docker.sh [FULL_SHA]` from agent-enabled WSL;
  restricted role/helper, existing key/pin/env/volume. Do not reinstall or regenerate access.
- [Kubernetes](kubernetes.md): `bash script/deploy-k8s.sh [FULL_SHA]` from WSL;
  existing administrator SSH/kubectl, rollout waits and public health. Manual image rollback passed.
- [Changelog](changelog.md): historical decisions, incidents and test provenance.

Main pushes trigger CI and GHCR publication, including documentation pushes. CI does not
deploy. Verify successful publication for the selected SHA before an approved operator deployment.
Docker/Kubernetes commands automate delivery but require manual invocation; no unattended CD.

## Genuine remaining work

1. [Browser scenario acceptance](app-verification.md): full shopping/admin/multi-account,
   mobile/keyboard/session flows; broad OAuth/runtime reports do not check every scenario.
2. Docker live rollback; database restore, reboot/recovery, backup scheduling/retention/off-server
   copies and monitoring/alerting acceptance. Kubernetes image rollback does not test DB restore.
3. Reassess deferred dependency advisories. Historical findings were not fixed or rescanned here.
4. Clarify inventory restore/stock-100 target before changing any database.
5. Native CD/AWS OIDC and unattended delivery remain deferred; no implementation is requested.
   Optional main publishing dispatch and hosted operational tests are not separately validated.

## Preservation and verification

Keep releases, retained artifact pairs, protected backups/state, runtime credentials, administrator
and current deployment access. Native retirement is complete: no old helper/key reinstall or cleanup
repeat. Keep locked legacy accounts/homes/restrictive SSH policy; all of script/native and useful
top-level helpers remain. SNPVars is read-only and outside all operational targets.

Application test counts in older records (32/16 backend, 31 frontend, 19 native/five admin) are
historical and are not added to current counts.
