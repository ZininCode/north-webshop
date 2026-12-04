# Session handoff — 4 December 2026

## Kubernetes — OAuth and frontend experiments verified

Operator confirms https://k8s-trade.northgenetics.org works including Google OAuth.
Frontend scaled from one to three replicas with automatic Service endpoint registration;
Pod deletion self-healed. RollingUpdate with maxSurge 1/maxUnavailable 0, rolling restart
and rollback from revision 3 to revision 2 (recorded as revision 4) succeeded. Backend
and MySQL remained running and unchanged; public health was UP after each experiment.
These are operator-verified results, not agent-run checks. The frontend manifest now
matches three replicas and that strategy; backend/MySQL configuration remains unchanged.
[Kubernetes guide](kubernetes.md) owns launcher usage and manual rollback commands.
The minimal script/deploy-k8s.sh uses existing administrator SSH and kubectl to update
backend then frontend to a supplied full SHA, wait for rollouts and check public health UP.
Failures stop with nonzero status; no automatic rollback. Operator confirms successful
live launcher verification using the existing image SHA: both rollouts completed and
public health returned UP. This validates the launcher path with existing images, not
delivery of a new image. Footer marker “NORTH TRADE · Edition 2” identifies the next image.
Current task authorizes completed Kubernetes work/marker publication to main, not deployment.
Existing workflows remain unchanged.

Current publication checks (agent-run): frontend `npm test` passed 31 tests and
`npm run build` passed TypeScript/Vite. Kubernetes YAML parsing, launcher/guide Bash
syntax, local links and whitespace checks passed. Backend code is unchanged; backend
tests were not rerun locally. Hosted CI/publication results remain separate.


## Latest result: first live scripted GHCR Docker delivery passed

Operator confirms backend/frontend use 24e961be4f6dcda077f9e27fd5ef7f046171c3e3 and the helper's
health checks passed. Do not repeat deployment. Agent post-deployment administrator SSH checks:
native webshop UP, North Genetics ok, Docker UP; unchanged active service PIDs native 1684134,
snpvars 1391563, Caddy 867, Docker 1398753. Operator confirms final MySQL metadata verification
passed: original container, start timestamp and persistent volume preserved. Final live validation
is complete; this MySQL result is operator-reported, not a fresh agent inspection. No deployment
or additional tests needed. Live rollback/DB restore remain separate, unverified acceptance.

Routine delivery from the operator's agent-enabled WSL terminal, after verifying the successful
main Actions publishing run and full SHA in the browser:

```bash
bash /home/q/app/webshopnew/script/deploy-docker.sh FULL_COMMIT_SHA
```

The 18-line local launcher checks only both anonymous public tags, then restricted SSH; no gh login/
API or GitHub deployment secrets. The installed 83-line root-owned VPS helper keeps the fixed
project, MySQL volume/private env, paired pulls, backend/frontend-only update and health checks.
Admin-only --rollback retains the previous pair/local images; live rollback/DB restore remain
unverified. [Canonical routine/setup/security/rollback](docker-cd.md). Native gh retrieval and both
GitHub workflows are unchanged. Existing WSL key/alias/pin are installed; do not regenerate keys or
replay installation. Passphrase/agent use stays local; the agent environment need not be shared.

Temporary installer remains outside Git in /tmp; its full body is removed from docs. No new scripts,
tests/refactoring or another deployment in final verification. Prior local checks remain historical
validations, not new runs. User authorized final review/commit/push to main. Inspect Git log/upstream
for publication state; source push runs CI/GHCR but does not deploy. Runtime remains 24e961b until
another explicitly authorized operator command. feature/docker is retained. No further live actions.

## Active development on main

The approved integration uses a fast-forward from the reviewed feature/docker history. Main is the
active development branch; feature/docker is retained, not deleted. The Docker publisher now accepts
main pushes/manual dispatch only, including all three job guards; native ci.yml is unchanged.
Main pushes run CI/GHCR publication only; Docker deployment starts from the local WSL launcher
through the installed and verified restricted access. Native/AWS deployment stays separate. Inspect Git log/upstream and
the [main CI](https://github.com/ZininCode/north-webshop/actions/workflows/ci.yml?query=branch%3Amain)
and [publishing runs](https://github.com/ZininCode/north-webshop/actions/workflows/docker-publish.yml?query=branch%3Amain)
for the exact integration commit and results. The preparation push to feature/docker starts no
workflows under the main-only policy. The later local Docker implementation above adds only its two
scripts; no workflow/app changes or refactoring.

## Native retirement — Steps 1–7 complete

Baseline 783546a / CI 46966168058 remains active after the successful real trial and rollback.
The operator supplied passing final sudo checks (release/JAR/env, unchanged Flyway history and backup
root:root 0600 / 12,454 bytes) and confirmed manual Google login/frontend verification. Steps 1–6
are complete. No dump restore occurred; broader browser/recovery acceptance remains separate.
The [native guide](native-deployment.md#step-7-legacy-retirement--complete) owns exact
scope, removed manifest and evidence. Do not repeat deployment/rollback or install old tooling.

Step 7 is explicitly approved. The 58 obsolete tracked top-level legacy files are removed locally;
all of script/native and the five useful top-level files remain. Neither Actions workflow nor any
retained code depends on removed filenames; the app unit runs the JAR directly. Fresh local results:
19 native tests + five admin tests pass; seven Shell files pass syntax checks. No app build, new tests,
new scripts or application/workflow source changes. Metrics: Python 7,429 → 490, Shell 1,190 → 306, supporting
config 92 → 87; total 8,711 → 883 physical lines (89.9%). The retained env example adds 19 lines to
the earlier 864 estimate. See [measurement method](implementation-status.md#measured-retirement-reduction--4-december-2026).

**Privileged retirement complete — operator evidence:** the bounded terminal cleanup passed.
Removed /usr/local/libexec/northtrade, the northtrade-ci/northtrade-config public-key files under
/etc/ssh/northtrade-keys and /etc/sudoers.d/northtrade-deployment. SSH/sudo validation passed and
native/snpvars/Caddy activity/PIDs were unchanged. Protected retirement backup:
/var/backups/northtrade/legacy-retirement.sJA2XGk6. No application restart or SSH reload. Do not repeat
cleanup. Keep locked legacy accounts/homes and restrictive SSH block.

**Independent post-cleanup agent evidence:** fresh administrator SSH succeeds; new-role SFTP ls
succeeds (0), new control key rejects harmless unsupported command (126), both former legacy keys
are denied authentication (publickey, 255) using only read-only nt-status. All three public health
checks pass and homepage hashes match recorded acceptance. Native/snpvars/Caddy/Docker service PIDs
remain 1684134/1391563/867/1398753, all active. No live deployment/rollback, app rebuild or SQL/AWS
write was repeated. Docs: 163 local links/anchors, nine Bash blocks and whitespace passed.

Preserve all releases, especially active /opt/northtrade/releases/783546a..., both artifact pairs/ZIPs,
protected backups/state, credentials, admin/new-role access and all running apps. Historical runbooks
are marked and collapsed; current docs use native-deployment.md. The user accepted completion;
retirement was published in ff6ed01. The subsequent approved main integration changes source
publication policy only; no further deployment, cleanup or infrastructure change is authorized.
Native CD/OIDC remain deferred; Docker CI/CD then Kubernetes remain the next learning steps.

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

The [GHCR workflow](docker-publishing.md) runs tests/builds/publishes linux/amd64 backend/remote
frontend images on main pushes, with full-SHA tags and publisher-only package-write permission.
Native CI and frontend defaults are unchanged. Earlier feature publishing run 47317800674 for
ff6ed01 was agent-inspected as successful. The main integration needs its own hosted results, linked
above; optional manual dispatch remains separately unverified. Historical local test evidence stays
in implementation status/changelog and is not a new run for this branch transition.

The read-only audit found native tooling disproportionate to this project. Further conventional
framework development remains frozen; Step 7 retired its exclusive code/tests/access. Preserve
historical runbooks/Git history and the simplified route.
See the [audit and decision](devops-plan.md#native-deployment-complexity-audit-and-freeze) and
[permanent principles](../AGENTS.md#engineering-principles); use standard tools, focused tests and
harmless security probes. Substantial complexity requires explanation and user approval.

## Next learning steps

1. Use the accepted single-command Docker delivery for future approved releases; keep rollback,
   broader browser and restore acceptance distinct. No deployment job or extra secrets in GitHub.
2. Standard Kubernetes in a separate learning environment after Docker CI/CD is reliable.

## Verification and remaining work

The earlier Docker review/publication checks remain historical in changelog. Do not combine
those counts with the GHCR implementation-task run. No runtime database or running container was changed.

Legacy repair observations are historical, not pending maintenance; the old framework is retired
locally under Step 7. Do not rerun repair/provisioning or replay a completed operation.
Broader browser and reboot/restore drills remain open. Advanced legacy configuration/concurrency/
paired-recovery scenarios are historical limits, not pending replacement features.
The inventory restore/stock-100 request still needs an explicit local-versus-staging target.
Dependency findings remain deferred, not resolved. Do not sum overlapping historical test reports.

## Boundaries

Preserve React/TypeScript/Vite, Java21/Spring .properties/Gradle, standalone JAR, static frontend
and Flyway. No scaffolding or schema reset. Tests use disposable databases, never a running shop.
Keep .env/.env.remote, private Google configuration, credentials, database data, image archives,
checksums and build outputs out of Git. The two environment examples are secret-free.
SNPVars remains read-only. Step 7 cleanup is complete; further VPS mutations require new authorization; no native MySQL, Caddy, DNS, AWS or hosted
GitHub settings changes are authorized. Both GitHub workflows remain unchanged; Docker delivery is operator-initiated from WSL. The source of truth for chronology is [changelog](changelog.md).
