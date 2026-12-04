# Current implementation status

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


## Docker delivery — live validated

The operator confirms the first scripted GHCR Docker deployment succeeded for
24e961be4f6dcda077f9e27fd5ef7f046171c3e3: both backend/frontend use that SHA and the deployment
health checks passed. This is operator runtime evidence; the agent did not repeat the deployment.
The [routine command, setup reference and rollback limits](docker-cd.md) are canonical.

[Local launcher](../script/deploy-docker.sh): 18 lines. [VPS helper](../script/deploy-docker-remote.sh):
83 lines; 101 Shell lines total. The operator verifies successful main publication and exact SHA
in the browser, then runs the single local command. The launcher checks both anonymous public GHCR
tags before restricted SSH; tag existence does not prove CI success or branch provenance. No Docker
gh login/API, registry credentials, GitHub deployment secrets or Actions deployment job. Existing
native gh artifact retrieval and both GitHub workflows are unchanged.

The installed root-owned helper uses fixed project northtrade-remote, root-owned Compose/Nginx
configuration and the existing private env. It pulls both images before activation, updates only
backend/frontend, recreates Nginx after backend, waits for health and checks local/public readiness.
MySQL is excluded from pulls and up commands; volume removal, credential rotation and automatic
rollback/database restore are absent. Current/previous accepted image pairs are root-only; the
initial manually loaded pair is supported for administrator-only rollback. Live rollback/DB restore
are not tested and must not be inferred from this successful deployment. Review migration
compatibility before any rollback; brief downtime/session loss and partial failures are limitations.

### Final post-deployment verification

Agent-run read-only administrator SSH checks: native webshop health UP, North Genetics health ok,
Docker health UP. Services remain active with unchanged PIDs: native 1684134, snpvars 1391563,
Caddy 867, Docker daemon 1398753. No native/AWS deployment or unrelated service mutation occurred.
Operator confirms the final read-only MySQL metadata verification passed: the original MySQL
container, start timestamp and persistent volume northtrade-remote_mysql_data were preserved.
This is operator-reported verification, not a new agent Docker inspection. Final live Docker
delivery verification is complete; live rollback/DB restore remain unverified.
No database rows, credentials, backups or raw container environments are inspected.

### Installed access and retained validation

Dedicated WSL key is passphrase-protected, q-owned/private 0600/public 0644. Alias/include are 0600
under .ssh 0700 with the established host pin. Existing administrator/native SSH settings are
preserved. The role UID:GID 992:982 has only its primary group, no direct Docker socket, shell/
forwarding or privileged-file writes. Helper/configuration ownership/hash/modes were agent-checked;
operator WSL invalid-SHA response proved dedicated-key authentication and root forced-sudo execution
before any Docker command. Actual first live delivery is now operator-confirmed.

Prior local validation (not repeated for this final documentation/publication task): Bash syntax,
actionlint, synthetic Compose configuration, focused disposable helper/launcher failure and rollback
checks, local alias parsing, sudo snippet syntax, anonymous public manifests and credential-pattern
reviews passed. No added test suite/framework; no application build or repeated deployment here.

Final Git/documentation review passed: 180 local links/anchors, removed-legacy reference checks,
whitespace and credential/path review of 135 intended tracked/new files. Only docs and the two
18/83-line deployment scripts are added/modified; workflows/Compose are unchanged. Standard Gradle
wrapper JAR and application migrations remain expected source dependencies. No test/build/deploy
was repeated. Final MySQL metadata preservation is operator-confirmed as above.

Temporary installer is only under /tmp locally/on VPS; its body is not included in repository docs.
No private key/token/env/backup is included in Git. Native transition Steps 1–7 remain complete.
The user authorized final review/commit/push to main; inspect Git log/upstream for publication state.
Source publication triggers CI/GHCR only and does not update the running Docker deployment, which
remains at 24e961b until another explicit operator invocation. No further deployment is authorized.
The native-retirement 883-line measurement below is historical; Docker delivery is counted separately.

## Simplified native deployment — local replacement

The accepted manual native route is [script/native](../script/native/). Its
[architecture, commands and acceptance record](native-deployment.md) are canonical. **Steps 1–6 are
complete. Step 7 local and VPS retirement is complete and verified.** Baseline 783546a / CI 46966168058 remains active. Operator post-rollback output
confirms current release, JAR/environment checksums, unchanged Flyway history and backup root:root
0600 / 12,454 bytes. Operator also confirms restored frontend and manual Google login/basic UI.
No database restore occurred. Broader browser scenarios and restore-tested recovery are not implied.

Step 7 dependency review found no references to the 58 removed files in either Actions workflow or
retained scripts/tests. The retained admin helper uses Python standard-library imports only. Remote
northtrade.service starts the JAR directly; the legacy directory listing matched the 16 installed
helper names. Operator terminal output confirms the bounded privileged removal succeeded, with
SSH/sudo validation and unchanged native/snpvars/Caddy activity/PIDs. Protected retirement backup:
/var/backups/northtrade/legacy-retirement.sJA2XGk6. The final sudo listing excludes the legacy rule
and retains northtrade-simple. No application restart or SSH reload occurred. Locked legacy
accounts/homes and restrictive SSH block remain. Agent post-cleanup fresh administrator SSH, upload
SFTP listing and harmless control-wrapper rejection (126) passed; both former legacy keys fail
authentication with Permission denied (publickey), exit 255. No deployment, rollback, application
rebuild, SQL change or AWS write ran. Earlier broad unprivileged unit/container inspection was
permission limited; no complete schedule/container audit is claimed.

The 58 obsolete top-level legacy files have been removed; retained files are all of script/native,
check-local.sh, grant-staging-admin.sh, grant_staging_admin.py, test_staging_admin.py and
staging.env.example. Releases, artifacts/ZIP pairs, protected backups/state, runtime credentials,
new deployment units/roles and historical runbooks are preserved. The user accepted completion and
approved fast-forward integration into main. Main is the active development branch; feature/docker
is retained. Retirement was published in ff6ed01. No further deployment is authorized.

### Measured retirement reduction — 4 December 2026

Physical lines counted with Python bytes.splitlines over Git-tracked files under script/, immediately
before deletion and the same retained set afterward. Ignored/generated/private files, Gradle wrapper,
application source, workflows and documentation are excluded. Existing worktree edits are included.

| Category | Before files / lines | After files / lines | Removed lines |
| --- | ---: | ---: | ---: |
| Python, including tests | 44 / 7,429 | 4 / 490 | 6,939 |
| Shell | 24 / 1,190 | 7 / 306 | 884 |
| Supporting configuration | 7 / 92 | 6 / 87 | 5 |
| **Total** | **75 / 8,711** | **17 / 883** | **7,828 (89.9%)** |

Code alone (Python + Shell) falls from 8,619 to 796 lines (90.8%). Python falls 93.4%; Shell falls
74.3%. The 883-line tree includes the preserved 19-line staging.env.example. Excluding that example,
864 lines matches the earlier estimate. The older 7,963-line audit described the legacy code alone
before the replacement coexisted; do not confuse it with the immediate 8,711-line before measurement.

### Fresh retained local checks — 4 December 2026

- `python3 -m unittest discover -s script/native/tests -p 'test_*.py' -v`: 19 passed.
- `python3 -m unittest discover -s script -p 'test_staging_admin.py' -v`: 5 passed.
- `bash -n` on the five native shell files and grant-staging-admin.sh, plus `sh -n` on check-local.sh:
  passed. Production native scripts/configuration and admin helpers were not modified in this cleanup.

These are local synthetic tests with external boundaries doubled; no live deployment/rollback was
repeated. Earlier installation/confinement/trial/rollback evidence remains in the native guide and
changelog. ShellCheck is unavailable locally. No new tests or replacement scripts were introduced.

Fresh agent-run post-cleanup SSH/curl checks: native and Docker health UP; North Genetics health ok.
Native/Docker homepage SHA-256 both 9bb34e7350d85d394c611be87ec6117b1d0c64e14317033cd2d382182aab9b56;
North Genetics cba50a273b4ff4481e8fa965555350e9eecc26ac6b8e352d4fb16e5ccbb86d21, matching recorded
acceptance fingerprints. Native/snpvars/Caddy/Docker service PIDs unchanged at
1684134/1391563/867/1398753, matching pre-cleanup state. Together with operator removal output,
these post-cleanup checks complete Step 7.
Documentation checks passed: 163 local links/anchors, nine native-guide Bash blocks and
`git diff --check`. No deleted source references remain in current instructions; historical commands
are clearly marked/collapsed.

## GHCR workflow — main push trigger

`.github/workflows/docker-publish.yml` runs on pushes to main and retains optional
workflow_dispatch. Every job guards refs/heads/main and accepts only those events. Separate backend/frontend test jobs reuse the native CI's pinned
setup actions, runtime versions and test/build commands; native `ci.yml` is byte-for-byte unchanged.
Only the publishing job has packages:write, alongside contents:read. It builds linux/amd64 images
with full commit-SHA tags, source/revision labels and a digest summary for the
[documented GHCR image names](docker-publishing.md#what-the-workflow-does). Login uses built-in GITHUB_TOKEN after builds; no application credentials enter it.
Frontend `NGINX_CONFIG` selects remote Nginx during publishing; local default/Compose behavior stays
unchanged. The workflow verifies the remote file and Nginx syntax before registry login/push.

Local validation from the preceding GHCR implementation task on 3 December 2026 (not rerun for this documentation follow-up):

| Check | Result |
| --- | --- |
| actionlint 1.7.12 (`-shellcheck=''`) on both workflows, plus `bash -n` on new run steps | Passed; initial runner.temp job-env error corrected using a runner setup step. ShellCheck is not installed. |
| Workflow model/config review | Passed: dispatch/ref guards, test dependencies/config reuse, job permissions, SHA/platform/config selection, pinned actions and token isolation |
| `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon --rerun-tasks` | 32 unit/API + 16 disposable MySQL tests passed, zero failures/skips; JAR built |
| Frontend `npm test` and `npm run build` | 31 tests and TypeScript/Vite build passed |
| Docker builds for backend, remote frontend and default local frontend | Passed for linux/amd64; app build layers reused cache |
| Image inspection | Remote/default Nginx files match source, remote syntax passed; app JAR/static assets/metadata contain no private files or known local credential literals |

**Earlier hosted result — agent-inspected:** feature-branch publishing
[run 47317800674](https://github.com/ZininCode/north-webshop/actions/runs/47317800674) completed
successfully for ff6ed01. The main-only trigger and all three ref guards were changed together for
the branch transition. Main pushes run native CI plus Docker tests/build/publication; feature pushes
no longer start either workflow. GitHub only publishes; operator-initiated WSL delivery is implemented
locally and has now passed setup/access and the first live run by operator report. Inspect the
[main CI runs](https://github.com/ZininCode/north-webshop/actions/workflows/ci.yml?query=branch%3Amain)
and [main publishing runs](https://github.com/ZininCode/north-webshop/actions/workflows/docker-publish.yml?query=branch%3Amain)
for the exact integration commit and published image references. Manual dispatch on main becomes
available on default main, but remains separately unverified. Earlier local test counts above were
not rerun for this workflow/documentation-only transition.

Main-transition local validation: actionlint 1.7.12 (ShellCheck unavailable) passed on both workflows;
162 local documentation links/anchors, removed-script reference checks, credential-pattern review
and git diff --check passed. Only four branch/ref substitutions changed workflow behavior; no
application/operational test reruns or script changes.

See [GHCR setup](docker-publishing.md) for triggering and package settings.

## Docker deployments completed — 3 December 2026

Local and remote Compose deployments are complete: Google OAuth, persistent MySQL named volumes
and all service health checks are configured and working; remote HTTPS terminates at Caddy.
The operator confirms both Docker environments and both existing non-Docker remote applications.
Local persistence was also agent-verified with a temporary synthetic record surviving container
recreation. Remote reboot/restore drills and detailed browser scenarios remain separate checks.
No VPS checks or changes are part of this final documentation/publication task.

[README](../README.md#local-docker-compose-optional) is the concise architecture/URL/project/volume
reference; [the manual guide](docker-remote-deployment.md) owns build/save/SSH/load, configuration
and silent OAuth-input procedures. Images are delivered manually; private env files, local data
and credentials are excluded from Git/images/transfers. Fresh templates leave Google disabled;
working private configurations enable it without changing the persistent catalogue seed settings.

Active development is on `main`; `feature/docker` is retained. Use Git history/upstream for publication state.
The reviewed Docker change does not alter native application source/configuration, migrations,
deployment scripts, dependencies or `.github/workflows/ci.yml`. CI still has backend/frontend
jobs for native artifacts, with main-push, pull-request-to-main and manual triggers. The new
GHCR workflow runs on main pushes as recorded above; local WSL delivery is live validated,
while Kubernetes remains later training. Native/AWS phase 6 is documented separately. See [training plan](devops-plan.md).

## Earlier Docker review

The prior review also passed local HTTP/OAuth-redirect, Compose isolation and credential/ignore
checks before publishing Docker commit 85863be. Those results are historical; GHCR implementation-task
validation is above. See [changelog](changelog.md) for the earlier commands and publication sequence.

Updated 4 December 2026. This is the current snapshot, not a chronological task log. Earlier
investigations and historical test runs remain in [changelog](changelog.md).

## What changed in the project

The webshop application is implemented. Native delivery now uses the small manual route above;
custom legacy orchestration and its tests are removed locally under approved retirement. Historical
phases, live observations and overlapping earlier test counts are retained in changelog and the
marked historical runbooks. Current frontend includes styling, Google sign-in presentation, modal
editing and separate admin routes. Backend/frontend application source is unchanged; the later local Docker delivery scripts are described above.

## Current frontend

- Smaller page titles; lighter shared buttons (#eeeeee/#e2e2e2), aligned profile actions and admin
  Edit/Delete columns.
- Google-only sign-in dialog; desktop popup with bounded session polling, mobile/Safari same-tab
  and blocked-popup fallback. Existing OAuth/session endpoints and backend security unchanged.
- Product Edit uses a centered native modal with selected values, shared validated fields,
  success/error/cancel behavior and busy guards; the off-screen edit form is superseded.
- Administration lists products with links to /admin/products/new, /admin/categories and
  /admin/orders. Add/category forms are separate pages and shared navigation links back.

Historical UI implementation validation passed **31 frontend tests** and TypeScript/Vite build.
Native baseline UI and Google/basic functionality are now operator-confirmed after rollback;
expanded direct-refresh/CRUD/accessibility scenarios remain manual. Native delivery uses successful
CI artifacts; Docker uses separately built images. No app build or database change in retirement. The inventory restore/stock-100 request still needs
local-vs-staging clarification; no stock or product data was changed by the agent.

## Current goals

1. Continue development on main with the accepted native route and live-validated operator-initiated
   Docker delivery. No native deployment/cleanup or additional Docker deployment is pending.
2. Continue simple Docker CI/CD, then Kubernetes in a separate learning environment.
3. Keep broader browser/recovery acceptance distinct from successful deployment and basic UI checks.
4. Revisit deferred dependency findings separately; no security fix or restore-readiness is claimed.

Canonical plan: [DevOps goals](devops-plan.md). Current operating procedure:
[native deployment](native-deployment.md); [readiness endpoint](health.md).

## Implemented application

| Area | Current source |
| --- | --- |
| Backend | Java 21, Spring Boot 3.5.16, Gradle 8.14.4 wrapper; executable JAR target |
| Frontend | React 19.2.6, TypeScript 5.9.3, Vite 7.3.3; Node 22.22.2/npm 10.9.7 |
| Persistence | MySQL 8.0.16+, JPA catalogue reads and JDBC account/order/admin services; Flyway, Hibernate schema validation |
| Configuration | `application.properties`, `application-local.properties`, `application-google.properties`; YAML removed at user request |
| Local services | Backend `127.0.0.1:8090`, Vite `127.0.0.1:3000`; separate processes/artifacts |
| Data | One permanent webshop database selected by `WEBSHOP_DB_URL`; tests use separate disposable databases |
| Catalogue | Search, categories, bounded pagination, details, stock display, URL filters and loading/error/retry states |
| Sample inventory | 14 synthetic products across 8 categories, including 8 clothing products with realistic generated photographs |
| Accounts | Google-only OIDC, verified email, issuer/subject identity, customer creation, profiles, sessions, logout and CSRF |
| Roles/ownership | Default customer role; database admin checks at service boundaries; session-derived owner IDs |
| Cart | Add/remove/quantity changes; browser-local persistence across refresh/login; 50 distinct products, 1–99 units each |
| Checkout | Server-calculated NZD totals, exact decimals, order/delivery snapshots, atomic stock deduction and transactional rollback |
| Concurrency/retries | Sorted product-row locks; customer-scoped UUID/hash and unique constraint; stale admin stock forms rejected |
| Orders | Own history/details; PLACED can become SHIPPED or CANCELLED; cancellation restores stock once |
| Administration | Product list/modal editing; dedicated creation/categories/orders pages; existing CRUD/stock/status APIs |

No real payments, tax calculation, shipping charges, size/colour variants or image uploads.
Referenced products/categories cannot be deleted; historical products can be made unavailable
by setting stock to zero. Customer/admin order lists use 25-row pages.

V1 creates categories/products; V2 adds customers/orders/lines. Prices use `DECIMAL(12, 2)`,
order totals `DECIMAL(16, 2)`, and Java `BigDecimal`; API prices are decimal strings and cart
arithmetic uses integer cents. JDBC sessions initialize UTC. The browser displays local order time.
Flyway migrations and the expanded seed passed against disposable MySQL databases. The agent
has not applied migrations to the user's running shop database. The operator confirms the explicitly authorized staging administrator works; no repeat bootstrap is needed.

## Design and seed behaviour

Preserved North Trade's Cormorant Garamond wordmark, adapted cart/bag emblem, grey top bar,
white/borderless rows, light-grey image areas and compact catalogue controls. Product prices
retain `24.90:-`; cart/order totals identify NZD. Assets are under `frontend/public/assets/`.
See [asset provenance and prompts](changelog.md#asset-generation-record).

The local/test repeatable seed defines 14 products and 8 categories on a fresh database. Clothing
categories are Tops, Knitwear, Bottoms, Dresses and Outerwear. Existing rows/stock are preserved.
New product IDs are 7–14; existing custom products using those IDs are not overwritten, so a
customized database can contain fewer new samples. Clothing categories are resolved by name.

## Google login and local credentials

**User-reported result:** after replacing the client secret, Google sign-in worked locally on
29 November 2026. The earlier catalogue also worked in the user's Chrome check. These are
user reports, not agent-observed browser tests. Session/cart/checkout/admin browser checks
remain pending; successful sign-in does not establish those flows work.

The `google` profile enables OAuth. The local callback is
`http://127.0.0.1:3000/login/oauth2/code/google`. Success/failure use the explicit frontend URL,
configurable by `WEBSHOP_FRONTEND_URL`; the earlier wrong-port return to 8090 was fixed.
Failures log/display only allowlisted OAuth or transport categories, never raw provider messages.
Two approved synthetic-code probes previously returned 401 `invalid_client`; the user then
replaced the secret successfully. This is resolved, not a current blocker. Do not repeat probes
without a new diagnostic need.

For commit preparation, the credential literals were moved to Git-ignored
`backend/.private/google.properties`, outside packaged resources. Shared Google properties now
contain environment placeholders plus optional private imports for backend/ and root launches.
Spring's real configuration loader verified both launch directories without displaying values.
The local private file is mode 600 and its directory mode 700; no credentials were changed.
Fresh clones need private runtime configuration. Intended admins must still be explicitly identified.

## Remaining application work

Scenario-level session/logout/profile, cart/checkout/retry/cancellation, customer/admin isolation,
mobile/keyboard and browser-console checks remain in [browser verification](app-verification.md).
The operator's broad staging confirmation does not mark every checklist item passed.

The earlier audit reported eight vulnerable frontend packages (2 low,1 moderate,5 high). The user deferred
that work while focusing on CI/CD; no dependencies were upgraded or advisory status rechecked here.
See [CI evidence](ci.md). No credentials, private overrides, artifacts or runtime data belong in Git.
