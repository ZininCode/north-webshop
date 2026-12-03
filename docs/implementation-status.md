# Current implementation status

## Simplified native deployment — local replacement

Approved replacement is implemented in [script/native](../script/native/) alongside the unchanged
legacy framework. [Manual architecture, commands and transition](native-deployment.md) are canonical.
It uses explicit trusted main CI selection through gh, SFTP uploads, a fixed systemd release job,
protected versioned JARs/backups, local/public health, ordinary AWS CLI publication and previous-pair
rollback. No operational Python is added. Runtime configuration stays outside routine deployment.
Advanced recovery/configuration transactions/custom protocols and historical troubleshooting are
retired from the replacement's requirements; their old source remains for safe transition.

| File | Physical lines |
| --- | ---: |
| script/native/artifacts.sh | 44 |
| script/native/control.sh | 11 |
| script/native/deploy.sh | 36 |
| script/native/frontend.sh | 53 |
| script/native/release.sh | 137 |
| script/native/config/northtrade-release@.service | 11 |
| script/native/config/northtrade-rollback@.service | 11 |
| script/native/config/ssh.config.example | 16 |
| script/native/config/sshd.conf.example | 17 |
| script/native/config/sudoers.example | 3 |
| script/native/tests/commands.py | 63 |
| script/native/tests/test_native.py | 312 |
| **New replacement total** | **714** |
| Retain existing check-local.sh (7), grant-staging-admin.sh (18), grant_staging_admin.py (62), test_staging_admin.py (53) | 140 |
| **Post-cutover scripts/tests/config footprint** | **854** |

854 lines is approximately the approved 850-line lower target and 89.3% below the audited 7,963
script/test lines, including supporting configuration in the new total. It is not a reduction already
achieved in the worktree: the old framework remains byte-for-byte unchanged and both coexist.
Post-cutover deletion, specialized catalogue-tool retirement and VPS acceptance are pending.
Docs, app tests, standard Gradle wrapper and unrelated Docker/native CI files are excluded from both
scope comparisons. New scripts/config are 339 lines; new Python is 375 lines of focused tests/doubles.

Fresh local validation on 3 December 2026:

- `python3 -m unittest discover -s script/native/tests -p 'test_*.py' -v`: 19 passed.
  Real disposable files/archives/checksums/symlinks/flock; external tools/privileges doubled.
- `bash -n` on all five new scripts: passed. Initial tests exposed filename normalization and fixture
  issues; corrected before the successful run. No application builds or app tests rerun.
- `systemd-analyze verify --man=no`: both templates passed with only ExecStart relocated to the local
  executable helper copy; templates were not installed and jobs were not run.
- `ssh -G -F script/native/config/ssh.config.example northtrade-native-control`: parsed locally,
  without connection. `visudo -c -f script/native/config/sudoers.example`: parsed OK; sandbox reported
  host /etc/sudo.conf owner UID 65534 instead of root. No sudo policy was installed.
- ShellCheck and sshd are unavailable locally. Real SSH restrictions/sudo/systemd, MySQL backups,
  AWS publication and a live rollback remain unverified and require separate transition approval.

Rollback deliberately blocks changed migration content, configuration or history. Database dumps
are never restored automatically. No GitHub CD/OIDC, VPS, AWS, database or running-app changes.

## GHCR workflow — feature/docker push trigger

`.github/workflows/docker-publish.yml` runs on pushes to feature/docker and retains optional
workflow_dispatch. Every job guards the exact feature/docker ref and accepts only those events. Separate backend/frontend test jobs reuse the native CI's pinned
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

**GitHub result — operator-reported:** publishing succeeded on the second attempt after a temporary
Maven Central rate-limiting error on the first attempt. No run URL, source SHA or digests were
provided for agent inspection; this records the user's runtime report, not a new Actions check.
The branch-specific push trigger needs no main merge; optional manual dispatch still requires
registration on the default branch and remains separately unverified. Trigger/ref-matrix checks
and actionlint passed during the earlier trigger follow-up; application/image checks above were
not rerun. No automatic VPS deployment exists; native CI is unchanged.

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

Docker work is on `feature/docker`; use Git history and upstream tracking for publication state.
The reviewed Docker change does not alter native application source/configuration, migrations,
deployment scripts, dependencies or `.github/workflows/ci.yml`. CI still has backend/frontend
jobs for native artifacts, with main-push, pull-request-to-main and manual triggers. The new
GHCR workflow runs on feature/docker pushes as recorded above; automatic VPS deployment and Kubernetes
remain future steps. Native/AWS phase 6 is documented separately. See [training plan](devops-plan.md).

## Earlier Docker review

The prior review also passed local HTTP/OAuth-redirect, Compose isolation and credential/ignore
checks before publishing Docker commit 85863be. Those results are historical; GHCR implementation-task
validation is above. See [changelog](changelog.md) for the earlier commands and publication sequence.

Updated 3 December 2026. This is the current snapshot, not a chronological task log. Earlier
investigations and historical test runs remain in [changelog](changelog.md).

## What changed in the project

The webshop application is implemented. The currently operational legacy delivery framework includes: verified CI artifact retrieval; immutable backend releases and conservative rollback; S3/
CloudFront publication; optional private environment updates; restricted SSH authorization; durable
VPS-wide reservations; retained frontend archives; interruption recovery; diagnostics and repair tools.
The latest local frontend changes include styling, Google sign-in presentation, modal editing and
separate admin routes. Backend/workflow source is unchanged by those UI tasks.
Operational tooling and UI work are in existing commits; Docker files and documentation
are maintained on `feature/docker`. The small replacement above is locally validated and approved
for source publication; it has not replaced the operational native/AWS deployment. Advanced legacy
features remain in source during transition, not requirements to port into the replacement.

## Current frontend

- Smaller page titles; lighter shared buttons (#eeeeee/#e2e2e2), aligned profile actions and admin
  Edit/Delete columns.
- Google-only sign-in dialog; desktop popup with bounded session polling, mobile/Safari same-tab
  and blocked-popup fallback. Existing OAuth/session endpoints and backend security unchanged.
- Product Edit uses a centered native modal with selected values, shared validated fields,
  success/error/cancel behavior and busy guards; the off-screen edit form is superseded.
- Administration lists products with links to /admin/products/new, /admin/categories and
  /admin/orders. Add/category forms are separate pages and shared navigation links back.

Latest implementation run: **31 frontend tests** and TypeScript/Vite build passed. No browser is available
here; interaction/direct-refresh/live Google/CRUD acceptance is manual. Backend/CI artifacts,
database and staging were not changed or rebuilt for this UI task. Future native/AWS publication requires a successful
CI frontend artifact; Docker uses separately built images. The inventory restore/stock-100 request still needs
local-vs-staging clarification; no stock or product data was changed by the agent.

## Confirmed live state — operator reports

- Backend/frontend staging, Google OAuth, synthetic catalogue and intended administrator work.
- Both restricted identities passed permitted/forbidden checks. Helper-directory permissions were
  repaired and northtrade.service is enabled for boot. Actual reboot recovery is not claimed.
- Successful CI run 46494995206 supplied the verified backend/frontend pair for commit 2b6783b.
  Explicit/latest artifact retrieval was exercised; local archives/manifests were previously inspected.
- First unified operation `945c70e2a01e461aa968d500dac2675f` completed. Backend was already current,
  readiness passed and restart was skipped; frontend publication, full invalidation and27 public
  checks passed. Follow-up diagnostic confirmed saved completed state, no reservation and correct
  backend/retained frontend pointers. This was not a genuine new-backend upgrade/rollback exercise.

These are operator-reported live observations, not new agent SSH/AWS/browser checks in this review.
The final local JSON parse error did not reverse or invalidate the completed deployment.

## Prepared follow-ups — execution not yet confirmed

| Item | Local implementation | Live state last reported |
| --- | --- | --- |
| Final structured response | verify_active progress moved to stderr; JSON parser remains strict | Installed helper still printed to stdout; helper-only update prepared |
| Identity-home traversal | Provisioning explicitly sets root:root 0711 despite umask077; targeted guarded repair added | Parent root:root 0700, individual homes root:root 0755; repair prepared |
| Configuration-only / optional env modes | Private validation, transfer, backup, atomic replacement, health and guarded recovery implemented/tested | Unified live scenarios not confirmed |
| Concurrency/interruption/paired rollback | Durable reservation, retained archives and conservative recovery implemented/tested locally | Controlled live exercises not confirmed |
| Native/AWS CD | No deployment workflow exists; Docker publishing is separate | Native phase 6 deferred; OIDC/IAM not provisioned |

Use [targeted repair commands](unified-staging-deployment.md#targeted-logging-and-home-parent-repair)
then record the read-only verification result. Do not redeploy, replay finish, abandon a reservation
or roll back to correct the old response-formatting issue. Preserve policies, keys, credentials,
services, application data and SNPVars.

## Verification evidence and limits

| Evidence | Result / provenance |
| --- | --- |
| Earlier frontend implementation | Historical 31-test/build run; current GHCR-task results are recorded above |
| Earlier phase 5 component run | 204 passed, one opt-in MySQL/Flyway test skipped; agent-run local synthetic/component tests |
| Completion-response follow-up | Four focused tests passed; included in the targeted-repair run below |
| Targeted repair follow-up | 14 focused tests passed:8 identity-directory,4 completion,2 helper-only preservation; historical local run |
| First live unified run | Operator reports27 public checks, backend readiness, invalidation and durable completion passed |
| Earlier documentation review | Local source/Git/doc consistency and links/whitespace only; no application/operational tests rerun |

The counts overlap; do not sum them into a new test-run claim. SSH/systemd/AWS were mocked in
local tests; flock inheritance used real local descriptors/processes. The skipped SQL exercise was
not needed for unchanged SQL/migrations. Earlier isolated MySQL/Flyway tests are recorded in the
release guide. Passing unit/build/deployment checks does not prove all browser or recovery scenarios.

## Current goals

1. Continue with simple, standard Docker CI/CD, then Kubernetes in a separate learning environment.
   GHCR publication has succeeded according to the operator; VPS automation/Kubernetes remain planned.
2. Keep the legacy native framework frozen and intact until the approved small replacement
   passes separate VPS acceptance. Preserve its code, tests and runbooks during transition.
   The [complexity audit and decision](devops-plan.md#native-deployment-complexity-audit-and-freeze)
   document the reasons and the [engineering principles](../AGENTS.md#engineering-principles).
3. Retain pending browser/recovery acceptance and unconfirmed native logging/0711 repairs as
   limitations; do not treat them as authority to modify environments or expand the frozen framework.
4. Revisit deferred dependency findings separately. No production-readiness or recovery claim is made.

Canonical plan: [DevOps phases and goals](devops-plan.md). Procedures and limits:
[unified deployment](unified-staging-deployment.md), [configuration](staging-configuration-management.md),
[restricted access](staging-access-provisioning.md), [health](health.md).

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
