# Current implementation status

## Readiness endpoint — 30 November 2026

Implemented public `GET /api/health`: exact status-only UP/200 or DOWN/503 JSON and
`Cache-Control: no-store`. Spring readiness plus a real datasource/MySQL validation ping must
succeed. A two-second database-operation deadline, one worker and no queue bound waiting/work
without changing business-query timeouts. Other methods/private routes retain security rules.
Actuator was evaluated; a lightweight controller/service avoids additional management endpoints
and dependencies. See [health design, tests and limitations](health.md).

Agent-run verification: `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar
--no-daemon` from backend passed 32 unit/API and 16 disposable MySQL tests, zero failures/errors/
skips. The JAR was rebuilt in the initial run; the final run reused that unchanged JAR and reran
both suites after test refinements. `npm test` passed 21 frontend tests; `npm run build` passed.
Git whitespace and local documentation link checks passed. No remote verification was performed.

The user confirmed the first GitHub CI run for `76f556c` became green (user-reported, not agent
observed). The user supplied staging infrastructure at `https://trade.northgenetics.org`, backend
origin `https://trade-origin.northgenetics.org`, loopback port 8082, Java 21/Ubuntu/systemd,
`northtrade_staging` MySQL DB/user, Linux user `northtrade`, `/opt/northtrade/` and
`/etc/northtrade/`. These are supplied details, not verified infrastructure. This task did not
access the VPS, change credentials/AWS, deploy, push, or implement CD. The new endpoint remains
validated source work. A follow-up review authorized committing/pushing this health change to main;
new hosted CI/artifact verification is pending authenticated GitHub access. Dependency findings are
deliberately deferred by the user, not resolved.


## CI preparation — 29 November 2026

The user explicitly authorized adding GitHub Actions CI and pushing it to private
`ZininCode/north-webshop` main. The workflow runs backend unit/API and disposable MySQL tests,
frontend tests and both builds; see [CI documentation](ci.md). Staging/production are not configured.
The user subsequently reported that the first hosted run became green; it was not agent-observed.
Each successful job saves its own build artifact; only a fully green workflow is a usable build pair.

Local agent checks: `npm ci` passed after scoped approval resolved an esbuild sandbox restriction;
`npm test` passed 21 tests and `npm run build` passed. Backend
`SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon` passed:
15 MySQL tests reran successfully, the unchanged 19 unit/API results were UP-TO-DATE, and the JAR
was rebuilt. `actionlint` 1.7.12 validated workflow syntax. No production credentials enter CI.

`npm audit --json` reported 8 vulnerable packages (2 low, 1 moderate, 5 high), including direct
build/development dependencies Vite and esbuild and transitive tooling. No dependency versions
were changed in this CI task; advisories remain unresolved. This is not a clean security audit.
The user reports having tested locally, without specifying individual scenarios/results;
that report does not mark every browser checklist item as passed.


## Clean URL navigation

Verification for this change: `npm test` passed 21 frontend tests; `npm run build` passed;
`./gradlew test --no-daemon` from backend passed 19 unit/API tests. MySQL tests were not rerun.
These checks do not constitute browser verification.

Replaced hash routing with browser history paths for catalogue, products, cart, accounts, orders
and admin. Filters use normal query parameters; old hash bookmarks convert automatically.
Google success/failure returns now target `/account`; restart the backend to apply that change.
Future static hosting needs an index.html fallback for frontend routes. Browser acceptance remains pending.


Reconciled on **29 November 2026** after clean URL navigation. Routing checks are recorded above;
JAR credential scans and MySQL results below are historical first-commit evidence. The backend JAR was subsequently rebuilt during CI preparation, including clean URL redirects.
See [setup](../README.md), [application plan](project-plan.md), [DevOps plan](devops-plan.md),
[verification checklist](app-verification.md) and [change history](changelog.md).

## Current scope and repository

North Trade is the independent WebshopNew learning project. The user authorized the local
catalogue, React migration, Google accounts, cart, checkout/orders, customer history, admin
management and app verification, followed by clean URL navigation and documentation updates.
The earlier first commit/push request was completed; the user subsequently requested committing and pushing the routing/documentation changes.

The user created private [ZininCode/north-webshop](https://github.com/ZininCode/north-webshop)
and now explicitly authorized the first commit/push, superseding their earlier hold. Local `main`
is initialized with SSH origin `git@github.com:ZininCode/north-webshop.git`; the remote was empty
before preparation. Initial source commit `ba7c9c1` was pushed successfully to origin/main using
`git push -u origin main`. GitHub Actions CI is configured. The user subsequently supplied staging infrastructure details
(above); application deployment/CD have not been performed by the agent. SNPVars remains read-only.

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
| Administration | Product/category create/edit/delete, available-stock editing, order inspection/shipping/cancellation |

No real payments, tax calculation, shipping charges, size/colour variants or image uploads.
Referenced products/categories cannot be deleted; historical products can be made unavailable
by setting stock to zero. Customer/admin order lists use 25-row pages.

V1 creates categories/products; V2 adds customers/orders/lines. Prices use `DECIMAL(12,2)`,
order totals `DECIMAL(16,2)`, and Java `BigDecimal`; API prices are decimal strings and cart
arithmetic uses integer cents. JDBC sessions initialize UTC. The browser displays local order time.
Flyway migrations and the expanded seed passed against disposable MySQL databases. The agent
has not applied migrations to the user's running shop database. The explicit admin request below
required only the matching account lookup/role update; no unrelated records were inspected.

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

## Latest verification — first commit preparation

On 29 November 2026, approved
`SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon` passed:
19 unit/API and 15 MySQL integration tests, zero failures/errors/skips, and a fresh executable JAR.
`npm test` passed 20 tests and `npm run build` passed TypeScript/Vite. No test MySQL directories
remained. The JAR was scanned against the preserved credential values: no matches and no private
files. Local import checks passed from backend/ and the project root. No real Google login was
repeated during this migration; the previous user confirmation remains the browser evidence.

Reports: `backend/build/test-results/test/` and `localIntegrationTest/`. The unit/API tests include
8 redirect/diagnostic tests. MySQL tests cover migrations/seed, ownership/admin, exact totals,
mid-write rollback, stock races, retries, CRUD and cancellation. Frontend tests cover models/API,
CSRF, cart restoration and React server markup, not interactive browser flows.

## Explicit administrator bootstrap

The user explicitly identified their intended Google account and requested administrator access.
The agent confirmed the running process belongs to this project, used only its dedicated local
DB configuration privately, checked the webshop migration, locked the matching account and
required exactly one match. The grant targeted that row's ID/issuer/subject and was committed
and verified as ADMIN. No credential values or private identity identifiers are recorded here.
No other account, stock/order data, reference database or source configuration was changed.
Refresh the frontend to reload its role/navigation; backend authorization reads the database role.
Admin UI/browser acceptance remains pending. No tests rerun for this runtime-only role change.

## Remaining application work

1. Browser verification: session refresh/logout, cart persistence across login, profile saving,
   checkout/history/cancellation, customer isolation/admin workflows, desktop/mobile/keyboard
   behaviour and browser console/network errors. Fix findings within the authorized app scope.
2. Clean frontend installation and a fresh audit are complete. Assess/fix the 8 reported
   dependency vulnerabilities (2 low, 1 moderate, 5 high); see CI preparation evidence above.
3. Keep private credentials out of tracking/packaging and preserve separate JAR/static artifacts.
   Credential cleanup and a fresh safe JAR are complete; full release readiness still depends on
   the remaining browser and dependency checks.

## Future DevOps work

The source is pushed to GitHub main and CI is configured (see above). Staging, controlled delivery,
versioned releases, deployed health monitoring/watchdog,
backups/restore, rollback/recovery and operational monitoring are unimplemented. Terraform is
later; Docker/Kubernetes are not defaults. Follow the [phased plan](devops-plan.md) only when
its next actions are explicitly authorized. No production deployment is recorded; user-supplied staging infrastructure is described above.

Current session permits command-specific approved execution outside the sandbox. This resolved
the earlier Gradle cache/wildcard-IP blocker for approved commands. Default filesystem/network
restrictions remain; recheck permissions after restart. Do not grant writes to SNPVars.
