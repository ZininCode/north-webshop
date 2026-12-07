# Change history

This is a chronological evidence record, not a current runbook or pending-task queue.
Statements such as “pending”, “uncommitted” or “not deployed” describe their entry's time;
later entries and [current status](implementation-status.md) supersede them. Retired scripts
and commands are historical references only. Do not replay old setup/repair/cleanup.

## 7 December 2026 — README without history or plans

At the user's request the README is now a timeless reference: setup, run, build, deployment
commands and architecture only. Dated notes, verified baselines, operator-reported results,
deployment state, test counts and remaining/deferred work were removed from it; they stay in
[current status](implementation-status.md), this changelog and the plans. Dated wording was also
removed from one sentence each in the Kubernetes and native guides. Documentation only.

## 7 December 2026 — Quick Deployment section

README now opens with a **Quick Deployment** section: the four commands, default Git HEAD versus an
explicit SHA, CI-first rule, sequential stop-on-failure for `deploy-all.sh`, access needed per
environment, public URLs, health-check commands and rollback links. Repeated command blocks in the
README's environment sections were replaced by links to it; the Docker, remote Docker, Kubernetes
and DevOps-plan wording that asked the operator to copy a SHA by hand now describes the default.
Records the agent-inspected result of the first merged `ci.yml` run (e4946d7, run 47885157673: all
three jobs passed). Script change: `deploy-docker.sh` now names the missing image in its error, like
`deploy-k8s.sh`; checks are otherwise unchanged. No live deployment.

## 7 December 2026 — Shorter routine deployment commands

At the user's request: `deploy-native.sh`, `deploy-docker.sh` and `deploy-k8s.sh` take the SHA as an
optional argument; without it they deploy the current Git HEAD. Each prints the SHA first. New
13-line `deploy-all.sh` resolves the SHA once and runs Docker, Kubernetes and native in turn,
stopping at the first failure. `deploy-k8s.sh` now also checks anonymously that both public images
exist before SSH, as the Docker launcher does, so an unpushed or unpublished HEAD cannot stop the
Recreate backend. All other checks are unchanged. Agent-run in a temporary clone with stubbed
docker/ssh/gh/sftp/aws, started from outside the repository: default HEAD and explicit older SHA,
too many arguments, invalid SHA, missing images (no SSH), no CI run, deploy-all order and stop on a
Kubernetes failure; Bash syntax and shellcheck; the image check against real GHCR (e4946d7
published, an unknown SHA not). No live deployment.

## 7 December 2026 — Single-command native deployment

At the user's request: `script/deploy-native.sh FULL_COMMIT_SHA` runs the existing native route as
one command, like the Docker and Kubernetes launchers. It finds the successful main `ci.yml` run for
that exact SHA, downloads with the unchanged `artifacts.sh` into a temporary folder renamed when
complete, and deploys with the unchanged `deploy.sh`. An existing `artifacts/native/release-SHA`
folder is reused without GitHub after its commit, run ID, backend checksum and frontend archive are
re-verified, so retries and redeploys work after artifact expiry. `script/native/` is unchanged.
Agent-run: Bash syntax, shellcheck, synthetic stubbed runs of all failure and reuse paths, the
lookup query against GitHub's public API (run 47885157673 for e4946d7), 19 existing native tests.
No live deployment.

## 7 December 2026 — Branches merged and pushed

The user reported testing the restructured app at the local URL and asked to commit and push.
`main` was fast-forwarded to `refactor/frontend-structure` (bringing `refactor/layered-backend`
and `upgrade/spring-boot-4`) and pushed to `origin/main`. The push runs the merged `ci.yml`; its
result was not inspected here. No deployment was made.

## 7 December 2026 — Documentation brought up to date

At the user's request, on local branch `refactor/frontend-structure`: README (GitHub front page),
status, handoff, `AGENTS.md`, project plan, CI, browser checklist and account guide now describe
the three unmerged branches together. README: one CI workflow, `npm run lint`/`test`/`build`,
current test counts (39 unit/API, 18 MySQL, 41 frontend), **Place order** and `:-` prices, a
note that live environments still run earlier releases, and corrected rollback wording (only the
native release script rolls back automatically). Status and project plan record MySQL 8.0's end of
support as unplanned work. The old `#!/` bookmark check was replaced by a not-found page check.
Documentation only; links and anchors checked, no application tests rerun.

## 7 December 2026 — Image publishing merged into CI

At the user's request, on local branch `refactor/frontend-structure`: the separate
`docker-publish.yml`, which repeated the backend and frontend tests before publishing, was removed
and its publish job moved unchanged into `ci.yml`. It runs after both test jobs of the same run,
only on main pushes and manual main runs, so each main push tests once. Main runs are no longer
cancelled by newer pushes; pull request runs still are. The cart button now says **Place order**
and displayed prices end in `:-` without `NZD`. Agent-run check: actionlint 1.7.12 (Docker image)
reports no errors, only two existing shellcheck info notes. Not yet run on GitHub; not pushed.

## 7 December 2026 — Frontend restructured

User-approved [plan](frontend-restructure-plan.md), on local branch `refactor/frontend-structure`
(built on `upgrade/spring-boot-4`). The frontend moved from `shop.tsx`, `catalogue.ts` and
`navigation.ts` to `api/`, `pages/` and `components/` with `session.tsx`, `cart.ts`, `money.ts`
and `hooks.ts`; no "catalogue" grouping. React Router replaces the custom navigation (the old
`#!/` bookmark conversion was removed; unknown paths show a not-found page). One API client
reuses the CSRF token and fetches it again once after a 403. Order pages show prices as
`24.90:-`; the add-product form no longer assumes category 1. Added Prettier, ESLint, Vitest,
Testing Library and jsdom; removed the custom esbuild/`node:test` runner. React 19.2.6 became
19.2.9 because React Router 8.5.3 requires it.

Agent-run validation: lint clean, 41 Vitest tests passed, build passed; production-build smoke
test against the running local backend (read-only requests). Not pushed, merged, deployed or
browser-checked.

## 7 December 2026 — Spring Boot 4.2.0 upgrade and small backend fixes

On local branch `upgrade/spring-boot-4` (built on `refactor/layered-backend`), at the user's
request. Spring Boot 3.5.16 had been in the project since its first commit; 3.5 open-source support
ended 30 June 2026. The backend now uses Spring Boot 4.2.0 with the new modular starters (`webmvc`,
`security-oauth2-client`, `flyway`, matching `-test` starters). Code changes were import moves and
Jackson 3's `asString()`. Error responses no longer include `type: about:blank` or `instance`; the
frontend reads only `detail`.

`server.error.include-*` became `spring.web.error.include-*`; Boot 4 ignores the old keys (both
values are `never`, also the default, so nothing leaked). Small fixes in the same branch: clear
admin messages for duplicate category names, deleting a category with products, deleting an ordered
product and an unknown category (404); image paths may not contain `..` (the frontend pattern also
escapes `/`, without which browsers ignored it); product lists and details load categories in one
query; search relies on the case-insensitive collation instead of `lower()`. New tests:
`CategoryControllerTest`, `ProductRequestTest`, admin error messages and Google sign-in redirect
wiring.

Agent-run validation: 39 unit/API and 18 isolated MySQL tests passed, no deprecation warnings;
`bootJar` built without private files; 45-call API comparison as described in current status;
identical Flyway checksums in 11.7.2 and 12.11.0; frontend tests and build passed. Not pushed,
merged, deployed or browser-checked.

## 7 December 2026 — Pre-existing backend issues fixed

On branch `refactor/layered-backend`, at the user's request: requests without a signed-in user
now return 401 instead of 403 (missing CSRF tokens and non-admin customers stay 403; the
frontend shows the same sign-in message for both); the parameter error detail is now
`Invalid request parameters.` instead of `Invalid catalogue parameters.`; the sign-in upsert
uses MySQL's row alias (`AS incoming`, MySQL 8.0.19+) instead of deprecated `VALUES()`;
deprecated `content().json(…, true)` test assertions use `JsonCompareMode.STRICT`; long test
lines are wrapped; README explains that local sign-in must start on `127.0.0.1`, not `localhost`
(a sign-in started on `localhost` fails with `authorization_request_not_found`, reproduced locally).

Agent-run validation: backend `test localIntegrationTest` 36 unit/API and 16 isolated MySQL
tests passed with no compiler deprecation warnings; frontend `npm test` 31 passed and
`npm run build` passed. Not pushed, merged or deployed.

## 7 December 2026 — Backend restructured into standard layers

User-approved restructure on branch `refactor/layered-backend`, following
[the plan](backend-restructure-plan.md). The `catalogue` and `shop` packages were replaced by
`controller/`, `service/`, `repository/`, `model/`, `dto/` and `exception/`. Customers and orders
moved from `JdbcTemplate` and `Map` results to Spring Data JPA entities and typed records;
row locks use `@Lock(PESSIMISTIC_WRITE)` and were confirmed as `SELECT … FOR UPDATE` in the
Hibernate SQL log. Services throw domain exceptions instead of `ResponseStatusException` and no
longer receive security types. Admin rights are checked by one `@PreAuthorize` on
`AdminController`, still reading the database role on each request; an initial filter-level rule
returned an empty 403 instead of the existing `Administrator access required.` detail and was
replaced. API paths, status codes, JSON fields, messages, schema, configuration and dependencies
are unchanged; the only response difference is the `createdAt` format (ISO-8601 instant with
microseconds), which the frontend parses to the same time.

Agent-run validation: `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest --no-daemon`
passed 36 unit/API and 16 isolated MySQL tests after every step (baseline on `main`: 32 and 16);
`bootJar` built. A temporary scratch test compared 45 API calls between `main` and the branch on
fresh isolated MySQL databases. Not run: frontend tests, browser checks, CI. Not merged to `main`,
not pushed and not deployed.

## 4 December 2026 — Project documentation audit

Reconciled current status, plans, startup/handoff, README and environment/CI/verification guides
with source, scripts, workflows, Git history and recorded operator evidence. Native Steps 1–7,
Docker delivery and Kubernetes training are complete; Kubernetes new-version rollback is
verified, Docker live rollback/DB restore remain unverified. Removed obsolete current setup
instructions, stale legacy protocol/permission advice and duplicated task narratives; preserved
historical runbooks, decisions and test provenance. Native/Docker/Kubernetes runtime versions
are distinguished from newer source commits. Documentation-only local links/anchors, references,
Bash command syntax and whitespace validation; no application tests, remote operations, code/
configuration/workflow changes. Validation passed across 25 Markdown documents: 179 local links/anchors, 29 current-guide
shell blocks parsed without execution, 17 current-guide repository path references and
git diff --check.
External URLs were retained but not network-checked. The initial audit was left uncommitted
for review. Subsequent user-approved final review retained the original Docker archive checksum
and native measurement method, confirmed documentation-only scope and authorized commit/push
to main. No additional deployment is authorized.

## 4 December 2026 — Kubernetes training completed

Operator confirms single-command deployment of bf34334ea1a938b9fdd97b06351f7c3c4682a806,
rollback to 24e961be4f6dcda077f9e27fd5ef7f046171c3e3 and successful redeployment of
bf34334e. Synchronized both manifest image references to that current runtime. Condensed
README/Kubernetes guide and reconciled current records; documented routine launcher and
single-node, manually triggered automation, backend Recreate and manual rollback limits.
Local YAML/reference/Bash/link/whitespace checks passed; no new application test run,
workflow change or remote deployment. Current task authorizes commit/push to main only.

## 4 December 2026 — Live launcher accepted; next image marker

Operator confirms live Kubernetes launcher verification using the existing image SHA:
both rollout checks passed and public health returned UP. Added harmless visible footer
“NORTH TRADE · Edition 2” to distinguish the next frontend image. Agent-run frontend
`npm test`: 31 passed; `npm run build`: TypeScript/Vite passed. YAML parsing, launcher/
guide Bash syntax, local links and whitespace passed. Backend source unchanged; no new
local backend test run. User authorizes completed Kubernetes implementation/documentation
commit and push to main to trigger existing CI/image publication; no remote deployment
or workflow changes. New image delivery and hosted Actions results remain separate.

## 4 December 2026 — Minimal Kubernetes launcher

Added script/deploy-k8s.sh: validates one full SHA, uses existing administrator SSH,
prints previous image pair, updates backend/frontend sequentially with rollout waits,
then verifies public health UP. Errors stop with nonzero exit; no automatic rollback.
Documented local usage, explicit migration-compatible manual rollback and manifest image
reconciliation. No workflow, native/Docker, database/storage or Kubernetes manifest changes.
Local Bash syntax, isolated command-stub checks and documentation/whitespace checks passed;
no remote deployment, commit or push. Live launcher acceptance remains pending.

## 4 December 2026 — Kubernetes frontend live state reconciled

Operator confirms HTTPS/Google OAuth, frontend scaling 1 → 3, automatic Service endpoint
registration, Pod-deletion self-healing, RollingUpdate (maxSurge 1/maxUnavailable 0),
rolling restart and rollback revision 3 → 2 recorded as revision 4. Backend/MySQL stayed
running unchanged; public health UP after every experiment. Updated only frontend replicas/
strategy in manifests. Inspected existing CI/publishing source and documented proposed
operator-initiated kubectl CD using matching full-SHA GHCR images, no new framework,
GitHub secrets or workflow edits. Local YAML/document/shell/whitespace checks only;
no repeated remote experiment, deployment, commit or push. Backend rollback/DB restore
remain unvalidated; CD is proposed only.

## 4 December 2026 — Kubernetes Google OAuth prepared

Operator reports all Kubernetes Pods running, initialized MySQL/storage and public HTTPS
through Caddy. Added google profile alongside local, dedicated private OAuth Secret
references, public callback/frontend URL, Secure cookies and fixed HTTPS Nginx headers.
Reused existing images; no application, workflow, native/Docker or storage/DB changes.
Updated exact transfer/Secret/validation/rollout instructions. Local YAML/configuration,
link, shell syntax and whitespace validation only; remote rollout/login remain pending.
No remote execution, commit or push.

## 4 December 2026 — Kubernetes stage 1 prepared

Added standard manifests and an operator guide for an isolated namespace, single app
replicas, MySQL StatefulSet/static Retain local PV, private Secret inputs, resource budgets
and probes. Reused matching full-SHA GHCR images with a Kubernetes HTTP Nginx override.
OAuth/HTTPS and live deployment remain deferred. No existing deployment/workflow edits,
remote execution or Git commit/push. Local YAML/document checks only; no new app test run.

## Final MySQL preservation verification completed — 4 December 2026

Operator confirms read-only metadata verification passed after the first scripted Docker delivery:
original MySQL container, start timestamp and persistent volume were preserved. This completes the
remaining live validation item for the 24e961be4f6dcda077f9e27fd5ef7f046171c3e3 delivery, alongside
earlier operator image/health confirmation and agent native/other-app health/PID checks. MySQL
metadata result is operator-reported, not a new agent inspection. Live rollback/DB restore remain
unverified. Reconciled current status, routine guide, startup/agent notes and session handoff.
Documentation-only commit/push to main authorized; no tests, deployments or implementation changes.

## First live scripted Docker delivery passed — 4 December 2026

Operator confirms first WSL-initiated GHCR delivery succeeded for
24e961be4f6dcda077f9e27fd5ef7f046171c3e3, both backend/frontend images and helper health checks.
Agent did not repeat deployment. Fresh agent read-only checks: native webshop UP, North Genetics ok,
Docker UP; active native/snpvars/Caddy/Docker PIDs unchanged at 1684134/1391563/867/1398753. Docker
MySQL container/volume metadata needs interactive sudo; operator commands supplied and evidence
pending. No raw database/env/secret inspection. Live rollback/DB restore remain unverified.

Consolidated current README/deployment/architecture/status/handoff/setup guidance for installed,
live-validated delivery and routine single-command use. CI/GHCR remain unchanged and publication
never deploys; private key stays in WSL. Temporary installer body removed from docs and kept outside
Git. Prior implementation checks remain evidence, not fresh test reruns. User authorized final
Git review/commit/push to main; no additional scripts/tests/refactoring or another deployment.
Git log/upstream own final publication state; runtime remains 24e961b after source publication.
Final review passed: 180 local documentation links/anchors, removed-legacy references, whitespace
and Git path/credential checks; only the two deployment scripts are new executable source.
MySQL metadata verification remains pending operator sudo output, not silently counted as passed.

## Docker dedicated-key access accepted — 4 December 2026

Operator loaded the dedicated encrypted key in the local WSL agent and ran the invalid-SHA probe.
Response "ERROR: Expected a full lowercase commit SHA." confirms SSH authentication and root forced
sudo/helper execution, with rejection before Docker operations. Together with preceding agent
ownership/helper hash/group/SSH Include, administrator access, unchanged PIDs and healthy Docker
checks, setup/access is accepted. First live deployment command for the reviewed 24e961b public pair
is ready for the operator; no deployment/rollback was executed by the agent. Temporary installer
stays outside Git. No commit/push.

## Docker setup applied; final key acceptance pending — 4 December 2026

Operator ran the temporary installation script and supplied output truncated after the nz policy
comparison. Fresh agent checks confirm the Docker SSH Include is present, role UID:GID 992:982 has
only its primary group, helper hash matches source, and Docker directories/config/helper/key paths
are root-owned with intended modes (env 0600). Fresh administrator SSH succeeds, service PIDs are
unchanged and Docker public health is UP. The sudo-rule path is protected by /etc/sudoers.d 0750;
an unprivileged existence probe was inconclusive, not evidence that the rule is missing. No setup
replay. Final dedicated-key/forced-sudo acceptance remains pending: the agent session has no signing
agent for the passphrase-protected key. Operator must use the WSL agent and invalid-SHA probe,
which performs no deployment. Do not supply a real SHA until this passes. No commit/push.

## Docker launcher simplified; SSH/VPS setup staged — 4 December 2026

The operator removed the Docker gh authentication/API requirement and assumes browser verification
of successful main publication/SHA. Launcher reduced from 30 to 18 lines: explicit SHA, anonymous
manifest checks for both public images, restricted SSH. Existing CI/publishing/native gh retrieval
and the 83-line VPS helper logic are unchanged (101 Shell lines total). Earlier gh CLI installation
is left intact; Docker needs no login or extra auth. Current docs remove the obsolete login steps.
Existing dedicated key confirmed passphrase-protected, q-owned/private 0600/public 0644, fingerprint
SHA256:U6ohvf9EeABb1xytB7v6ENaX6QpazKL8VpmJawmpu3s. No regeneration or private-key transfer.

User approved continued SSH/VPS setup, without application deployment. Agent administrator preflight
confirmed matching installed Compose/Nginx hashes, absent new setup paths, unchanged native/snpvars/
Caddy/Docker PIDs and existing Docker config nz ownership. sudo needs a password. Only helper/public
key/SSH/sudo snippets staged at /tmp/northtrade-docker-setup.nf8xaPHO with matching hashes; privileged
installation awaits operator terminal output. Exact bounded block in docker-cd.md parsed locally.
No helper invocation with real SHA, pull/up/restart, private-env copy, app change, commit or push.
Simplified launcher command-double success/failure/cleanup/no-gh cases, Bash syntax and actionlint
passed. Both real public image manifests for 24e961b were fetched anonymously with an empty Docker
config after sandbox network escalation; no image layers pulled or Docker daemon operation. Actions
success remains operator-verified in the browser, not inferred from image availability.

## Earlier local WSL preparation (gh login now superseded for Docker) — 4 December 2026

Approved Step 1 installed official gh 2.106.1 to ~/.local/bin/gh after archive checksum verification;
no pre-existing gh CLI/standard credential file/token env was available in the agent session.
Created Docker-only ~/.ssh/northtrade-docker.conf and prepended its Include to user config, mode
0600 under existing 0700 .ssh. Kept native config/pinned host file byte-identical; exact effective
administrator/native configurations match before/after. Docker alias strict host pin, dedicated
identity and options/ownership/modes passed local checks, with no SSH connection. No private key
or token printed, generated by the agent, staged or uploaded. Operator terminal key generation,
browser GitHub login and agent loading commands were supplied; completion remains pending. Step 1
is partial, not VPS-ready yet. No repository code changes, commit/push, GitHub secret or VPS change.

## Operator-initiated Docker delivery from WSL — 4 December 2026

Revised the uncommitted Docker delivery implementation at user request before publication. Removed
the proposed Actions deploy job and its enablement/secrets setup; existing CI and Docker publishing
workflows are unchanged. GitHub publishes only. Added a 30-line local WSL launcher that verifies
the selected SHA's latest trusted main publishing run, all three successful publishing jobs and
both public image manifests before restricted SSH. The dedicated key/pin/authentication stays
local in WSL; no extra GitHub secrets. Retained the 83-line VPS helper with only its caller comment
changed; exact images, root-owned code/configuration, MySQL/env protection, health checks, flock
and administrator-only local-image rollback are preserved. Total Shell implementation: 113 lines.
Current docs now describe operator initiation and pending setup, not automatic deployment on publish.

Reuse prior local VPS-helper/Compose/sudo validations because executable helper logic is unchanged.
Fresh launcher command-double success/denial/failure checks, Bash syntax, actionlint, local alias
parsing, 180 documentation links/anchors, obsolete-config/credential-pattern review and whitespace
checks passed; both workflows are byte-identical to HEAD. Limits are recorded in implementation status. No extra test suite,
framework, commit/push, network credential setup or VPS connection/mutation. First installation,
restricted-access acceptance and live deployment/rollback remain separately authorized work.

## Main development and publishing policy — 4 December 2026

The user approved publishing a preparation commit on feature/docker, then fast-forwarding/pushing
main and verifying CI/GHCR on main. Main is the active development branch; feature/docker is retained.
Docker publishing changes only its push branch and all three exact-ref job guards from feature/docker
to main. Native CI, permissions, test/build/publish commands and application source stay unchanged.
Updated current branch/trigger notes in README, deployment guides, architecture/project/DevOps plans,
implementation status, startup/agent guidance and handoff. Corrected README's stale pending-native-
cutover paragraph; native Steps 1–7 remain accepted and complete. Historical records are unchanged.
Earlier feature publishing run 47317800674 for ff6ed01 was independently inspected as successful.
Main result evidence is the hosted run for the integration SHA, not the preparation branch push.
Final local validation passed: actionlint 1.7.12 with ShellCheck disabled on both workflows,
162 local documentation links/anchors, removed-script reference review, credential-pattern check
and git diff --check. Application/operational tests were not rerun.
No extra scripts/tests/refactoring or VPS/AWS deployment; no branch deletion. Git log/upstream and
Actions own exact integration commit and publication results.

## Native transition accepted; final publication review — 4 December 2026

The user accepted the native simplification and completed transition, and explicitly authorized
review/commit/push to feature/docker in ZininCode/north-webshop. Main merge remains unauthorized.
Current status/handoff and deployment instructions reflect Steps 1–7 complete; historical runbooks
retain their clearly marked evidence. Reconciled stale publication restrictions and a transition-only
implementation note. The final review checks tracked file paths/content, retained dependencies,
documentation links and whitespace. No new tests, refactoring, deployment or infrastructure work.
Earlier 19 native and five admin-helper test results are retained evidence, not fresh reruns.
Publication state is owned by Git log/upstream; source push does not prove a successful GHCR run.

## Native Step 7 VPS retirement verified — 4 December 2026

Operator terminal output confirms the bounded privileged cleanup passed: exclusive installed legacy
helpers, northtrade-ci/northtrade-config public keys and legacy sudo rule removed. SSH/sudo validation
passed, northtrade-simple sudo rule retained, native/snpvars/Caddy activity/PIDs unchanged. Protected
retirement backup retained at /var/backups/northtrade/legacy-retirement.sJA2XGk6. No application
restart or SSH reload. Locked legacy accounts/homes and restrictive SSH block remain.

Agent independently verified fresh administrator SSH, upload SFTP listing (0), control-role harmless
unsupported-command rejection (126), and both former legacy keys denied authentication (publickey,
255) using only read-only nt-status. Native/Docker health UP, North Genetics health ok; all homepage
hashes match baseline. Service PIDs unchanged: native 1684134, snpvars 1391563, Caddy 867, Docker
1398753, all active. Steps 1–7 complete. Earlier local 19 native + five admin tests remain valid;
no code changed since those tests. No live deployment/rollback repeated, SQL/AWS writes, app builds,
commit, push or merge. Current documentation reconciled to completed retirement.

## Native Step 6 signed off; Step 7 local retirement — 4 December 2026

Operator supplied successful post-rollback protected-file checks: baseline path, JAR/env SHA-256,
unchanged Flyway history and backup root:root 0600 / 12,454 bytes. Manual Google login/frontend
verification passed. Steps 1–6 are complete; no dump restore or repeated deployment/rollback.
The operator explicitly approved the reviewed Step 7 legacy retirement scope, retaining the five
useful top-level files, simplified native infrastructure, releases, backups/state, runtime credentials
and all running applications. No commit/push/main merge is authorized.

Agent confirmed neither Actions workflow nor retained code references any of the 58 removed files;
admin-helper imports are standard-library only. Removed exactly those 58 local legacy files.
Fresh retained local checks: 19 native tests + five admin-helper tests passed; syntax passed for seven
Shell files. No tests added, replacement scripts, application builds, dependencies or workflows changed.
Measured tracked script tree before/after: Python 7,429 → 490; Shell 1,190 → 306; config 92 → 87;
total 8,711 → 883 physical lines (7,828 removed / 89.9%). The 19-line env example is retained and was
excluded from the earlier 864 estimate. The earlier 7,963 audit covered legacy code alone.

Agent preflight: fresh administrator SSH, new SFTP listing and harmless control-wrapper rejection
(126) passed; installed legacy directory matched 16 expected helper files; app unit runs the JAR
directly. Native/snpvars/Caddy PIDs remain 1684134/1391563/867. Non-interactive sudo needs a password;
a bounded inline terminal cleanup block was supplied for operator execution. Privileged VPS retirement
and post-cleanup remote acceptance are pending evidence. Unprivileged broad unit scan/Docker listing
were permission limited; no complete installed schedule/container dependency claim. Current docs
point to native-deployment.md; retained legacy runbooks are clearly marked historical/collapsed.
Fresh pre-cleanup health/homepage checks passed for all three apps with matching recorded hashes;
Docker daemon PID 1398753 also unchanged. Docs: 163 local links/anchors, nine native-guide Bash blocks
and git diff --check passed. These checks do not claim privileged retirement completed.

## Native Step 6 baseline rollback executed — 4 December 2026

Agent executed the approved existing rollback command for 783546a / CI 46966168058 (exit 0).
Native PID 1684134 is healthy; retained baseline HTML/JS/CSS/font bytes, S3 metadata, catalogue
and Google redirect matched. Docker/North Genetics health/page fingerprints/service PIDs stayed
unchanged. Workflow checked previous JAR/environment/history before activation; no dump restored.
Independent post-rollback operator sudo verification and manual newer-design/Google/basic UI checks
are pending. [Rollback evidence and Step 7 proposal](native-deployment.md#step-6-rollback--complete)
are recorded; no legacy retirement, extra scripts, application builds/tests, commit or push.
Documentation validation passed: 155 local links, 10 Bash blocks parsed with bash -n, credential-pattern
check and git diff --check. Application tests/builds were not rerun for this operational task.

## Native Step 5 signed off; baseline rollback ready — 4 December 2026

Operator sudo output confirms current trial path 2b6783b, all three trial/baseline/environment SHA-256
checks OK, backup pre-2b6783b5761420cd810bc0103a3209fc15ada3f8-20261204T002322Z.KrtgC3.sql
root:root 0600 and 12,454 bytes, backup/state directories 0700, previous pointer baseline 783546a,
code-only marker present and exact Flyway history comparison passed. Together with earlier agent
workflow/HTTP/isolation and operator Google/basic UI checks, Step 5 is complete. No dump contents
or environment values were disclosed; metadata verification is not a database restore drill.

Recorded evidence in the [trial record](native-deployment.md#step-5-controlled-trial--deployed).
Step 6 is ready for separate approval to restore baseline 783546a / CI 46966168058 and its newer
frontend design using the existing rollback command. Nothing rolled back, restored, retired,
committed or pushed. No agent remote commands, new scripts or application test/build reruns.

## Trial Google/UI acceptance reported; final sudo checks prepared — 4 December 2026

Operator confirms Google login and basic webshop functionality passed and the older trial design
appears as expected. This resolves the requested manual Step 5 UI check, without implying checkout,
admin or broader browser acceptance. Protected backup/JAR/environment verification remains pending.
Updated the [read-only sudo block](native-deployment.md#protected-verification--completed) to
check known checksums, nonempty backup metadata, previous pointer, code-only marker and exact Flyway
history comparison using standard mysql/cmp. No diagnostic script or database mutation is involved.

Step 6 is prepared for separate approval after returned verification: restore retained baseline
783546a / CI 46966168058 backend and newer frontend design through the same workflow, never by
restoring the SQL dump. No remote commands, app tests/builds, rollback, legacy retirement or Git
publication were performed in this documentation/command-preparation task.

## Native Step 5 trial deployed; independent confirmation pending — 4 December 2026

Under explicit approval, agent ran the existing simplified deploy.sh with northtrade-staging AWS
profile and retained trial pair 2b6783b / CI 46494995206. Preflight found no legacy reservation or
simplified job, both pairs' checksums passed, and all sites were healthy. Workflow exited 0 after
root backup/check/activation, frontend publication and successful CloudFront invalidation wait.
No failure, retry or improvised recovery occurred. Native PID changed 1391559 to 1668090 as expected.

Agent post-checks passed: native local/public UP, trial S3 commit/HTML/JS/CSS bytes, 8 categories,
14 products/detail lookup, login availability and HTTP 302 to Google (no OAuth values logged).
Docker webshop stayed UP with 14 products/unchanged HTML; North Genetics stayed status ok with
unchanged HTML/PID 1391563; Caddy 867 and Docker daemon 1398753 unchanged. No other-app changes.

Recorded exact evidence and requested independent protected JAR/environment/baseline/backup metadata
plus browser Google/UI verification in the [trial record](native-deployment.md#step-5-controlled-trial--deployed).
Those confirmations remain pending; backup creation/nonempty/protection checks passed through the
root workflow but the agent cannot independently inspect its private directory without interactive
sudo. Baseline pair/ZIPs preserved. Step 6 migration-aware rollback is prepared for separate approval,
not executed. No database restore, new scripts, legacy retirement, app build/tests or Git publication.

## Native Step 4 live access/isolation checks passed — 4 December 2026

Agent-run standard SSH/SFTP tests authenticated both dedicated keys. Synthetic inbox canary uploaded,
downloaded byte-identically and removed; jail traversal remained confined and a jail-root write was
denied. Upload exec/shell and control exec/shell/arbitrary sudo requests were rejected; control SFTP,
PTY and both TCP-forwarding directions were denied. No deploy/rollback command or service-stop
probe was sent. Agent/X11 forwarding were not separately exercised; effective policy disables them.

Fresh administrator access and local/public UP health passed before/after; native PID stayed 1391559,
public HTML matched baseline, no job instances loaded and legacy status returned active:null. Final
jail/inbox listings were clean; local synthetic files removed. No application/config/database/AWS
changes, legacy disablement or new diagnostic script. These are live access checks, not deployment,
backup or rollback evidence; detailed results are in the [guide](native-deployment.md#step-4-access-and-isolation--verified).

Prepared ignored local baseline/trial pairs from retained verified CI ZIPs; payload checks and actual
CI frontend --check preflights passed. Step 5 controlled restart/S3 publication/CloudFront invalidation
is prepared for separate approval and requires one operator/no concurrent publishers. No jobs ran,
no app builds/tests were rerun, and no Git publication was authorized.

## Native Step 3 installed; final sudo-listing check corrected — 4 December 2026

Operator output confirms SSH/sudo validation, unchanged nz/legacy effective policies, locked dedicated
accounts (upload 994:984, control 993:983) with only primary groups, protected keys/rules and only
inbox ownership assigned to upload. Control has exactly the two NOSETENV/NOPASSWD systemctl-start
grants; output explicitly denies upload sudo. SSH was reloaded, without restarting applications.

The final STOP was a false positive in the agent-provided conditional: bare sudo -l -U returned
success despite reporting no upload privilege. Removed that conditional from the recorded procedure;
no policy changes/rollback/reinstallation are needed. Installed sudo documentation distinguishes
listing completion from a command-specific permission query; no custom parser/test framework added.
Agent then verified a fresh administrator login, installed SSH hash/key fingerprints/modes, unchanged
native PID 1391559, active SSH PID 1391453 and zero loaded deployment instances. Step 3 is complete.

Updated status/handoff/current docs and [access record](native-deployment.md#step-3-access--complete).
Step 4 harmless role-key/confinement checks remain separately unapproved. No deployment job,
app restart, database/AWS change, legacy disablement, diagnostic scripts or Git publication.

## Existing sudoers mode corrected; Step 3 ready to resume — 4 December 2026

Operator reports correcting only /etc/sudoers.d/zinin from 0640 to 0440; all five sudoers files
now pass visudo -c. Agent made no repair. Read-only resume checks confirm new accounts/groups,
SSH targets and candidate backups absent, all four staged hashes unchanged, and native app still
active/running with PID 1391559. Original Step 3 operator block can be rerun unchanged, retaining
validation and admin-session safeguards. Step 3 remains incomplete pending successful execution.
Recorded this minor prerequisite correction without new diagnostic scripts, access activation,
app restarts, database/AWS changes or Git publication. Earlier blocker entries below are historical.

## Native Step 3 halted by existing sudoers permission error — 4 December 2026

Operator checksum checks passed, but initial sudo visudo -c rejected /etc/sudoers.d/zinin permissions
(expects 0440). The set-e block stopped before account creation, ownership changes, backups or
policy activation. Agent read-only SSH confirmed new accounts and candidate backups absent and
native app still active/running with PID 1391559. Root:root 0750 sudoers.d prevents unprivileged
file metadata inspection. No contents were read or repairs made; metadata and separate approval
are needed before altering this existing file outside the scoped North Trade policy. Step 3 remains
incomplete; no validation bypass, diagnostic scripts, deployment, app restart or Git publication.

## Native Step 3 prepared; interactive sudo pending — 4 December 2026

Under Step 3 approval, created only two new local Ed25519 role keys (passphrase-free for BatchMode,
0600; private material never transferred), installed local aliases and confirmed administrator client
settings unchanged. Staged restricted public-key files and SSH/sudo snippets at
/tmp/northtrade-simple-access.VmegpX3g (nz:nz 0700); remote hashes/fingerprints match. Account and policy
names were unused; app remained active/running with PID 1391559. Sudo still requires an interactive
password, so no server accounts, access rules or inbox ownership changed.

Added explicit public-key-only/no-external-key-command/no-user-RC settings and NOSETENV sudo tags.
Ten source configuration lines increase replacement/retained footprint to 864 lines (89.1% below
baseline), within budget. Fresh 19-test native suite passed; local visudo parse passed with its known
sandbox owner warning. Root candidate validation/effective-policy comparisons and SSH reload are
prepared in the [operator block](native-deployment.md#step-3-access--complete), not executed.
Keep the current admin terminal open; Step 4 harmless confinement checks require separate approval.
No jobs, app restarts, database/AWS operations, legacy disablement, diagnostic scripts or Git publication.

## Native Step 2 installation verified — 4 December 2026

Operator output confirms four source checksums, unzip 6.0-28ubuntu4.1 installation (zero packages
upgraded), protected directories/helpers/templates, systemd validation, daemon-reload and file cmp
checks. Agent read-only SSH verification independently confirms installed hashes/modes, unzip,
both units static, zero loaded job instances and app PID 1391559 still active/running. A non-root
systemd-analyze repeat returned zero with an unrelated protected-timer read warning; no permissions
were changed. No deployment job, app restart, SSH/access change, database/AWS operation or legacy
disablement. Needrestart deferred service restarts; its kernel notice grants no reboot authorization.

Updated the [installation record](native-deployment.md#step-2-installation--complete), current docs
and handoff. Step 2 is complete; inbox remains root:root 0700. Step 3 restricted access is prepared
but needs separate approval; live deployment/backup/rollback remain unverified. No scripts, app
changes, test/build reruns or Git publication. Earlier staging/pending entries below are historical.

## Native Step 2 approved; files staged, sudo installation pending — 4 December 2026

Using existing pinned administrator SSH access, confirmed new destinations absent and created
/tmp/northtrade-simple-stage.7GjaVC30 (nz:nz 0700). Transferred only the two helpers/two templates;
all remote SHA-256 values match local source and both helpers pass bash -n. Native app remained
active/running with PID 1391559 before/after. Unzip is still missing; sudo -n requires an interactive
password, so no permanent installation, unit validation or daemon-reload was attempted.

Prepared the [exact operator commands](native-deployment.md#step-2-installation--complete)
with needrestart list-only package handling, documented by the installed VPS manual. Keep the inbox
root-owned pending Step 3. Installation success and Step 3 execution remain unconfirmed/unapproved
respectively. No deployment jobs, app restarts, SSH/access changes, database/AWS operations, legacy
disablement or diagnostic scripts. Updated progress docs without claiming Step 2 complete; no
application tests/builds or Git publication. Await operator output before recording installation success.

## Native transition baseline verified — 4 December 2026

Completed Step 1 using earlier agent-run read-only SSH/AWS/public checks, fresh GitHub REST run/artifact
metadata, retained artifact checksums and operator-supplied privileged output. Live baseline 783546a
matches CI 46966168058's JAR; permissions are protected and all three Flyway history entries succeeded.
Trial 2b6783b / CI 46494995206 has identical packaged SQL/properties and unchanged backend source;
its older frontend UI is a temporary trial downgrade. Both retained pairs match GitHub digests.

Recorded exact baseline/inspection evidence once in the [native guide](native-deployment.md#verified-baseline--step-1-complete),
linked from status/plan/README/AGENTS/handoff. Legacy status reported no active operation at inspection.
Step 2 commands remain valid with unzip installation and an initially root-owned inbox until Step 3.
Step 2 is ready but requires separate execution approval; no VPS/AWS/database/service changes or
diagnostic scripts were made. Remote replacement deployment/rollback acceptance remains pending.
Documentation-only checks; application/operational tests were not rerun. No commit/push authorized.

## Simplified native source publication review — 3 December 2026

The user approved implementation/complexity and requested commit/push to feature/docker. Reviewed
README, architecture, current status/plans, AGENTS.md, CI notes and handoff; added concise scope
banners to legacy runbooks without removing procedures. The transition guide owns the single
procedure: retain baseline, stage restricted access/helper installation, pause concurrent old usage,
validate a distinct compatible release and previous-pair rollback, then separately retire old code.
Reuse existing app/runtime credentials, administrative access, host pin, gh/AWS sessions and resources;
only the upload/control access split needs dedicated role access. No native CD/OIDC is introduced.

The 714-line replacement plus 140 retained helper lines gives an expected 854-line post-cutover
footprint (89.3% below the audited baseline). Both implementations still coexist; no reduction or
remote acceptance is claimed yet. Prior 19-test and configuration validation results were inspected,
not rerun for documentation review. Link/formatting and staged credential/scope checks accompany
publication. Git history/upstream records the commit/push outcome. The feature/docker push starts
GHCR publishing, not VPS delivery. No VPS/AWS changes, legacy removal or main merge.

## Simplified native replacement implemented locally — 3 December 2026

Under explicit approval, added script/native alongside the unchanged legacy framework. The manual
path uses gh for explicit trusted CI artifact selection, SFTP and a fixed systemd release job,
protected release/backup paths, health checks and ordinary AWS CLI frontend publication. Runtime
configuration stays private and unchanged. Basic previous-pair rollback blocks migration/config/history
changes; no automatic database restore. Advanced orchestration/recovery/configuration transactions,
custom protocols and historical troubleshooting are deliberately retired from replacement scope.

19 focused disposable tests passed after correcting filename normalization and fixture issues;
bash -n, relocated-unit systemd-analyze verification, local SSH config expansion and sudoers parse
passed (host sudo.conf ownership warning under sandbox). No live service boundaries were exercised;
sshd/ShellCheck are unavailable. Exact inventory, limits and pending live checks are in
[current status](implementation-status.md#simplified-native-deployment--local-replacement).
New code/config/tests total 714 lines; retaining 140 small-helper lines gives 854 after cutover,
about 89% below the audited baseline. The old framework is retained, so this is not yet a repository
reduction. Native CD/AWS OIDC are deferred; VPS transition/deletion need separate approval.
No VPS/AWS/database/running-app changes, application builds, commit/push or merge.

## Engineering strategy synchronized — 3 December 2026

Recorded the read-only native deployment complexity audit and decision to freeze further framework
development. The [DevOps plan](devops-plan.md#native-deployment-complexity-audit-and-freeze) owns
measurements, findings and limits of the simplification estimate. Existing native code, tests and
operating guides are preserved; no refactor or deletion is authorized. AGENTS.md establishes
simple standard tooling, proportionate focused tests, harmless security probes and approval before
substantial complexity. Next training priorities are simple Docker CI/CD and then standard Kubernetes,
retaining essential security, isolation, health checks and basic rollback.

Recorded the operator's report that GHCR publishing succeeded on its second attempt after temporary
Maven Central rate limiting. This supersedes earlier pending-publication status; no run metadata
was independently inspected. Manual VPS delivery remains current, with no automatic deployment.
Synchronized README, plans, current status, publishing notes and session/startup handoff. This is
documentation-only work; prior application/workflow/image results remain historical. No VPS changes.

## GHCR feature-branch push trigger added — 3 December 2026

Added push.branches: [feature/docker] and updated all three job guards to accept push or
workflow_dispatch only on the exact feature/docker ref. This permits testing/building/publishing
without registering or merging the workflow on main. Optional manual dispatch retains its GitHub
default-branch prerequisite. Native ci.yml remains unchanged and there is no VPS deployment.
Publishing guide, README, status/plans and handoff now describe branch pushes and distinguish
source publication from GitHub/GHCR verification. The user authorized staging, final secret
checking, commit and push of this branch; Git history/upstream records the source-publication
result. First live-run success must be established separately in Actions. The earlier tests/image
checks passed; this trigger/docs-only follow-up reruns actionlint, branch/event guard checks,
link/syntax/format checks and final staged secret checks only. No app/image rebuild, main merge
or VPS access is part of this follow-up.


## Manual GHCR publishing implemented locally — 3 December 2026

Added docker-publish.yml on feature/docker: workflow_dispatch only, feature/docker job guards,
read-only backend/frontend test jobs using native CI's pinned setup/configuration, then a
packages:write publishing job. It builds linux/amd64 backend/remote frontend images, verifies
remote Nginx, logs in with GITHUB_TOKEN after builds and pushes full commit-SHA tags to the two
requested GHCR repositories. Source/revision labels and digest-summary output identify results.
Native ci.yml is unchanged. Frontend Dockerfile/.dockerignore now allow a public Nginx selector;
its default still serves the existing local configuration. Manual remote build docs use that option.

Fresh validation: actionlint 1.7.12 and bash syntax/model checks passed; a runner.temp job-env
context error in the first draft was corrected. Backend Gradle rerun passed32unit/API +16isolated
MySQL tests and JAR build; frontend passed31tests and TypeScript/Vite build. Local amd64 backend,
remote frontend and default frontend builds passed using cached app-build layers. Image metadata,
app JAR/assets and remote/default Nginx content/syntax checks passed without exposing credentials.
No running containers/data were changed. Setup guide explains default-branch workflow registration,
package access and token permissions. Docs/status/handoff/plans distinguish implemented local work
from the pending first live dispatch/login/push/digest-summary checks. No GitHub/VPS settings were
changed; nothing staged/committed/pushed/published/deployed. GHCR execution, automatic deployment
and Kubernetes remain separately authorized future actions.

Documentation follow-up consolidated image names, tag rules, triggers and UI/CLI publishing
instructions in the GHCR guide, added explicit implemented/local-validated/GitHub-unverified
states and defined first-live-run evidence. Status/plan/handoff link there rather than duplicating
procedures. These docs remain in the same proposed workflow commit. Only documentation checks
were rerun for this follow-up; the application test/build results above retain their earlier provenance.


## Docker documentation synchronized for publication — 3 December 2026

Marked local/remote Docker deployment complete: Google OAuth, remote HTTPS, persistent independent
MySQL volumes and health checks. Runtime completion is operator-reported; the earlier agent-run
local persistence/health and build/test evidence retains its original provenance. README and the
manual Docker guide own architecture, URLs and procedures; status/handoff/startup now link to
those references rather than repeating the same detail. Historical pending entries below are
superseded by this completion record.

The DevOps learning order is GHCR, automated Docker CI/CD, then Kubernetes. These are future
steps; no registry, workflow or cluster was created. Native/AWS deployment guides and all native
runtime/config/workflow files remain intact. The user authorized staging the reviewed 20 files,
final staged secret checking, commit and push of feature/docker only; publication results are
recorded by Git history/upstream tracking. Local documentation/ignore checks and the final staged
secret scan passed for all 20 reviewed files. No credentials, private environment files, database
data or generated archives/builds were staged. No new application tests, main merge, deployment
or VPS access occurred in this synchronization.


## Docker branch reviewed for commit — 3 December 2026

Reviewed the local/remote Dockerfiles, context allowlists, Compose isolation, health dependencies,
OAuth/HTTPS settings and Nginx routing on feature/docker (HEAD 783546a). Added ignore rules for
raw image archives, archive checksums and optional database exports/directories. README now has
concise local/remote setup; the remote guide includes silent OAuth input. Status/handoff/startup
and plans reflect the operator's confirmed Docker/OAuth and both existing native remote apps;
older startup/OAuth-pending entries below are historical. The agent did not contact the VPS.

Fresh local validation:32 backend unit/API tests and16isolated MySQL tests passed with
`SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon --rerun-tasks`;
JAR built. Sandbox cache-lock denial was resolved by approved execution outside the sandbox.
Frontend `npm test` passed31tests; `npm run build` passed. Four synthetic-credential Compose
models and both disposable-container Nginx syntax checks passed, as did read-only local HTTP
checks. Pending-file/credential/ignore checks and rebuilt JAR configuration checks passed.
Native source/config/migrations/build/dependency/deployment/workflow files are unchanged from
HEAD; hosted CI was not run and feature pushes alone do not trigger the existing main/PR workflow.
Markdown links/shell syntax/whitespace checked locally. Proposed scope is20files, with no private
env files, credentials, database data or generated archives. Nothing staged/committed/pushed/merged.


## Remote Docker images transferred — 3 December 2026

The user authorized manual Docker delivery. Backend/frontend images were built locally as
`northtrade-backend:remote-20261203-1` and `northtrade-frontend:remote-20261203-1` using cached
layers; existing `mysql:8.0` was included. All images are linux/amd64, matching the VPS x86_64 host.
The 451 MiB image-only archive, checksum file, base/remote Compose, secret-free environment
example and remote Nginx configuration were transferred to `/opt/northtrade-docker` as `nz`.
Agent-run remote SHA-256 checks passed for the archive and all four configuration files.

New, different database passwords were generated directly on the VPS in `.env.remote` (nz:nz,
0600). Google is initially disabled: remote profiles and OAuth credential values are empty;
explicit Flyway migration/synthetic-seed locations remain. Remote Compose validation passed
without daemon access. Project `northtrade-remote`, database `northtrade_remote`, volume
`northtrade-remote_mysql_data`, and only `127.0.0.1:8083` are selected. No local credentials or
database data were transferred. Existing local containers were not restarted.

**Pending operator commands:** confirm daemon architecture, load the transferred archive with sudo,
and start with `up -d --no-build --pull never --wait --wait-timeout 240`, then verify readiness,
catalogue and `loginAvailable=false`. Exact commands: [manual Docker guide](docker-remote-deployment.md#completed-initial-setup--historical-reference).
No sudo command, remote image load, container startup or database initialization was executed
by the agent. Port 8083 was free; /opt had 180 GiB available. No existing native applications,
native MySQL, Caddy, DNS, AWS, Google Cloud or GitHub Actions changes; no commit or push.
Remote runtime/public HTTPS/OAuth/recovery acceptance remains pending. Build cache reuse is
not a fresh application test-suite run or fresh compiler/test evidence.


## Remote Docker deployment prepared — 3 December 2026

A separate manual Docker target is prepared in [the remote deployment guide](docker-remote-deployment.md):
base Compose plus `compose.remote.yaml`, secret-free `.env.remote.example`, and a remote-only Nginx
configuration. It uses project `northtrade-remote`, database `northtrade_remote`, volume
`northtrade-remote_mysql_data`, and only `127.0.0.1:8083`. HTTPS public/callback URLs, secure cookies,
Google-only profile and synthetic Flyway seed are explicit. Local configuration is unchanged.
Image-only startup uses locally built images transferred by `docker save`/SSH/`docker load`;
manual commands include checksums, architecture checks and `--no-build --pull never`.

Read-only SSH found VPS x86_64 and Compose v5.8.1; existing local images are linux/amd64.
The VPS Docker daemon was inaccessible to `nz` and noninteractive sudo required a password;
the guide uses interactive sudo and requires daemon confirmation before transfer/start.
Agent validation passed for merged remote Compose using synthetic credentials, unchanged local
Compose selection, and remote `nginx -t` in a disposable network-isolated container.
No remote configuration/secrets/images/data were written and no remote containers started.
No Caddy, DNS, Google Cloud, native application, AWS, CI, commit or push changes. Public HTTPS,
remote runtime/OAuth and recovery acceptance remain pending separate deployment authorization.


## Local Docker Google OAuth enabled — 3 December 2026

The ignored local `.env` now reuses the credentials from `backend/.private/google.properties`
and selects `local,google`; its permissions are 0600. No credential values are recorded here.
Compose supplies `WEBSHOP_FRONTEND_URL=http://127.0.0.1:3001` and
`WEBSHOP_GOOGLE_REDIRECT_URI=http://127.0.0.1:3001/login/oauth2/code/google`.
The user reports registering that callback in the existing local Google client.
Existing Nginx API/OAuth/callback routes and Host/forwarded-header settings required no changes.

Agent-run verification: recreated only the backend with `docker compose up -d --wait
--wait-timeout 240 backend`, restarted Nginx to refresh backend DNS, then waited for frontend
health. Execution used `sg docker` outside the sandbox. All three services are healthy;
the original MySQL container/volume and full product catalogue were retained. No image rebuild.
`/api/auth/me` reports `loginAvailable=true`; `/oauth2/authorization/google` returns HTTP 302
to HTTPS `accounts.google.com` with the matching client, exact callback, OpenID/profile/email
scopes, state and session cookie. Spoofed forwarded headers are overridden. A callback error
request is proxied and returns to port-3001 `/account`. Health remains `UP`.

Private files remain Git-ignored and excluded from image contexts. The original private
configuration and non-Docker setup are unchanged. Successful browser sign-in/token exchange
remains unverified. No application test suite, remote action, commit or push.


## Local Docker Compose runtime verified — 3 December 2026

Built and started the isolated stack after Docker group access became available. The sandbox
blocked the socket and the existing agent process lacked refreshed group membership; approved
execution outside the sandbox with `sg docker` succeeded. Backend `bootJar` and frontend
TypeScript/Vite builds passed. All three containers are healthy and left running on loopback
port 3001. HTTP checks passed for HTML/assets, SPA deep links, backend readiness (`UP`,
`no-store`), 14 catalogue products, 8 categories, product detail and all product images.

A temporary synthetic category survived `docker compose down` / `up -d --wait --wait-timeout 240`
in a newly created MySQL container using the retained named volume. It remained visible through
the API and was removed afterward; the full catalogue was unchanged. Initial verification
requested unsupported page size 50 (HTTP 400); size 48 passed. No implementation fix was needed.
No interactive browser/OAuth acceptance or application test-suite run is claimed. Existing
dependency findings remain deferred. Updated README/status/handoff. No existing local/staging
DB, remote resources, commit or push changes.

## Optional local Docker Compose — 3 December 2026

Added backend Java 21/Gradle and frontend Node/Nginx multi-stage Dockerfiles, allowlist
build-context ignores, SPA/API/OAuth Nginx routing, and `compose.yaml` with MySQL 8,
health-gated dependencies and a persistent named volume. Only `127.0.0.1:3001` is published.
The existing `local` Flyway profile seeds a separate `northtrade_docker` database; Google
is off by default and can be configured through runtime environment variables. `.env.example`
is secret-free; generated local passwords are in ignored `.env`, outside image build contexts.
Non-Docker startup and staging configuration are unchanged. See [README](../README.md#local-docker-compose-optional).

Agent validation: `docker compose config --quiet` passed. `docker compose up --build -d --wait`
failed before building because Docker socket access was denied, including approved execution;
noninteractive sudo required a password. Images/startup, HTTP availability, catalogue loading,
backend health and database persistence have **not** been verified. No application test results
are claimed for this task. Runtime verification must resume when Docker access is available.
No GitHub Actions, AWS, VPS, existing database, commit or push changes.


## Latest UI documentation reconciled — 2 December 2026

Documentation-only review matched README/status/plans, account/admin guide, browser checklist,
startup/agent instructions and session handoff to current frontend source. Canonical admin route
map records separate product creation, categories and orders with shared links; product Edit is
modal, replacing the old scroll-to-inline-form approach. Add draft is page-local. Styling, Google
popup/dialog behavior and unchanged backend constraints are described together rather than as
conflicting incremental 'latest' notes. Historical change entries below remain chronological.

Latest implementation evidence is31frontend tests plus TypeScript/Vite build from the previous code
task, not a new run. Browser/real-OAuth/CRUD checks remain pending and the UI has not been deployed.
Logging/home-parent repairs remain prepared, operator execution unconfirmed. Inventory restore and
stock100 remain pending target clarification; no DB change. Source work is uncommitted and requires
review/new successful CI before approved publication. No source changes, tests/builds, runtime log
reads, remote actions, credential inspection, commits or pushes in this documentation task.
Validation: local Markdown links/anchors, route consistency and whitespace only.

## Separate administration pages — 2 December 2026

Administration now presents Products and stock with ordinary links to Add product
(/admin/products/new), Categories (/admin/categories) and Manage orders (/admin/orders). Add and
category forms moved off the listing; shared admin navigation provides return links on all admin
pages. Product Edit remains modal. Categories/create pages do not request the product listing;
creation selects an existing category and is disabled when no category exists. API/roles/CSRF,
stock checks and order-status operations are unchanged. Client-side navigation supports the new
paths without intercepting API/OAuth URLs; no server or hosting changes were made.

Fresh local validation:31frontend tests and TypeScript/Vite build passed, including3new route,
page-separation and navigation tests. Real-browser/direct-refresh/CRUD checks remain manual.
No database changes, backend build, deployment or commit. The earlier request to restore deleted
sample products and set all stock100 remains pending local-vs-staging clarification; no inventory
operation has been executed.

## Product editing modal — 2 December 2026

Replaced the off-screen/scroll-to-form product editor with a centered native dialog. It opens with
selected product values and Name focused; Add product remains inline with a separate preserved
draft. Existing fields/validation are shared. Successful Save closes/reloads; failures remain in
the dialog. Cancel, Escape and backdrop dismiss without saving while idle; busy requests disable
fields/actions/dismissal. Native focus handling returns to the Edit trigger. No backend API, CSRF,
stock concurrency, order management, reference project or staging changes.

Fresh local validation:28frontend tests passed (including2new dialog rendering/busy/error tests);
TypeScript/Vite build passed. No browser is available for interactive focus/backdrop/real-save
checks; those are manual acceptance, not covered by static rendering. No deployment or commit.

## Light-grey buttons and Google sign-in dialog — 2 December 2026

Admin product Edit now reveals the existing populated editor, scrolls its heading into view and
focuses Name after React commits the selection (including repeated clicks). Reduced-motion users
get immediate scrolling; busy actions disable Edit. This does not add order-content editing to
/admin/orders, which only supports details/shipping/cancellation. TypeScript and26frontend tests
passed; real-browser confirmation and the reported screen path are pending. No deployment.

Admin product rows now use a flexible text column and fixed action columns so Edit/Delete align
across products, including wrapped names. TypeScript/whitespace checked; no deployment.

Profile actions: the Your orders link now occupies its own paragraph, so Save profile and Sign out
stack with the same left alignment. TypeScript checked; no deployment.

Button shades were lightened further to #eeeeee at rest and #e2e2e2 on hover; Search and
secondary hover now share those tokens. Source/whitespace checked; no new tests/build/deployment.

Page titles were also reduced: general h1 2.4rem desktop/2.1rem tablet/1.9rem mobile,
product titles 2.2rem desktop/1.9rem narrow screens. This CSS-only follow-up used source/whitespace
checks; earlier test/build results below precede the title-size change.

Changed frontend source: shared button colours now match Home's light-grey Search button across
other routes. Header/account/cart/protected-route sign-in opens a native dialog styled after the read-only SNPVars
AuthPanel reference. Google-only login uses a centered desktop popup, same-tab mobile/Safari
navigation and a blocked-popup fallback. Existing backend OIDC/session/CSRF are reused; bounded,
cancellable same-origin polling refreshes the parent after login (3 minutes, 5 seconds/request).
No reference assets, email/password flows, backend code, credentials or SNPVars resources changed.

Fresh local validation: npm test passed 26 frontend tests, including 5 new popup/fallback/cancel/timeout
cases; npm run build passed TypeScript/Vite. Test windows/session responses are synthetic. No browser
is available for visual/native-dialog/live Google checks; those remain manual. No backend tests/build,
deployment, CI-artifact replacement, commit or push. Generated frontend dist remains ignored.

## Documentation and goals reconciled — 2 December 2026

Reviewed the working tree, existing CI workflow, delivery interfaces and prior reported evidence.
The project contains substantial operational implementation, not just tests; backend/frontend/workflow
source have no pending diff, while most delivery scripts/tests/docs are still uncommitted. HEAD is
2b6783b5761420cd810bc0103a3209fc15ada3f8. No GitHub query or commit/push occurred.

Reconciled current status, handoff, README, application/DevOps plans, CI guide, startup/agent notes
and relevant runbook introductions. Replaced the obsolete staging-unimplemented roadmap with the
agreed delivery phases 1–6, measurable next goals and remaining acceptance. The first unified run
is correctly recorded as operator-confirmed completed, with backend no-op, frontend/invalidation/
27 public checks and durable completion; the local JSON error is not marked a failed deployment.
Logging and parent-0711 repairs remain prepared, execution unconfirmed. Full config/concurrency/
interruption/upgrade/rollback/reboot/restore live coverage is not inferred.

Recorded next gates: confirm targeted repairs; review/commit source only when requested; add
operational regressions to hosted CI (current ci.yml only has backend/frontend jobs); then phase 6
workflow_dispatch CD with restricted SSH/AWS OIDC. Automatic main delivery and broader recovery/
production work remain later decisions. Deferred dependency findings are not presented as fixed.
Historical test counts retain their provenance/overlap; none were rerun for this docs-only task.
Validation: local document links/anchors, consistency and whitespace. No builds, deployment, actual
credential inspection or AWS/VPS changes. This changelog is the project progress log, not a new
runtime/system log or monitoring service.

## Targeted logging/identity-parent repair prepared — 2 December 2026

Operator read-only diagnostic confirms operation945c70e2a01e461aa968d500dac2675f completed, no active
reservation and correct backend/frontend pointers. The live deployment succeeded. Installed helper
still logs verify_active to stdout (local stderr fix already tested). Identity parent root:root0700
blocks both known root:root0755 homes. Prepared two operator steps: existing --helpers-only update
(installs stderr fix, protected helper backup; no policies/keys/services/directory-mode changes), then
repair_staging_identity_parent.py. The new shared provisioning function explicitly fchmods0711 after
ownership/content/no-symlink checks, unaffected by umask077. Repair requires exactly both empty
root-owned0755 homes and reviewed parent modes; changes only parent, uses existing pinned admin SSH,
shared flock and no-active-reservation check. Fourteen focused tests pass (8identity,4completion,
2helper-only preservation); no unrelated tests/app builds or remote execution/commit/push. Existing
SSH restrictions/keys/sudo/credentials/services remain untouched. Await operator repair/verification.

## First live unified run: completed-response parsing defect — 2 December 2026

Operator reports CI retrieval verified, current backend readiness/no-op passed, frontend publication,
completed invalidation and all27 public checks passed. Operation945c70e2a01e461aa968d500dac2675f then
returned invalid structured response; --status showed active:null. Source establishes finish calls
verify_active, whose progress print polluted stdout before the final JSON. The client reached JSON
parsing only after SSH exit0; finish saves completed/pointer state and removes the reservation before
returning that JSON. This strongly establishes successful server completion, not a deployment failure;
the authoritative saved VPS record has not been inspected by the agent.

Moved that one progress print to stderr locally; strict JSON parsing is unchanged. Four focused tests
pass, including real synthetic durable finish/unlock and separate stderr home-warning acceptance.
No deployment/replay/rollback/reservation release, remote permission change or helper update executed.
Prepared read-only operator command:
`bash script/diagnose-staging-access.sh --operation 945c70e2a01e461aa968d500dac2675f`.
It checks saved completed state/pointer, installed stdout-log source, status stdout/stderr separation
and identity-home ancestor modes/as-user traversal. No runtime configuration, secrets or DB reads.
Home warnings can result from the provisioner's identities-parent mkdir under umask077; actual modes
await that diagnostic. Requests use SSH-T and capture stderr separately, so a stderr home warning
cannot explain this JSON stdout contamination. Do not repair permissions or rerun finish/deployment.
The local log-stream fix needs a separately authorized helper update later, after state review.

## Helper-only update preparation — 2 December 2026

Operator requested the command only; no update executed. Reviewed helper-only path now strictly
validates existing root:root0755 helper directories without chmod/creation, requires existing accounts
and policy, and prints the retained root-only helper backup path. Two focused permission-preservation/
reject-without-repair tests pass. No remote calls, artifact deployment, service/policy/key changes,
commit or push. Next: operator helper-only execution, then restricted authorization verification.

## Unified staging deployment — 2 December 2026

The operator confirms backend/frontend staging, Google OAuth, synthetic catalogue and administrator
access work. Phase 4 is complete: both restricted SSH identities passed live authorization and
forbidden-operation checks, helper-directory permissions were repaired and northtrade.service is
enabled at boot. These are operator reports, not a new agent remote inspection. The deployed CI
release is 2b6783b5761420cd810bc0103a3209fc15ada3f8, successful run46494995206. Explicit/latest artifact
retrieval and local archive/manifest inspection were previously verified; downloaded data stays ignored.

Phase 5 is now implemented locally in deploy-staging.sh/deploy_staging.py. It reuses the CI resolver,
restricted backend/frontend/configuration components, exact artifacts, backups, Flyway checks,
atomic backend activation and guarded rollback. Three normal/configuration modes, explicit CI run,
durable actor-bound VPS reservation, retained frontend archives, partial-failure state, frontend
resume and compatible paired rollback are implemented. Omitted --env-file preserves runtime
configuration; configuration-only does not use GitHub/artifacts/AWS. Backend precedes frontend;
full CloudFront invalidation/wait and exact-byte public checks remain. No app build is performed.

Root protocol/dispatcher/operation helpers require a reviewed one-time --helpers-only update before
live phase5 use. That administrative maintenance preserves users/keys/SSH/sudo/environment/service
settings; routine deployments use restricted identities without personal sudo. No update, deployment,
VPS/AWS change, rebuild, commit or push occurred in this task. Phase6 workflow_dispatch/OIDC and
subsequent automatic delivery remain unimplemented and unauthorized for execution.

Validation: 204 focused/component tests pass (30 pipeline,80 backend,25 configuration,15 frontend,
19 authorization,17 provisioning,6 resolver,12 release). One opt-in MySQL/Flyway test skipped: no SQL
or migrations changed. Actual flock inheritance is tested locally; SSH/systemd/AWS use fixtures.
Shell/Python syntax, whitespace and relevant documentation links pass. No live phase5 result claimed.

See [unified deployment/live-validation plan](unified-staging-deployment.md) for commands, privileged
helper update and limits. Persistent reservation has no automatic expiry. Ambiguous backend/config
interruption needs operator review; frontend recovery requires prior publisher stopped. No DB
restore/force rollback or retention cleanup. First frontend baseline requires its CI metadata and
available trusted artifacts; raw AWS/admin operations are outside cooperative script locking.
Previous operational investigations and test histories are consolidated in [changelog](changelog.md).

## Confirmed gateway directory-mode fix — 2 December 2026

Operator confirms CI SSH authentication and root capabilities pass; root:root0700 libexec/helper
directories block CI traversal/unprivileged gateway. Provisioning now explicitly sets only the two
helper directories0755 using no-follow directory FDs after root:root/non-writable checks. Other
ancestors remain untouched. Six focused regressions pass, including umask077. Added operator-only
`python3 script/repair_staging_helper_permissions.py`: pinned personal-admin SSH/sudo, both existing
targets checked before fchmod, no recursion/chown/policy/service/deployment changes. A private shared
libexec containing unrelated entries stops for review before either mode is changed. No agent remote
repair, unrelated tests, keys/credentials changes, provisioning retry, deployment or commit. Operator
repair and subsequent authorization verification remain pending.

## CI capabilities failure: targeted gateway diagnosis — 2 December 2026

Operator reports CI identity capabilities exits 1, before the protected local key is involved.
Agent setup is not the explanation. Source reveals provisioner umask077 plus mkdir0755 can create
root-only0700 helper directories; five focused tests reproduce mode masking and validate sanitized
CI-authentication/gateway/dispatcher diagnostics. Actual VPS component/modes remain unconfirmed.
Added diagnose-staging-access.sh --gateway: captures CI OpenSSH auth/remote-exit markers, then
personal admin sudo for metadata/access and read-only nt-capabilities probes at gateway and sudo
layers. No staging.env/credential/DB reads, remote uploads or mutations. No agent remote calls,
provisioning fixes/retries, permissions changes, unrelated tests, deployment or commit. Await
operator output before correcting the confirmed target. See the provisioning guide.

## Provisioning succeeded; verification diagnostics improved — 2 December 2026

Operator confirms restricted SSH provisioning and boot enablement succeeded. Authorization verifier
returned its old generic error; the exact failed identity/stage remains unknown. BatchMode=yes
prevents SSH passphrase prompting: encrypted local key needs ssh-agent/ssh-add; unencrypted CI key
does not. IdentitiesOnly still permits the agent to sign with the selected key. No SSH options or
server restrictions weakened. Verifier now reports identity/stage and static sanitized authentication,
host-key, sudo, JSON/status, timeout and forbidden-operation errors without remote output leakage.
Ten focused synthetic verifier tests pass; no unrelated checks, actual key/agent inspection, remote
operations, provisioning, key regeneration, deployment or commit. Operator should ssh-add the existing
local key (start agent only if absent) and rerun verification; keep administrative recovery access.

## Sudo validator fixed; provisioning retry prepared — 2 December 2026

Operator confirms sudo 1.9.15p5 native NOSETENV/NOPASSWD reordering, wrapped command and exact empty
arguments, and successful SSH/sudo file rollback/syntax checks. SSH reload/boot enablement were not
reached. Provisioning now validates the complete normalized C-locale grant section: exactly one
root-only dispatcher, NOPASSWD+NOSETENV in either order, empty arguments, no additional commands or
grants. Generated sudoers privileges unchanged. Retained accounts can resume without the completion
marker only after strict shell/home/UID/GID/group/password-status/root-owned policy/key checks before
helper replacement. Valid existing keys/policy are not rewritten and passwords are not reset.
17 focused regressions pass, including native rendering and both identities; syntax/compilation and
whitespace checks pass. No unrelated tests/diagnostics repeated, remote changes, key generation,
deployment or commit. Use the same provisioning command/public keys/verified host fingerprint in
[the guide](staging-access-provisioning.md); corrected live provisioning/authorization remains pending.

## Restricted staging authorization — 2 December 2026

Phase 4 implemented locally: separate northtrade-ci and northtrade-config identities, closed forced
SSH gateway, zero-argument NOSETENV passwordless dispatcher, root-owned installed helpers and
checksummed data-only transport. CI cannot invoke configuration replacement, including through
combined deployment tickets. Restricted backend transport is opt-in with --restricted-ssh; legacy
first deployment/personal sudo remains available without broader sudo grants. Configuration clients
now use the closed protocol and pinned dedicated keys.

One administrative provisioning entry prepares accounts/public keys/helpers/scoped SSH/sudo policy,
checks effective permissions and unchanged administrator SSH settings, reloads SSH and enables
northtrade.service without starting it. Independent host fingerprint required. Read-only post-setup
verification checks both identities and forbidden operations. No actual provisioning, credentials,
VPS changes, deployment, rebuild or commit occurred. See [provisioning guide](staging-access-provisioning.md).

Validation: 19 authorization/transport tests, 25 configuration tests, 80 deployment regressions,
12 backend release unit tests passed; the opt-in MySQL/Flyway test was skipped (DB logic unchanged).
Local visudo validates the exact sudo rules; shell syntax/Python compilation passed. Local sshd is
unavailable: VPS sshd validation, live key/sudo checks and boot enablement remain pending operator
provisioning. Unified deployment and GitHub Actions CD remain later phases.

## Private staging configuration management — 2 December 2026

Phase 3 implemented locally: public script/staging.env.example with empty credential fields;
manage-staging-config.sh/Python local component; fixed-path root-owned-helper sources and an example
caller policy; optional backend --upgrade --env-file integration. Omitting the file preserves the
existing path without any configuration read/transfer. --config-only performs no artifact retrieval,
JAR deployment or AWS calls. Private user files must be outside Git with owner-only permissions.

Reuses native systemd validation, bounded application DB/grant-isolation checks and Flyway state.
Stdin-only non-PTY SSH targets only an installed helper, never client-uploaded sudo code. Protected
root-only backups, root:root 0600 atomic replacement, shared locks, one normal backend restart,
local/public readiness, guarded configuration rollback and candidate cleanup are implemented.
Changed Google credentials require operator verification before rollback; old DB credentials must
still validate. Combined updates bind config state into the backend transaction and restore it
before compatible code rollback. Unknown/migrated/concurrent states fail closed without DB restore.

Verification: 25 synthetic configuration tests, 80 deployment regressions and 12 release unit tests
passed; the existing optional MySQL integration test was not rerun (no new SQL). Filesystem, transfer,
identity, lock, cleanup and single-restart cases are local; systemd/SSH/native DB operations are mocked.
No actual credentials, VPS/AWS access, artifact rebuild/download/deployment or commit occurred.

Remaining: phase 4 must install the fixed root-owned helpers and caller authorization before any
live config operation; no SSH identities/sudo permissions were provisioned. The unified entry and
CD workflow remain later phases. See [configuration management](staging-configuration-management.md).


## Live artifact retrieval verified — 2 December 2026

User configured a repository-read token privately in WSL, ran explicit CI run selection and automatic
latest-successful selection, then unset GH_TOKEN. Agent inspected the two generated local bundles
without authenticating again or making GitHub/VPS/AWS requests. Both complete resolver manifests
identify ZininCode/north-webshop, .github/workflows/ci.yml, run 46494995206, attempt 1 and commit
2b6783b5761420cd810bc0103a3209fc15ada3f8. Manifests are identical. Resolver publication occurs only
after its successful run/provenance checks, both payload validations and final run-attempt recheck.

Agent independently recomputed both ZIP and internal payload SHA-256 values in both directories.
All match their recorded GitHub digests/internal SHA256SUMS, deployment manifests and previously
verified CI payload hashes. Backend artifact ID 15414840787; frontend artifact ID 15413387979.
No unexpected files; artifacts/ remains Git-ignored. Manifest paths:
artifacts/live-explicit-46494995206/deployment-manifest.json and
artifacts/live-latest-successful/deployment-manifest.json.

This supersedes the earlier missing-authentication blocker for these operator-run live retrievals.
Authentication was used by the operator's resolver process, not inspected by the agent. Automatic
selection resolved to this run at retrieval time; no new claim about GitHub's current latest run.
No downloads/offline tests repeated, application rebuild, deployment, VPS changes or commit.
Next planned work still requires review: phase 3 configuration management; first staging upgrade/
rollback and later restricted identities/unified deployment/CD remain separately gated.


## Live artifact verification blocked by authentication — 2 December 2026

Agent invoked the real resolver in both requested modes: explicit CI run 46494995206 to
artifacts/live-explicit-46494995206 and automatic latest-successful to
artifacts/live-latest-successful. Both exited 1 at the authentication gate: GH_TOKEN and
GITHUB_TOKEN absent, gh CLI not installed. No token values inspected/printed. Neither attempt
reached the GitHub API or downloaded artifacts/generated a manifest. Run selection, availability,
provenance and download/checksum success remain unverified live; prior offline results are historical
and were not rerun. No source changes, rebuild, VPS/AWS access, deployment or commit in this task.

Next: operator supplies a short-lived fine-grained token restricted to this repository with Actions
read permission through hidden WSL terminal input, then runs both modes in that same shell. An
export in another terminal does not propagate into the already-running agent environment. Do not
paste tokens into chat, command arguments, tracked files or staging.env. See
[release delivery](staging-release-delivery.md#live-authentication-setup).


## CI artifact retrieval and backend upgrades — 1 December 2026

User confirms staging backend/frontend/OAuth/catalogue/admin working. Phases 1/2 implemented locally:
script/resolve-staging-artifacts.sh selects successful trusted main ci.yml runs (latest or explicit ID),
retrieves matching backend/frontend ZIPs, verifies API provenance/digests/internal checksums and writes
an ignored deployment manifest. GitHub APIs/downloads are mocked in this task; no live retrieval claim.
Existing backend scripts add --upgrade and --rollback while preserving first-deployment/resume modes.
Protected immutable releases, consistent pre-upgrade backups, atomic activation, target-JAR Flyway
checksums/history, local/public readiness and private previous-release state are reused/generalized.

Automatic/explicit rollback requires unchanged configuration/history and no pending migrations before
candidate startup; equal history alone cannot exclude partial MySQL DDL. Unsafe rollback stops only
North Trade and retains state for review; no DB restore/reset. Existing app records and environment
are preserved. Personal sudo remains; root-owned helper provisioning/config updates/unified entry/CD
are deferred. Last planning-task boot check was disabled; not changed or rechecked this task.

Verification: 6 mocked artifact tests, 80 deployment tests, 15 frontend tests, 12 release unit tests
and one actual isolated MySQL/Flyway test pass. Flyway libraries came from the existing verified CI
JAR, not a rebuild. No real SSH/AWS/deployment/remote changes, identity provisioning or commit.
See [release delivery](staging-release-delivery.md) for commands, scope and remaining verification.


## Targeted staging admin helper — 1 December 2026

An explicitly identified staging account was authorized for ADMIN. SSH works but sudo requires
interactive input; no remote account inspection/promotion was performed. Added
script/grant-staging-admin.sh and a staging-only transactional helper: exact unique persisted Google
identity, locked id/issuer/subject-scoped update, no-op for existing ADMIN, reject missing/ambiguous/
non-Google accounts, private database output suppressed. No restart needed. Five offline tests and
syntax/transaction checks pass. Operator run pending; no account details recorded here. See
[account setup](accounts-and-orders.md#staging-operator-helper). No commit or infrastructure change.


## Prepared synthetic staging catalogue initialization — 1 December 2026

User reports staging frontend/backend, SPA routing and Google login working. Added
`script/initialize-staging-catalogue.sh --yes` with a root-side helper: reuse the active JAR's existing
seed, preflight ID/name/data conflicts using temporary MySQL tables, stop only North Trade, create
a protected staging DB backup, atomically append only the approved Flyway locations, preserve all
credential bytes/google profile, restart and verify seed history, 8 expected categories/14 synthetic
products and local/public readiness. Existing catalogue stock and other records are preserved.
No automatic database repair/restore; failures after stop require operator review.

Runtime validator accepts the explicit schema-plus-local-data location without enabling local profile.
Backend Flyway V1/V2 verification now permits successful repeatable history rows while rejecting
failures. Source application resources/seed and deployed artifacts remain unchanged. See
[catalogue initialization](staging-catalogue-initialization.md) for the execution command/limitations.

Verification: 12 catalogue unit tests plus one isolated socket-only MySQL test pass; 78 existing/
extended deployment tests pass. Local test initially hit sandbox startup restrictions and a temporary
SQL query issue, corrected and validated in the successful isolated run. No app rebuild, live DB use,
remote changes, initialization, credential edits, SNPVars changes or commit performed this task.


## CachingOptimized compatibility — 1 December 2026

Operator reports frontend preflight reached the intended AWS-managed CachingOptimized policy,
with MinTTL=1 second; this supersedes the earlier operator-run access blocker. Updated the frontend
validator to accept HTML/root minimum TTLs of zero or one second, preserving rejection of larger
values and existing routing/header checks. A one-second edge-cache minimum despite no-cache is
explicitly accepted; index.html still receives no-cache, assets precede index, /* invalidation and
completion wait and exact public-content/header verification remain unchanged. No custom policy
is needed. No AWS calls/configuration changes, rebuild, deployment or commit in this task.

Verification: 15 offline frontend tests pass, including managed-policy acceptance and rejection of
HTML MinTTL >1; shell/Python syntax, local artifact --check-only and whitespace/link checks pass.
See [frontend deployment](staging-frontend-deployment.md).


## Prepared first frontend staging deployment — 1 December 2026

User reports backend successfully deployed, local/public health and Flyway V1/V2 passing. No new
backend execution/check performed by the agent. Added script/deploy-staging-frontend.sh with shared
Python implementation and 14 offline tests. It uses the existing verified CI ZIP (27 static files),
checks payload SHA-256, uploads static assets before index.html, applies per-file Cache-Control,
invalidates staging CloudFront, waits and checks public bytes/headers. No S3 deletion or rebuild.
Supports --yes, --check-only, --preflight-only and existing AWS credential providers for future CD;
no workflow implementation. See [frontend deployment](staging-frontend-deployment.md).

AWS CLI/STS authentication works, but the selected SMTP-named IAM identity gets S3 HeadBucket 403
and CloudFront GetDistribution/GetDistributionConfig AccessDenied. Permissions and live cache
compatibility remain blocking/unverified. No AWS write or permission/policy change performed.
The script stops before upload when read access or minimum-TTL/header policy compatibility fails.
Real artifact local verification and 14 mocked offline tests pass; no frontend deployment or commit.


## Prepared activation resume — 1 December 2026

The operator's sudo diagnostic confirms no main-process start, no journal entries, empty staging
schema/no Flyway history, verified retained release/JAR and protected backup, and absent current.
Systemd v255 source confirms ResetFailedUnit does not load an unloaded unit and can return
NoSuchUnit; systemctl propagates that failure. Inactivity alone is not an error. This explains a
credible failure mechanism at the old unconditionally fatal reset, but its discarded stderr means
the historical command/error cannot be proven from available records.

Startup now skips reset-failed when inactive; only a genuinely failed service requires reset.
Added `script/resume-staging-backend.sh --yes`: code-only upload, interactive sudo (or explicit
batch option), existing immutable release/CI metadata/JAR hash and protected original dump/hash/
completion checks, absent current/PID 0/free port and still-empty staging DB. No native credential
probe, JAR upload/reinstall or new backup in resume mode. Existing unit/Java/path/configuration
security guards, deployment lock, atomic activation, bounded local/public readiness, Flyway V1/V2,
reference-origin checks and recovery remain. Startup errors print safe systemd exit metadata and
attempt-scoped journal categories before stopping only North Trade/removing its matching pointer.
A subsequent failure that migrates the DB blocks this empty-schema resume; review it separately.

Verification: 76 offline tests passed; shell/Python syntax, whitespace and local resume --check-only
passed. Test transport uses stubs; no real resume, SSH diagnostic, restart, rebuild, DB/credential/
SNPVars changes or commit performed this task. See [deployment guide](staging-backend-deployment.md).


## Failed activation investigation — 1 December 2026

User reports preflights/backup complete, followed by stop/remove-current recovery. Read-only SSH
inspection found inactive/dead, PID 0, no recorded main-process start/exit timestamps and no journal
entries readable by the SSH account. Uploaded JAR still matches the reviewed CI hash; uploaded
helper matched the pre-edit local helper. Exact cause remains unconfirmed: old reset-failed/start
stderr was discarded. No service/configuration change is justified by speculation.

Added read-only interactive-sudo `script/inspect-staging-deployment.sh` and server-side filtered
journal/release/hash/backup/Flyway metadata inspection. Protected-state results await operator run.
Deployment now reports stages and sanitized systemctl errors before unchanged recovery. Original
release/nonempty-schema guards and --yes retained. Safe retry is documented but blocked pending
root report and reviewed resume handling; do not delete retained state to bypass guards. Sixty-five
offline tests pass. No deployment/restart/rebuild/DB change/SNPVars change/commit in this task.
See [deployment guide](staging-backend-deployment.md).


Dated summaries of meaningful changes. This is not a release/deployment record.
For what exists now and its verification limits, read [current implementation status](implementation-status.md).
Entries record implementation history, including initial source commit `ba7c9c1`.
No formal release or external deployment has been performed.

## 2026-12-01

- Fixed MySQL grant validation false negatives from batch-output backslash escaping. Use --raw,
  respect partial_revokes when interpreting underscore patterns, preserve strict schema/global/role
  isolation, and emit allowlisted reason codes. Sixty-one offline tests passed, including the exact
  reported escaped staging grant and malicious/broad scopes. User-reported credentials/native
  connectivity already pass; no secret re-entry, grants, config edits, deployment, rebuild or commit.

- Added authoritative native EnvironmentFile credential-presence/DB diagnostics and an explicit
  hidden-input helper for genuinely missing fields. Preserve existing settings/credentials and
  permissions; verify a protected candidate before atomic save and refuse concurrent edits.
  No actual helper execution or staging configuration change by the agent.
- Confirmed mysqldump's unsupported --connect-timeout flag on the VPS (option parsing exit 7),
  removed it from diagnostic/backup commands, retained dump safeguards/deadlines and added sanitized
  error categories without granting privileges. Corrected flags parse successfully, no dump run.
- Fifty-three offline tests and exact CI artifact local-only validation passed. Protected native
  results remain pending. No deployment, rebuild, DB reset, SNPVars changes or Git commit.

## 2026-11-30

- Added aggregate read-only staging diagnostics and shared value-redacting runtime policy. Report
  legacy rejection names separately from current blocking rules; check service/Java/filesystem,
  database/grants/backup access and HTTPS without installing or starting the app. Corrected exact-
  string JDBC/standard-override assumptions and added safe native-probe rule diagnostics. Added
  --yes authorization with retained interactive sudo; --yes --non-interactive prepares future CD.
  Thirty-nine offline tests and real artifact local-only validation passed. Protected VPS report
  remains pending; no private configuration copied/edited, deployment, rebuild or Git commit.

- Corrected manual staging preflight compatibility after read-only inspection confirmed the
  intended explicit OpenJDK 21 executable and /var/lib/northtrade working directory. Retained exact
  executable/argv/JAR validation and added selected-binary and state/config-location safeguards.
  No unit changes. Twenty-three offline tests, syntax/security checks, actual-unit parser validation
  and real CI artifact --check-only verification passed. Inspected retained upload without changing
  it; no release installation/service startup/migrations occurred before the original rejection.

- Added reusable manual first-backend staging scripts with CI artifact/commit/checksum parameters,
  explicit confirmation and direct interactive SSH sudo, plus an opt-in noninteractive calling mode
  for future CD reuse. Preserved immutable versioned releases, checksum verification, strict private
  preflights, database backup, Flyway checks, bounded readiness and first-release failure recovery.
  Added ignored artifact/temp paths, documentation and 15 passing offline tests; shell/Python syntax
  and real CI ZIP local-only verification passed. No deployment or commit in this implementation task.
- Recorded the preceding deployment attempt stopping at password-required sudo, before upload or
  service/database changes; existing SNPVars origin health returned HTTP 200 in a read-only check.

- Added anonymous GET `/api/health` with Spring readiness and actual MySQL validation, exact
  UP/200 or DOWN/503 JSON, no-store responses and unchanged security for other methods/routes.
  Chose a custom controller/service over Actuator; one worker, no queue and a two-second response
  wait bound database probes, with best-effort cancellation. Added failure/deadline/privacy/security
  tests and a real disposable MySQL endpoint check. Backend `test localIntegrationTest bootJar`
  passed: 32 unit/API and 16 MySQL tests; JAR rebuilt. Frontend 21 tests and build passed.
- Recorded the user's green first CI run and supplied staging infrastructure as user-reported
  evidence. No remote access, deployment, CD workflow or infrastructure/credential changes.
  Dependency findings remain deferred and unresolved.

## 2026-11-29

- Added authorized GitHub Actions CI for main pushes, pull requests targeting main and manual runs.
  Separate jobs run backend unit/API and temporary MySQL tests, frontend tests and both builds;
  reports and commit-labelled build artifacts include checksums and seven-day retention.
  Workflow has read-only repository permissions and no deployment credentials/actions.
  Local verification: actionlint 1.7.12 passed; clean npm install, 21 frontend tests/build passed;
  15 MySQL tests reran, 19 unit/API results were reused by Gradle, backend JAR rebuilt.
  Fresh npm audit reported 8 vulnerable packages (2 low, 1 moderate, 5 high), unresolved.
  Hosted CI result not yet observed. User reported local testing without scenario-level results.

- Replaced hashbang navigation with clean browser history paths, including catalogue filters,
  cart/order/admin links and Google return URLs. Old hash bookmarks convert to clean paths.
  The earlier claim that the original app required hashbang URLs was not verified.
  Validation: 21 frontend tests, TypeScript/Vite build and 19 backend unit/API tests passed.
  Browser checks remain pending; MySQL integration tests were not rerun for routing changes.

- Recorded the independent webshop and DevOps scope, read-only SNPVars boundary and phased plan.
- Confirmed AngularJS 1.8.x (pinned to 1.8.3) and Gradle instead of the initial Angular/Maven
  recommendations. Authorized and implemented the local catalogue milestone.
- Added Spring Boot/Gradle backend, MySQL/Flyway schema and synthetic catalogue, validated
  public APIs, decimal money and denied write/admin routes.
- Added AngularJS catalogue/detail views, search/categories, pagination, URL filters,
  loading/error/empty states and a static build/local proxy server.
- Added unit/API tests, isolated MySQL integration checks and separate frontend/backend builds.
  Recorded passing results: ten backend tests and eight frontend behaviour tests.
- Resolved local dependency installation through the user's terminal. User reported successful
  backend startup and local browser operation after setting up the separate webshop database.
- Reviewed the supplied AngularJS audit warning and selected advisories. User retained AngularJS;
  vulnerabilities remain unresolved and public-deployment suitability has not been established.
- Established North Trade branding: separate serif wordmark and adapted cart/bag emblem,
  grey top bar, realistic synthetic product images and `24.90:-` price display.
- Refined the compact catalogue controls, white content areas, borderless rows, light-grey image
  areas and light Search button. Frontend builds passed after the changes; browser verification
  was not performed by the agent.
- Established documentation policy: current implementation snapshot, separate dated change
  history, evidence-labelled verification and updates after meaningful changes.

At the initial catalogue stage, no pushes, external deployments or SNPVars modifications were performed.

### React migration

- User explicitly replaced the AngularJS framework decision with React.
- Ported catalogue, product details, filters, pagination, request/retry/error states and
  exact decimal display to React 19.2.6 with TypeScript 5.9.3 and Vite 7.3.3.
- Preserved North Trade styling, assets, backend endpoints and existing `#!/` links.
  Moved static assets to `frontend/public/assets/` without changing served `/assets/` URLs.
- Removed AngularJS packages, templates, runtime and custom development-server/build tools.
  Vite now provides hot reload, separate static production output and the local API proxy.
- Replaced the Angular mock harness with 16 model/API and real React markup-rendering tests.
  Tests, strict TypeScript checks and production build passed. Browser/DOM interaction checks
  and a fresh online dependency audit remain pending. Clean offline install with scripts disabled
  passed; normal install and Vite listening hit documented sandbox restrictions.
- Updated current status, setup instructions and agent rules. Backend source/database unchanged.

### Restart and permissions handoff

- User selected “Ask for approval” in the Codex permissions menu. Updated session instructions
  now permit requesting broader execution for specific blocked commands; workspace and reference
  boundaries remain unchanged. No previously blocked check was retried after that change.
- Updated startup guidance, current status and a standalone session handoff for the restart.
  Recorded pending React browser verification and online audit without claiming they passed.
- Documentation-only update; application tests/builds were not rerun and host settings, services
  and reference-project files were not changed by this documentation task.

### Accounts, shopping and administration

- User reported successful local React catalogue operation in Chrome and creation of private
  `ZininCode/north-webshop`; explicitly requested no work on that repository yet. No Git/remote
  changes were made.
- User authorized Google accounts, persistent cart, checkout/orders, customer history, admin
  management and app verification. Added opt-in Google OIDC configuration, verified-email
  issuer/subject accounts, sessions/CSRF/logout, profiles, ownership and database roles.
- Added V2 customer/order/line schema, exact server totals and snapshots, sorted stock locks,
  transactional order creation, customer-scoped retry protection and explicit order transitions.
- Added cart/account/history/admin React screens, browser cart persistence, integer-cent display
  totals, protected requests, product/category/stock/order management and stale-stock conflicts.
- Added five unit/API tests and ten MySQL integration tests, plus four frontend tests. Frontend
  20-test suite and strict TypeScript/Vite build passed. All Java main/test sources compiled with
  cached libraries; a supplementary JUnit launcher passed 11 unit/API tests. Cached OAuth libs
  differ from the BOM, so this is not a verified Gradle build/dependency graph.
- Normal Gradle tests/build and MySQL tests could not start because of sandbox cache/network
  initialization limits; escalation was rejected by current policy. No V2 migration or new
  database/concurrency test was executed. Existing JAR/MySQL reports predate this work.
- Documented Google callback/private setup, explicit admin bootstrap, cart/cancellation rules,
  API behavior, verification checklist, pending live OAuth/browser/MySQL checks and fresh audit.
  No CI, deployment, payment collection, credential provisioning or SNPVars change occurred.

### Clothing catalogue

- Added eight synthetic fashion products: sage cotton T-shirt, off-white linen shirt, oatmeal
  ribbed jumper, charcoal zip hoodie, sand wide-leg trousers, mid-blue straight jeans, terracotta
  wrap midi dress and indigo denim jacket.
- Added Tops, Knitwear, Bottoms, Dresses and Outerwear categories. A fresh local/test seed has
  14 products and 8 categories; insert-only behaviour preserves existing rows and stock edits.
- Generated eight separate realistic product photographs with the built-in image tool and bundled
  them under `frontend/public/assets/product-photos/`. No external/reference imagery was copied.
- Updated setup/status and catalogue integration expectations. Active database was not changed;
  backend restart with the local profile applies the repeatable seed. Frontend 20 tests and
  TypeScript/Vite build passed; all eight packaged PNGs validated and were visually inspected.
  Updated catalogue integration test compiled using cached libraries, but MySQL/browser checks
  remain pending under the recorded Gradle environment blocker.

### Approved backend verification

- User selected **1. Ask for approval** again; the effective session policy permitted escalation
  and the user approved the exact backend test/build command.
- Ran `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon` in
  `backend/` outside the sandbox. Gradle reported BUILD SUCCESSFUL: 11 unit/API tests and
  15 MySQL integration tests, zero failures/errors/skips, verified from the JUnit XML reports.
- Verified the executable JAR exists and packages OAuth client/core/JOSE 6.5.11, matching the BOM.
  No disposable MySQL temporary directories remained. No active shop/reference database or
  running server was changed.
- Reconciled status, handoff, startup guidance and verification checklist. Earlier environment
  blockers and mixed-library fallback checks are superseded by this successful normal run.
  Live Google/browser verification and the fresh dependency audit remain pending; no GitHub,
  infrastructure or deployment action occurred.

### Properties configuration

- At the user's request, converted shared, local and Google Spring Boot configuration from YAML
  to `application.properties`, `application-local.properties` and `application-google.properties`.
  Removed the YAML counterparts; environment placeholders, defaults and profiles are preserved.
- Re-ran `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon` with
  approved execution: 11 unit/API and 15 disposable MySQL tests passed, zero failures/errors/skips;
  Gradle reported BUILD SUCCESSFUL. Inspected the JAR: only the three properties configuration
  files are packaged, with no stale YAML copies. Frontend source unchanged; frontend checks not rerun.
- Updated configuration/setup/status documentation. No credentials, active database, running
  service, reference project, GitHub or deployment configuration was changed.

### Google login return destination

- User reported that the site loaded on port 3000 but login failed after Google account selection,
  landing on port 8090 with `login=failed`. Fixed the application's relative redirect destinations:
  success/failure now return to the explicit frontend URL (default port 3000, configurable by
  `WEBSHOP_FRONTEND_URL`), independent of the development proxy's backend Host header.
- Added allowlisted OAuth failure-code logging/display; provider messages, credentials, tokens
  and unknown error strings are not exposed. The live login failure cause is not yet established.
- Added four regression tests. Approved Gradle `test localIntegrationTest` passed 15 unit/API and
  15 MySQL tests with zero failures/errors/skips; frontend 20 tests and production build passed.
- User-entered local credential literals were preserved and never displayed. No backend JAR was
  built during this fix to avoid packaging those values. User must restart IntelliJ's backend and
  retry the real login. No active database, reference project, GitHub or deployment was changed.

### Token-exchange failure diagnostics

- User's next live Google attempt returned `invalid_token_response`. Checked configuration
  structure/format only, without displaying or changing credential values; no obvious formatting
  issues found. Actual credential validity and the login failure cause remain unconfirmed.
- Refined error classification to expose only allowlisted nested OAuth errors and generic
  DNS/TLS/timeout/connection categories. Raw exceptions/provider bodies and unknown strings
  remain private. Added four regression tests for wrapped provider codes, transport failures
  and redaction.
- Approved `SPRING_PROFILES_ACTIVE= ./gradlew test --no-daemon` passed 19 unit/API tests with
  zero failures/errors/skips. No JAR built; database/frontend code unchanged, their previous
  test results not rerun. User must restart backend and retry to obtain the safe refined code.

### Google credential rejection diagnosis

- User retried and still received generic `invalid_token_response`. Confirmed token endpoint
  HTTPS reachability without credentials, then performed two explicitly approved synthetic-code
  probes with the configured pair against Google's official token endpoint (Basic and form-based
  client authentication). Both returned HTTP 401 / `invalid_client`.
- Reported only status and safe error category. Credential values and raw response descriptions
  were never displayed or recorded; local configuration was read without mutation. No Google
  Cloud configuration, real user session, shop database or source code changed. Tests not rerun.
- Next step is user correction of the intended North Trade web client's ID/matching active secret,
  backend restart and a fresh real login. No successful Google login is claimed.

### Google sign-in confirmed by user

- User replaced the Google client secret and reported successful local sign-in. Marked the
  earlier credential rejection resolved, distinguishing user-reported browser evidence from
  agent-run automated tests and pending session/cart/checkout/admin browser checks.
- Documentation-only record update; no credentials displayed, no source/configuration changed,
  no tests rerun, and no GitHub/deployment/reference-project action performed.

### Documentation, plans and instructions reconciliation

- At the user's request, reconciled README, implementation status, application/DevOps plans,
  handoff/startup guide, agent instructions, workflow setup and verification checklist with source
  and existing reports. Consolidated current status instead of retaining resolved problems as blockers.
- Replaced superseded Angular/Maven planning guidance with confirmed React/TypeScript/Vite,
  Java 21/Spring Boot/Gradle and shared/local/google properties configuration. Marked implemented
  milestones separately from remaining browser/release acceptance and future CI/CD phases.
- Recorded current evidence accurately: 19 unit/API tests, preceding 15 MySQL tests, 20 frontend
  tests/build; Google login user-confirmed after secret replacement. Kept JAR age, pending clean
  install/audit, local credential migration and unverified browser/admin flows explicit.
- Preserved private repository no-action instruction, reference-project read-only boundaries,
  command-specific approval guidance, and the ban on packaging credential literals. No source,
  credential, run configuration, database, server, GitHub or deployment changes were made.
- Documentation-only validation: local links/anchors, formatting and cross-document consistency
  checked. Existing test XML inspected; application tests/builds not rerun.

### First Git commit preparation

- User explicitly requested commit/push to private `ZininCode/north-webshop`, superseding the
  earlier repository hold. Initialized local main and SSH origin; remote was empty. CI/deployment
  remain outside the request.
- Preserved working Google credentials in ignored `backend/.private/google.properties` (mode 600,
  private directory mode 700), restored shared placeholders and optional imports outside packaged
  resources. Spring config loading passed from both backend and project-root launch directories.
- Reran 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds: all passed. Fresh JAR
  contains login fixes and no preserved credential values/private overrides. Temporary MySQL
  directories cleaned up.
- Expanded ignores for private runtime/IDE/agent files/screenshots. Staged-content scan checked
  configured credential bytes, secret patterns, excluded paths and oversized files; none found.
  Source/docs/assets and the necessary Gradle wrapper are selected; build outputs, dependencies
  and local tools are excluded. Git commit/push outcomes are recorded separately after execution.

### First source push completed

- Created initial commit `ba7c9c1` (86 source/documentation/asset files) and successfully ran
  `git push -u origin main` to `ZininCode/north-webshop`. Local main tracks origin/main.
- Exact staged-content checks passed before commit: no configured credential bytes, known
  secret patterns, private/generated paths or files over 50 MiB. Largest file was 3.20 MiB.
  The credential override and tools/dependencies/builds/IDE/screenshots remain ignored locally.
- Recorded the completed push in status/handoff/instructions. No CI, deployment or reference
  mutation occurred. No application checks rerun for this follow-up documentation record.

### Clean URL commit review

- User requested a follow-up commit/push to `ZininCode/north-webshop` main. Review caught and
  corrected a duplicate slash in the Google account return URL and its expected test values.
  Reran `./gradlew test --no-daemon`: 19 unit/API tests passed after correction.

### Clean URL documentation reconciliation

- Updated setup/account guidance, current status, handoff/startup instructions, plans and browser
  checklist for clean paths, backend restart, unchanged OAuth callback and future static fallback.
- Recorded 21 frontend and 19 backend tests as prior routing-task results, with MySQL and JAR
  checks retained as first-commit evidence. The JAR predates routing changes; browser checks remain pending.
- Documentation-only follow-up: checked local Markdown links and formatting; no application tests
  rerun, commit/push, server restart or deployment performed.

### Explicit administrator grant

- User explicitly requested ADMIN for their identified Google account. Agent verified project
  process/database scope, expected migration and exactly one matching identity, then updated
  only that row by ID/issuer/subject in a transaction and verified ADMIN before commit.
- No credential/private account values recorded. No unrelated account, inventory/order data,
  reference service, source configuration or GitHub change. Admin browser walkthrough remains
  pending; application tests were not rerun for this runtime-only role change.

## Asset generation record

Built-in image generation/editing was used; no CLI/API fallback was used.

Emblem edit prompts: replace only the lower-left DNA with a blue cart; replace the upper-right
human with a bag; remove that bag's circle/square; refine the bag into a compact mostly blue
body with two cream slits and an open handle. Each edit requested preservation of the remaining
emblem and transparency. Exact pixel-identical preservation by generative editing is not claimed.
Saved PNG and SVG transport wrapper: `frontend/public/assets/shop-emblem.{png,svg}`
(moved from `frontend/src/assets/` during the React migration).
The reference project's source image was read-only throughout.

Product prompt set: realistic ecommerce studio photography, fully visible centered product,
white background, soft light and subtle contact shadow, no illustration/cartoon styling,
text, logos, people or props. Subjects: navy ceramic mug; ochre 18-litre daypack; natural cotton
canvas tote; matte green insulated steel bottle; fern-green linen cushion cover on a photography
insert; exactly three navy/green/kraft stitched pocket notebooks.
Saved PNGs: `frontend/public/assets/product-photos/{mug,daypack,tote,bottle,cushion,notebooks}.png`
(moved from `frontend/src/assets/` during the React migration).
Existing product SVG URLs embed those photos to avoid database image-path changes.

### Clothing photo prompt set

Built-in image generation, one call per product; no CLI/API fallback. Shared prompt:

> Use case: product-mockup. Asset type: individual fashion ecommerce product photograph for
> North Trade. Subject: [garment below]. Photorealistic professional studio product photography,
> realistic fabric weave, seams and natural folds, accurate construction. One garment only,
> entirely visible and centered with generous white margins on all sides, front view, neatly
> arranged as a ghost-mannequin garment or flat lay, no person, no visible mannequin or hanger.
> Pure white seamless background, soft diffuse studio lighting and subtle natural shadow.
> Square composition. No text, labels with readable text, logos, branding, props, collage,
> frame, illustration or cartoon.

Subject/filename pairs (all saved beneath `frontend/public/assets/product-photos/`):

- `cotton-tee.png`: one sage-green short-sleeve crew-neck cotton T-shirt.
- `linen-shirt.png`: one off-white long-sleeve linen button-front shirt.
- `ribbed-jumper.png`: one oatmeal ribbed crew-neck knitted jumper.
- `zip-hoodie.png`: one charcoal-grey zip-front cotton hoodie.
- `wide-leg-trousers.png`: one pair of sand-beige high-waisted wide-leg tailored trousers.
- `straight-jeans.png`: one pair of mid-blue straight-leg denim jeans.
- `midi-dress.png`: one terracotta short-sleeve wrap midi dress.
- `denim-jacket.png`: one dark-indigo denim trucker jacket.
