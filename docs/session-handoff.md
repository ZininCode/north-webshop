# Session handoff — 3 December 2026

## Completed Docker work

Local and remote Compose deployments are complete, including Google OAuth, health checks and
persistent independent MySQL volumes. Remote HTTPS/Caddy/DNS and both existing native remote
applications are operator-confirmed working. Agent-run local persistence checks passed earlier;
remote reboot/restore and detailed browser acceptance are not implied by those reports.

Start with [current implementation status](implementation-status.md) for evidence and limitations.
[README](../README.md#local-docker-compose-optional) lists environment URLs/project/volume names;
[manual Docker procedures](docker-remote-deployment.md) cover build/save/SSH/load and private OAuth
input. Native local execution stays on ports 3000/8090; local Docker uses 3001, and remote Docker
uses HTTPS docker-trade.northgenetics.org through Caddy to loopback 8083. Backend/MySQL stay internal.

## Current GHCR task

Docker baseline commit 85863be is published on `feature/docker`. The new
[GHCR workflow](docker-publishing.md) uses feature/docker push triggers plus optional manual
dispatch, exact branch/event guards, native-CI test commands, linux/amd64 images, full-SHA tags,
source/revision labels and job-scoped token permissions.
The frontend Dockerfile now selects `NGINX_CONFIG`; remote publishing uses nginx.remote.conf and
the local default remains nginx.conf. Native CI, existing Compose/runtime configs and VPS are unchanged.

The user now authorizes staging, secret checking, commit and push of the reviewed GHCR changes
to feature/docker. That push starts the test/build/publish pipeline. No main merge, deployment or
VPS change is authorized. Inspect Git log/status/upstream for source-publication state; do not
confuse a successful source push with a successful GHCR image-publishing run.

## Next learning steps

1. Inspect the first feature/docker push run for passing backend/frontend/publish jobs, both SHA
   tags and digest-summary output. No main registration is needed for push execution; optional
   workflow_dispatch retains that separate prerequisite. Package settings are in the guide.
2. Automatic Docker delivery after GHCR publishing is validated, then Kubernetes in a separate
   learning environment. Native/AWS phase 6 remains preserved/deferred.

Local validation commands/results are recorded once in [implementation status](implementation-status.md).
They passed during implementation; tests/images were not rerun for this trigger/docs follow-up.
Live GHCR triggering, authentication, both image pushes and digest-summary output remain unverified.
The [publishing guide](docker-publishing.md) owns exact image names, full-SHA tag rules, triggers,
UI/CLI instructions and first-run evidence. Trigger/ref-matrix and actionlint checks passed after
the push-trigger addition; tests/images were not rebuilt for that follow-up. These docs ship with
the workflow; future new Git writes require their own task authorization.

## Verification and remaining work

The earlier Docker review/publication checks remain historical in changelog. Do not combine
those counts with the GHCR implementation-task run. No runtime database or running container was changed.

Prepared native logging/home-parent repairs remain unconfirmed; do not redeploy/replay the
successful unified operation to address them. See [targeted repairs](unified-staging-deployment.md#targeted-logging-and-home-parent-repair).
Broader configuration/concurrency/paired-rollback, browser and reboot/restore drills remain open.
The inventory restore/stock-100 request still needs an explicit local-versus-staging target.
Dependency findings remain deferred, not resolved. Do not sum overlapping historical test reports.

## Boundaries

Preserve React/TypeScript/Vite, Java21/Spring .properties/Gradle, standalone JAR, static frontend
and Flyway. No scaffolding or schema reset. Tests use disposable databases, never a running shop.
Keep .env/.env.remote, private Google configuration, credentials, database data, image archives,
checksums and build outputs out of Git. The two environment examples are secret-free.
SNPVars remains read-only. No VPS, native MySQL, Caddy, DNS, AWS or hosted GitHub settings change
is authorized. Only the new local workflow changes Actions; native ci.yml remains unchanged. The source of truth for chronology is [changelog](changelog.md).
