# Session handoff — 4 December 2026

## Current state

Documentation audit reviewed; user authorizes documentation-only commit/push to main.
No remote deployment or code/infrastructure/workflow changes.
README's existing recruiter-focused edit was preserved and integrated. No code, scripts,
workflows, configuration, credentials or runtime resources changed in this audit.

Source is on main. Application bf34334e remains the reported Kubernetes runtime; subsequent
documentation commits are not evidence that a newer runtime image was deployed.

| Environment | Last recorded runtime / result |
| --- | --- |
| Native/AWS | 783546a / CI 46966168058; accepted manual route and Steps 1–7 complete |
| Remote Docker | 24e961b; launcher health passed, original MySQL container/volume preserved |
| Kubernetes | bf34334e; new-version deployment → rollback to 24e961b → redeployment verified by operator |

Kubernetes training, Docker delivery and GHCR publishing implementation are complete.
HTTPS/Google OAuth work in the reported deployed environments. Kubernetes has three frontend
replicas/RollingUpdate, one Recreate backend, MySQL StatefulSet/static local PV. Scaling,
Service registration, Pod self-healing and frontend rolling restart/rollback were verified.
Both manifest app tags match the reported Kubernetes runtime. No remote checks were repeated.

## Canonical records and commands

- [Current status](implementation-status.md): implementation, evidence and remaining work.
- [Native guide](native-deployment.md): successful CI artifacts via gh, restricted SFTP/systemd,
  AWS frontend publication and guarded previous-pair rollback; legacy runbooks are history.
- [Docker CD](docker-cd.md): `bash script/deploy-docker.sh FULL_COMMIT_SHA` from agent-enabled WSL;
  restricted role/helper, existing key/pin/env/volume. Do not reinstall or regenerate access.
- [Kubernetes](kubernetes.md): `bash script/deploy-k8s.sh FULL_COMMIT_SHA` from WSL;
  existing administrator SSH/kubectl, rollout waits and public health. Manual image rollback passed.
- [Changelog](changelog.md): historical decisions, incidents and test provenance.

Main pushes trigger CI and GHCR publication, including documentation pushes. Neither workflow
deploys. Verify successful publication for the selected SHA before an approved operator deployment.
Docker/Kubernetes commands automate delivery but require manual invocation; no unattended CD.

## Backend restructure — 7 December 2026

Local branch `refactor/layered-backend` holds the user-approved layered backend
([plan](backend-restructure-plan.md), [architecture](architecture.md)). Agent-run backend tests
passed (36 unit/API, 16 isolated MySQL); API responses matched `main` except the `createdAt`
format. Next, on user request only: a local browser check of browsing, Google sign-in, checkout,
cancellation and admin pages; then review, merge to `main` and push. A push triggers CI and
GHCR publication; deployment stays a separate operator decision.

Local branch `upgrade/spring-boot-4` continues from it with small admin/validation/query fixes and
the Spring Boot 4.2.0 upgrade (3.5 open-source support ended 30 June 2026). Merging it brings the
restructure too. Before deploying it, check a Docker image build and run the browser checks.

Local branch `refactor/frontend-structure` continues from `upgrade/spring-boot-4` with the
user-approved [frontend restructure](frontend-restructure-plan.md). Merging it brings both
earlier branches. Next, on user request: a browser click-through (sign-in, cart, checkout,
cancellation, admin pages), then merge and push. `npm run lint` is not yet in CI.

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

For this audit, validation is documentation links/anchors, current source references, command
syntax and whitespace only. Prior 32 backend/16 MySQL, 31 frontend, 19 native/five admin results
are historical, not fresh or additive. Validation passed across 25 Markdown documents:
179 local links/anchors, 29 current-guide Bash blocks, 17 repository path references,
balanced historical disclosures and git diff --check. External URLs were not network-checked.
No application tests or remote deployment were run.
