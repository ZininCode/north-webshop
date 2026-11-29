# Current implementation status

Reconciled on **29 November 2026** after the authorized first commit/push and credential migration.
Current verification below includes freshly rerun backend/frontend checks and artifact scans.
See [setup](../README.md), [application plan](project-plan.md), [DevOps plan](devops-plan.md),
[verification checklist](app-verification.md) and [change history](changelog.md).

## Current scope and repository

North Trade is the independent WebshopNew learning project. The user authorized the local
catalogue, React migration, Google accounts, cart, checkout/orders, customer history, admin
management and app verification. Their latest request authorized committing and pushing the project.

The user created private [ZininCode/north-webshop](https://github.com/ZininCode/north-webshop)
and now explicitly authorized the first commit/push, superseding their earlier hold. Local `main`
is initialized with SSH origin `git@github.com:ZininCode/north-webshop.git`; the remote was empty
before preparation. Initial source commit `ba7c9c1` was pushed successfully to origin/main using
`git push -u origin main`. No CI, staging or external deployment is configured. SNPVars remains read-only.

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
has not applied migrations to the user's running shop database or inspected its private records.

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

## Remaining application work

1. Browser verification: session refresh/logout, cart persistence across login, profile saving,
   checkout/history/cancellation, customer isolation/admin workflows, desktop/mobile/keyboard
   behaviour and browser console/network errors. Fix findings within the authorized app scope.
2. Fresh dependency audit and a normal clean frontend install. Earlier network/install restrictions
   do not prove a current dependency problem or a clean security audit.
3. Keep private credentials out of tracking/packaging and preserve separate JAR/static artifacts.
   Credential cleanup and a fresh safe JAR are complete; full release readiness still depends on
   the remaining browser and dependency checks.

## Future DevOps work

The first source commit was pushed successfully to GitHub main. CI, staging, controlled delivery,
versioned releases, health/watchdog,
backups/restore, rollback/recovery and operational monitoring are unimplemented. Terraform is
later; Docker/Kubernetes are not defaults. Follow the [phased plan](devops-plan.md) only when
its next actions are explicitly authorized. No production resources have been configured.

Current session permits command-specific approved execution outside the sandbox. This resolved
the earlier Gradle cache/wildcard-IP blocker for approved commands. Default filesystem/network
restrictions remain; recheck permissions after restart. Do not grant writes to SNPVars.
