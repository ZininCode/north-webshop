# Session handoff — 3 December 2026

## Latest task: simplified manual native replacement

Implementation and complexity are approved; source publication to feature/docker is requested.
Inspect Git log/upstream for publication state. No remote installation or validation has occurred.
Read [the guide/transition plan](native-deployment.md) and
[exact inventory/results](implementation-status.md#simplified-native-deployment--local-replacement).
19 disposable local tests pass; bash/config checks passed with the documented tooling limitations.
Replacement plus retained small helpers is 854 lines (about 89% smaller than the audited baseline).
Legacy files remain unchanged, so repository size has temporarily increased, not decreased.

New architecture: gh selects an explicit trusted main CI run; SFTP uploads only JAR/checksum/run ID;
root-owned systemd job activates the JAR, retains a DB backup and checks health; AWS CLI publishes
assets then HTML. Only identical SQL/config/history allows ordinary rollback; migration failures
need admin review. Configuration rotation, resumable/paired recovery, custom protocols and historical
troubleshooting are intentionally excluded. There is no operational Python in the new path.

Next: review/approve VPS installation and code-only deployment/rollback, then retire old source/tests
after live acceptance. No native CD/OIDC yet. Keep old framework functional meanwhile; never mix
old/new live operations or assume old helpers understand the new layout. No VPS/AWS/DB/app changes,
legacy removal or main merge are authorized. Future Git writes require current user authorization. Do not execute legacy denied-access probes against
unrelated services. See the guide for confinement/privilege checks still needing live verification.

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
[implementation status](implementation-status.md), historical GHCR checks, separate from the new native tests above.

The read-only audit found native tooling disproportionate to this project. Further conventional
framework development is frozen: preserve code/tests/runbooks without refactoring or deletion.
See the [audit and decision](devops-plan.md#native-deployment-complexity-audit-and-freeze) and
[permanent principles](../AGENTS.md#engineering-principles); use standard tools, focused tests and
harmless security probes. Substantial complexity requires explanation and user approval.

## Next learning steps

1. Simple Docker CI/CD using published images, standard Actions/Compose functionality, private
   configuration, health checks and basic rollback. Automatic VPS delivery is not implemented.
2. Standard Kubernetes in a separate learning environment after Docker CI/CD is reliable.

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
is authorized. This replacement adds no workflow changes; native ci.yml and Docker publishing remain unchanged. The source of truth for chronology is [changelog](changelog.md).
