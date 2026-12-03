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

## GHCR status and engineering direction

The [GHCR workflow](docker-publishing.md), published in `0200cfb`, runs tests and builds/publishes
linux/amd64 backend/remote frontend images on feature/docker pushes, with full-SHA tags and
publisher-only package-write permission. Native CI and local frontend defaults are unchanged.
The operator reports publication succeeded on the second attempt after temporary Maven Central
rate limiting. No run URL/SHA/digests were supplied for agent inspection. Optional manual dispatch
remains separately unverified; its default-branch prerequisite does not apply to push execution.
The publishing guide owns names, tagging, triggers and commands; historical local checks are in
[implementation status](implementation-status.md), not new runs for this documentation update.

The read-only audit found native tooling disproportionate to this project. Further conventional
framework development is frozen: preserve code/tests/runbooks without refactoring or deletion.
See the [audit and decision](devops-plan.md#native-deployment-complexity-audit-and-freeze) and
[permanent principles](../AGENTS.md#engineering-principles); use standard tools, focused tests and
harmless security probes. Substantial complexity requires explanation and user approval.

## Next learning steps

1. Simple Docker CI/CD using published images, standard Actions/Compose functionality, private
   configuration, health checks and basic rollback. Automatic VPS delivery is not implemented.
2. Standard Kubernetes in a separate learning environment after Docker CI/CD is reliable.

This task authorizes a documentation commit/push to feature/docker, which triggers GHCR publishing.
It authorizes no merge, deployment, VPS changes or native framework changes. Future sessions must
inspect Git status/log/upstream and obtain current authorization for new external writes.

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
