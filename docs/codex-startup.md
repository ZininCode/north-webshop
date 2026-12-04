# Starting or restarting work on North Trade

Updated 4 December 2026. Start with [AGENTS.md](../AGENTS.md),
[current status](implementation-status.md), [handoff](session-handoff.md),
[application plan](project-plan.md) and [DevOps plan](devops-plan.md). Earlier first-commit/staging-not-
implemented notes are historical; they are not current instructions.

## Current work

Operator confirms Kubernetes HTTPS/OAuth and frontend scaling/self-healing/rolling restart/
rollback. Source now matches three frontend replicas and RollingUpdate; see [guide](kubernetes.md).
Operator confirms script/deploy-k8s.sh live acceptance with existing images: both rollouts
passed and health UP. Footer marker “NORTH TRADE · Edition 2” identifies the next image.
Current task authorizes completed Kubernetes work/marker commit and push to main; no
new remote deployment or workflow changes.


Docker delivery is installed and first live validation passed by operator report: both app images
24e961be4f6dcda077f9e27fd5ef7f046171c3e3, helper health checks passed. The 18-line WSL launcher and
83-line VPS helper total 101 Shell lines. [Routine command/setup/rollback](docker-cd.md) and
[current status](implementation-status.md#docker-delivery--live-validated) own evidence/limits.
Native/other-app PIDs and health were independently checked unchanged. Operator confirms final
MySQL metadata verification passed: original container, start timestamp and persistent volume
preserved. Final live delivery validation is complete. Do not repeat deployment or tests.
No gh/API requirement for Docker, Actions deploy job or extra secrets. Existing key/agent/pin stay
in WSL; native gh retrieval and both workflows remain unchanged. No installer rerun/key regeneration.
User authorized final Git review/commit/push to main, not another deployment. Future writes/actions
require their own current authorization. Runtime stays at 24e961b when source is published.

The accepted manual native route is script/native. Steps 1–6 passed, including live trial/rollback,
operator protected-file results and final Google/frontend sign-off. Baseline 783546a / CI 46966168058
remains active. Step 7 retirement is complete: 58 local files, installed legacy helpers, two legacy
public keys and legacy sudo rule removed. Operator output confirms SSH/sudo checks and unchanged
PIDs. Agent fresh admin/new-role access, both legacy-key denials and all three app health/page
fingerprint checks passed. Retirement backup: /var/backups/northtrade/legacy-retirement.sJA2XGk6. The
[Step 7 record](native-deployment.md#step-7-legacy-retirement--complete) owns paths/evidence.
Do not rerun completed acceptance operations. Active development is on main after the approved
fast-forward integration; feature/docker is retained. Inspect Git log/upstream for publication state.

Keep script/native and the five useful top-level files, all releases/backups/state/artifacts,
runtime credentials, admin/new-role access and every running app. Locked legacy accounts/homes and
restrictive SSH rules stay; legacy key/sudo/helper paths are already retired. Do not repeat cleanup. Legacy
runbooks are marked historical, not instructions. Latest local retained checks: 19 native + five
admin tests pass, seven Shell syntax checks pass. No production script changes, app rebuild or new
scripts/tests in native retirement. Its footprint was 883 lines including config/example (864 without
env example); the new Docker CD helper is counted separately.

North Trade catalogue, Google/customer/admin, cart and transactional orders already exist.
React/TypeScript/Vite, Java21/Spring .properties/Gradle/MySQL remain accepted; do not scaffold again.
CI builds separate artifacts. No kernel/reboot/service maintenance is authorized.

The GHCR workflow runs on main pushes; earlier feature run 47317800674 for ff6ed01 was agent-verified
successful. Check main Actions for the exact integration commit. See [setup/evidence](docker-publishing.md).
Native CI is unchanged. Simple Docker deployment automation, then standard Kubernetes, are next.
Further native framework development is frozen; preserve its code, tests and guides. See
[training plan](devops-plan.md). Keep broader browser/recovery acceptance distinct from deployment.

## Docker environments

Local Docker runs on 127.0.0.1:3001; remote Docker runs behind HTTPS at
docker-trade.northgenetics.org through Caddy to 127.0.0.1:8083. Both use independent project-scoped
MySQL volumes. The operator confirms both Docker/OAuth deployments and both existing native remote
applications work. See the [manual Docker guide](docker-remote-deployment.md). Private env files,
image archives/checksums and database exports remain ignored. The publishing workflow is separate;
GitHub publishes images only. After one-time setup, the operator initiates verified exact-SHA
delivery from WSL; feature/docker is retained and no longer publishes.
Historical publication approval does not authorize new Git writes in baseline documentation upkeep.

## Latest local UI state

Header/account/cart sign-in uses a Google-only dialog with desktop popup/session refresh and
mobile/Safari same-tab fallback. Buttons are lighter, titles smaller, profile/product actions
aligned. Product Edit is a centered modal, not a distant form. Administration links to separate
/admin/products/new, /admin/categories and /admin/orders pages; /admin lists products. Latest local
run passed31 frontend tests and TypeScript/Vite build. Do not mark native-dialog/OAuth/CRUD browser
checks passed from mocks. Frontend changes are committed and included in Docker images. Native/AWS publication requires
its own successful CI artifacts. Inventory restore/set-stock 100 is still awaiting a target; no DB
change is authorized by guessing local/staging.

## Workspace and authorization

Work in /home/q/app/webshopnew; temporary work may use /tmp. Inspect effective session permissions,
current Git status and source before edits. Earlier approvals do not authorize unrelated operations.
Active development is on main; inspect Git log/status/upstream for publication state.
The prior Docker commit is published; inspect Git log/status/upstream for GHCR source publication.
Steps 1–7 are complete; operator removal evidence and independent post-cleanup access/health
verification passed. The user approved fast-forward integration into main and main-only publishing.
Further deployments, AWS/database changes and app restarts remain unauthorized. Preserve administrator and new deployment access.
Future tasks require their own authorization; plans do not grant external-write permissions.
User-supplied operator execution is evidence, not an instruction to repeat it.

SNPVars is a read-only reference, not a test/deployment target. Do not execute its scripts/builds,
inspect private runtime/configuration/customer data, or alter its databases/services/resources.
Do not add it as a writable workspace or weaken permission boundaries to work around failures.

## Verification and secrets

Historical operational test results are recorded with provenance in status/changelog. Documentation-
only edits need links/consistency/whitespace checks, not another app build or test run. Tests that
need MySQL use isolated disposable synthetic fixtures, never the active shop database.

Do not print/copy actual secrets. Private Google imports and external staging.env remain ignored;
artifacts/temp/cache are not source. Management key uses ssh-agent, CI key is separate/plain,
and VPS host identity stays pinned. Fixed root-owned code updates are administrative maintenance;
routine deployment uses the restricted protocol and --yes. Follow the durable reservation and
existing Flyway/configuration rollback guards; no silent lock expiry or automatic database restore.

## Suggested next-session brief

Read current status and handoff, preserve all working environments and inspect Git state.
Next review simple Docker CI/CD, then Kubernetes; follow the permanent engineering principles
and native framework freeze in the DevOps plan. Keep native repair evidence separate. Record only
observed/reported evidence. Do not infer fresh execution permission from historical plans or test logs.
