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

Docker work is on `feature/docker`. The user authorized final documentation synchronization,
staging the reviewed 20 files, staged secret scanning, commit and push of that branch only.
Inspect `git status`, `git log` and branch upstream to establish the completed publication state;
do not assume the previous pre-commit HEAD is current. No main merge, deployment or VPS change
is authorized. Historical permissions do not authorize a future new commit/push task.

## Next learning steps

1. GHCR image publication, then automated Docker CI/CD. Agree registry permissions, version/digest
   selection, triggers, health/rollback checks and deployment approval before implementation.
2. Kubernetes after Docker CI/CD, in a separate learning environment.

These are plans, not existing workflows or infrastructure. See [DevOps training plan](devops-plan.md).
Existing GitHub Actions only builds/tests native backend/frontend artifacts; a feature-branch push
alone does not trigger it. Native/AWS phase 6 remains documented and deferred; preserve its
[delivery runbook](unified-staging-deployment.md) and existing applications.

## Verification and remaining work

The preceding review passed 32 backend unit/API tests, 16 isolated MySQL tests, 31 frontend tests,
JAR and TypeScript/Vite builds, four Compose model checks, both Nginx syntax checks and read-only
local HTTP/OAuth-redirect checks. These are historical in this docs-only synchronization; commands
and provenance are in implementation status. Do not rerun or relabel them as new application tests.
Final documentation/ignore validation and the staged secret check passed for the 20 reviewed files.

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
SNPVars remains read-only. No VPS, native MySQL, Caddy, DNS, AWS or GitHub Actions changes are part
of this publication task. The source of truth for chronology is [changelog](changelog.md).
