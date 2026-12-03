# Current implementation status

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
jobs for native artifacts, with main-push, pull-request-to-main and manual triggers. GHCR and
automated Docker CI/CD are next, then Kubernetes; these remain planning only. The native/AWS
phase 6 remains documented separately. See [training plan](devops-plan.md).

## Docker commit-review validation — 3 December 2026

Agent-run results from the preceding Docker review (historical for this docs-only synchronization; no VPS access):

- `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon --rerun-tasks`
  from backend/: 32 unit/API and 16 isolated MySQL tests passed, zero failures/skips; JAR built.
  The sandbox first blocked the Gradle cache lock; approved execution outside it passed. MySQL
  tests used their own disposable database/process, not the shop database.
- `npm test` and `npm run build` from frontend/: 31 tests and TypeScript/Vite build passed.
- Compose model checks passed for local/remote with Google off/on using synthetic credentials:
  independent projects/volumes/databases, only loopback 3001/8083, backend/MySQL internal, retained
  health dependencies and remote HTTPS URLs/cookies; the remote services use transferred images.
- Both Nginx configs passed `nginx -t` in disposable network-isolated containers. Read-only local
  HTTP checks passed for HTML/deep links, health `UP`/no-store, catalogue, login availability and
  the expected Google callback. No existing containers were recreated or data changed.
- Pending-file scans found no known local credential values or common secret patterns. Private
  files, database exports/directories and generated image archives/checksums are ignored; the
  two tracked examples contain empty credential fields. The rebuilt JAR excludes private files
  and known credential literals. Native app/build/dependency/deployment and workflow files are
  unchanged from HEAD. Markdown links/shell snippets and whitespace are checked locally.

These are local checks, not a hosted GitHub Actions run or new remote/browser acceptance.
The reviewed Docker publication scope is 20 files. Documentation/ignore checks and the final
staged secret scan passed; private configuration/data and generated artifacts are excluded.
These are the fresh checks for the final synchronization; application test results above remain
historical. Git history/upstream tracking records the authorized feature/docker publication.

Updated 3 December 2026. This is the current snapshot, not a chronological task log. Earlier
investigations and historical test runs remain in [changelog](changelog.md).

## What changed in the project

The webshop application is implemented. Recent work added real delivery/operations code, not just
tests: verified CI artifact retrieval; immutable backend releases and conservative rollback; S3/
CloudFront publication; optional private environment updates; restricted SSH authorization; durable
VPS-wide reservations; retained frontend archives; interruption recovery; diagnostics and repair tools.
The latest local frontend changes include styling, Google sign-in presentation, modal editing and
separate admin routes. Backend/workflow source is unchanged by those UI tasks.
Operational tooling and UI work are in existing commits; Docker files and documentation
are maintained on `feature/docker`. No native/AWS delivery behavior is replaced.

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
| GitHub Actions CD | No workflow exists | Phase 6 remains next; OIDC/IAM not provisioned |

Use [targeted repair commands](unified-staging-deployment.md#targeted-logging-and-home-parent-repair)
then record the read-only verification result. Do not redeploy, replay finish, abandon a reservation
or roll back to correct the old response-formatting issue. Preserve policies, keys, credentials,
services, application data and SNPVars.

## Verification evidence and limits

| Evidence | Result / provenance |
| --- | --- |
| Earlier frontend implementation | Historical 31-test/build run; Docker commit-review results are recorded above |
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

1. GHCR publication and automated Docker CI/CD, followed by Kubernetes, as defined in the training
   plan. None is provisioned or implemented by this documentation update.
2. Preserve native/AWS procedures and deferred phase 6. Confirm prepared logging/0711 repairs
   through separately authorized evidence; a working application does not prove those repairs ran.
3. Complete scenario-level browser acceptance and authorized config-only/concurrency/rollback,
   reboot/restore and monitoring exercises. Operational tests still need hosted CI integration.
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
