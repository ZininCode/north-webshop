# WebshopNew — North Trade

North Trade is a modernized NZ webshop and practical DevOps project: product search, Google
accounts, cart, checkout, order history/cancellation and administration. The backend is a
layered Spring Boot 4 application and the frontend a React/TypeScript single-page app.
Native/AWS, Docker and Kubernetes delivery are implemented and live-verified within their
recorded scopes. Checkout is a demonstration: no real payments are collected. See [current
evidence and remaining acceptance](docs/implementation-status.md) and the
[browser checklist](docs/app-verification.md).

## Quick Deployment

Run from the repository root (`/home/q/app/webshopnew`) in WSL.

**Native deployment (AWS + VPS)** — https://trade.northgenetics.org
```bash
bash script/deploy-native.sh
```

**Docker deployment** — https://docker-trade.northgenetics.org
```bash
bash script/deploy-docker.sh
```

**Kubernetes deployment** — https://k8s-trade.northgenetics.org
```bash
bash script/deploy-k8s.sh
```

**Deploy all three environments** (Docker, then Kubernetes, then native)
```bash
bash script/deploy-all.sh
```

- **Version:** by default each script deploys the current Git commit (`HEAD`) and prints its SHA
  first. To deploy a specific version, add its full 40-character SHA, for example
  `bash script/deploy-all.sh e4946d72ba39e6acfaffeac6c1b243a5e3d027da`.
- **CI first:** push to `main` and wait until that commit's **Actions → CI** run has passed all
  three jobs (backend, frontend, publish). The scripts refuse a commit whose images or CI run are
  missing, before any server is changed.
- **All three:** `deploy-all.sh` runs the three scripts one after another for the same SHA and
  stops at the first failure; later environments are then left untouched.
- **Access needed:**
  - Native: `gh auth login` (read access to the repository's Actions), AWS credentials for the
    `northtrade-staging` profile (or set `AWS_PROFILE`), and the `northtrade-native-upload` /
    `northtrade-native-control` SSH aliases.
  - Docker: the `northtrade-docker-control` SSH key loaded in your agent; Docker CLI for the
    public image check. No GitHub login.
  - Kubernetes: SSH key for `nz@vmi3456682.contaboserver.net` (kubectl there); Docker CLI for the
    public image check.
- **Health check** after deploying (each prints `{"status":"UP"}`):

  ```bash
  curl -fsS https://trade.northgenetics.org/api/health
  curl -fsS https://docker-trade.northgenetics.org/api/health
  curl -fsS https://k8s-trade.northgenetics.org/api/health
  ```

- **Rollback:** [native](docs/native-deployment.md#security-and-rollback-boundaries),
  [Docker](docs/docker-cd.md#health-state-and-manual-rollback),
  [Kubernetes](docs/kubernetes.md#manual-rollback).

## Stack and repository

| Area | Technologies |
| --- | --- |
| Backend | Java 21, Spring Boot 4.2.0, Gradle 8.14.4, Spring Data JPA, Flyway |
| Frontend | React 19.2.9, React Router 8.5.3, TypeScript 5.9.3, Vite 7.3.3, Node 22; Vitest, ESLint, Prettier |
| Database | MySQL 8.0 |
| Containers and orchestration | Docker, Docker Compose, Kubernetes (kubeadm), containerd, Flannel |
| CI and image registry | GitHub Actions, GitHub Container Registry (GHCR), full commit SHA image tags |
| Hosting and delivery | Ubuntu/Contabo VPS, Nginx, Caddy HTTPS, systemd, AWS S3 and CloudFront |
| Authentication | Google OpenID Connect, backend sessions and CSRF protection |

Repository: [ZininCode/north-webshop](https://github.com/ZininCode/north-webshop).
One [GitHub Actions workflow](.github/workflows/ci.yml) runs the backend and frontend tests and
builds separate artifacts; on `main` it then publishes matching SHA-tagged images to GHCR.
See [CI checks and artifacts](docs/ci.md).
Docker and Kubernetes delivery is automated through operator-triggered commands.
This is **automated deployment with manual triggering**, rather than fully automated
continuous deployment: a successful push publishes artifacts/images but does not deploy them.
Deployment credentials stay outside GitHub Actions.

The live environments below still run earlier releases (Spring Boot 3.5); the restructured backend
and frontend and the Spring Boot 4 upgrade are not deployed yet. Each environment's recorded
version is in [current status](docs/implementation-status.md#deployment-state-and-evidence).

## Architecture

The backend uses the standard Spring Boot layers. Calls only go down:

```
Browser (React) ──HTTP/JSON──▶ controller ──▶ service ──▶ repository ──▶ MySQL
```

```
backend/src/main/java/nz/webshop/
├── controller/   HTTP only: URLs, validation, status codes
├── service/      business rules and transactions
├── repository/   database access (Spring Data JPA)
├── model/        tables and fixed values
├── dto/          JSON request and response records
├── exception/    domain errors mapped to problem responses
└── config/       security and Google sign-in
```

The React frontend mirrors that idea: pages call the `api/` modules, which call the backend.

```
frontend/src/
├── api/          request() with CSRF and errors; one file of calls per backend area; DTO types
├── pages/        one file per page (admin pages in pages/admin/)
├── components/   header, layout and access guards, product row, dialogs, form fields
├── session.tsx   signed-in user, cart and sign-in dialog state
├── cart.ts       cart storage and the checkout retry key
├── money.ts      exact cents and the 24.90:- price format
└── hooks.ts      useLoad (page data) and useAction (buttons and forms)
```

Routes are one table in `frontend/src/App.tsx`. Tests sit next to the code they test.

Design decisions worth knowing:

- **Stock cannot be oversold.** Checkout locks product rows (`SELECT … FOR UPDATE`) in a fixed
  order inside one transaction; simultaneous checkouts are covered by MySQL tests.
- **Repeated checkout submissions create one order.** The browser sends a request key; a retry
  with the same key and cart returns the original order.
- **Exact money.** Prices are `DECIMAL`/`BigDecimal`, totals are calculated on the server, and
  each order line keeps the product's name and price at checkout.
- **Identity from Google, roles from the database.** Customers are identified by Google issuer
  and subject; admin rights are read from the database on every admin request.
- **Schema owned by Flyway.** Hibernate only validates the schema; it never changes it.
- **Self-checking deployments.** `/api/health` checks the database. Docker health checks,
  Kubernetes probes and every deployment script wait for it; the native release script also rolls
  back automatically when that is safe. Docker and Kubernetes rollback are manual commands.

The [architecture document](docs/architecture.md) lists every endpoint, business rule and table in
a language-neutral form, plus the frontend layout.

## Current interface and admin pages

The frontend has smaller page titles, lighter grey buttons, aligned profile/product actions, a
Google sign-in dialog and modal product editing. Prices are shown as `24.90:-`, and the cart's
checkout button is **Place order**. Unknown addresses show a not-found page. Admin pages:

| Path | Purpose |
| --- | --- |
| /admin | Products/stock list, aligned Edit/Delete actions; Edit opens a populated modal |
| /admin/products/new | Add product form and clear action |
| /admin/categories | Add, rename and delete categories |
| /admin/orders | View orders/details, ship or cancel placed orders |

These pages remain admin-only. Shared links support navigation between them. The old inline editor/
scroll workaround is superseded; order contents/prices are not editable. Google sign-in uses a desktop
popup with session refresh and a same-tab mobile/Safari/blocked-popup fallback. The 41 frontend
tests (Vitest and Testing Library) cover money, cart, the API client, data loading, pages and
sign-in; browser, device/session/CRUD scenario acceptance remains in the
[checklist](docs/app-verification.md).

## Staging deployment

The [accepted manual native route](docs/native-deployment.md) retrieves an explicit successful
main CI artifact pair, uploads the backend over restricted SFTP, activates through systemd
and publishes the static frontend to AWS S3/CloudFront. Command: `bash script/deploy-native.sh`
([Quick Deployment](#quick-deployment)). It reuses an already downloaded, checksum-verified pair for that commit, so a retry or a
redeploy works after GitHub's 7-day artifact expiry. It checks health and keeps a protected
pre-release DB backup with guarded previous-pair rollback. The last verified baseline is
783546a / CI 46966168058 at https://trade.northgenetics.org.

Native transition Steps 1–7, real trial/rollback, Google/frontend sign-off and legacy retirement
are complete. Historical runbooks preserve evidence; their removed commands must not be used.
Native Actions CD/AWS OIDC remain deferred. Source publication does not deploy this environment.

## Database and configuration

Use the secret-free [staging.env example](script/staging.env.example). Keep private staging.env
outside Git; routine native deployment preserves `/etc/northtrade/staging.env` and does not rotate
credentials. Configuration changes require separate administrator maintenance and approval.
See [security/rollback boundaries](docs/native-deployment.md#security-and-rollback-boundaries).

Use the existing dedicated webshop database/account, separate from SNPVars. On a fresh setup,
create a dedicated MySQL database/user with schema/data privileges for Flyway. The app uses
**one permanent database per environment**, selected by `WEBSHOP_DB_URL`; all catalogue/customer/order tables
live there. Tests create separate temporary databases. Hibernate validates the schema; Flyway
owns schema changes.

Configuration under `backend/src/main/resources/`:

- `application.properties`: shared server, database, session and frontend-return settings.
- `application-local.properties`: opt-in synthetic catalogue seed.
- `application-google.properties`: opt-in Google OAuth settings.

Shared Google properties contain placeholders and optional private imports. Existing local
credentials were moved to `backend/.private/google.properties` (Git-ignored, outside packaged
resources). Imports work when launched from backend/ or the project root. Keep that file private;
it is not included in a fresh clone. For another machine, supply environment credentials or create
the same private override. Private overrides take precedence over the shared placeholder values.
No credentials belong in frontend variables, docs or shared IDE settings.

For the intended environment-based setup, provide these privately in the process that launches
backend (terminal environment or unshared IntelliJ run configuration):

| Variable | Purpose/example |
| --- | --- |
| `WEBSHOP_DB_URL` | Existing shop DB; example `jdbc:mysql://127.0.0.1:3306/webshop_local?connectionTimeZone=UTC` |
| `WEBSHOP_DB_USERNAME` | Dedicated webshop DB user |
| `WEBSHOP_DB_PASSWORD` | That user's private password |
| `WEBSHOP_GOOGLE_CLIENT_ID` | North Trade Google web client ID, used by the placeholder-based configuration |
| `WEBSHOP_GOOGLE_CLIENT_SECRET` | Matching active secret, used by the placeholder-based configuration |
| `SPRING_PROFILES_ACTIVE` | `local,google` for synthetic data and login; `local` for browsing/cart without Google |

Variables entered in a terminal are not automatically available to an IntelliJ-launched process,
and IntelliJ run-configuration variables are not automatically available in another terminal.
Literal properties values also do not become placeholders merely by defining a similarly named variable.

## Start locally

Run backend from **one** of the following, keeping the existing private DB/Google setup:

- IntelliJ: run `nz.webshop.WebshopApplication` with Java 21, backend main module/classpath,
  working directory `/home/q/app/webshopnew/backend`, profiles `local,google` and DB variables.
- WSL terminal with the required environment already set:

```sh
cd /home/q/app/webshopnew/backend
export SPRING_PROFILES_ACTIVE=local,google
./gradlew bootRun
```

Backend defaults to `127.0.0.1:8090`. Stop it with Ctrl+C in its terminal or Stop in IntelliJ
before restarting there. Flyway applies pending migrations/seed on startup; no manual SQL import
is needed. The local seed defines 14 synthetic products in 8 categories, including clothing.
It preserves existing rows/stock; see status for possible custom product-ID collisions.

Start the frontend separately in WSL:

```sh
cd /home/q/app/webshopnew/frontend
npm ci
npm run dev
```

Frontend checks: `npm run lint` (ESLint and Prettier), `npm test` (Vitest, TAP output for CI) and
`npm run build`. `npm run format` rewrites files in the shared style.

Keep both processes running and open **http://127.0.0.1:3000**. Vite proxies `/api`, `/oauth2`
and `/login/oauth2` to backend. Navigation uses clean paths such as `/products/1`, `/cart` and `/account` (React Router).
Vite supports direct page loads and refreshes. Deployed static hosting
serves `index.html` for frontend routes while preserving API/OAuth proxy routes. The dev server is local;
the staging version is already hosted separately. `npm run preview` serves built frontend output locally.

Google authorized callback:

```text
http://127.0.0.1:3000/login/oauth2/code/google
```

After login, the app returns to `/account`; failures use `/account?login=failed&reason=<safe-code>`.
The configured Google callback must match the selected environment.

Use this origin consistently: open `127.0.0.1`, not `localhost`. Browsers treat them as different
sites, so a sign-in started on `localhost` loses its session cookie when Google returns to
`127.0.0.1` and fails with `authorization_request_not_found`.
Authorized JavaScript origins can remain empty for this backend
OAuth flow. Login returns to `WEBSHOP_FRONTEND_URL` (default `http://127.0.0.1:3000`), with optional
callback override `WEBSHOP_GOOGLE_REDIRECT_URI`. If changing frontend port (`WEBSHOP_FRONTEND_PORT`),
update both URLs and Google client configuration. Set `WEBSHOP_PORT` consistently for backend/Vite
if changing backend port. See [accounts, admin setup and order rules](docs/accounts-and-orders.md).

## Local Docker Compose (optional)

The Docker stack runs Nginx/React, Java 21 and MySQL independently of native startup.
Only the frontend is published; backend and database ports stay internal.

| Environment | URL / host binding | Compose project | Database / persistent volume |
| --- | --- | --- | --- |
| Local Docker | http://127.0.0.1:3001 | `northtrade-local` | `northtrade_docker` / `northtrade-local_mysql_data` |
| Remote Docker | https://docker-trade.northgenetics.org → Caddy → `127.0.0.1:8083` | `northtrade-remote` | `northtrade_remote` / `northtrade-remote_mysql_data` |

For a fresh local setup, copy [.env.example](.env.example) to ignored `.env`, set two different
private database passwords, then run from the repository root:

```sh
docker compose up --build -d --wait
docker compose ps
curl --fail http://127.0.0.1:3001/api/health
```

The template enables the synthetic catalogue with the `local` profile and leaves Google off.
To enable login, set `DOCKER_SPRING_PROFILES_ACTIVE=local,google` and supply
`WEBSHOP_GOOGLE_CLIENT_ID` / `WEBSHOP_GOOGLE_CLIENT_SECRET` privately in `.env`.
The local Google callback is `http://127.0.0.1:3001/login/oauth2/code/google`.
Recreate the backend with `docker compose up -d --wait`, then restart Nginx with
`docker compose restart frontend` so it resolves the replacement backend address.

`docker compose down` retains database data; `down -v` deletes it. Changing environment
passwords does not rotate passwords in an initialized database. Private files are excluded
from Git and image build contexts; never pass credentials as image build arguments.

## Remote Docker Compose

Routine delivery: `bash script/deploy-docker.sh` ([Quick Deployment](#quick-deployment),
[guide](docs/docker-cd.md#routine-single-command-deployment)). The 22-line launcher verifies both public SHA tags before restricted SSH; the installed 83-line
root-owned helper pulls and updates only backend/frontend, then checks health. Private key/host pin
stay in WSL. No gh login/API, extra GitHub secrets or automatic deployment on source push. The
operator confirms the first live run at 24e961be4f6dcda077f9e27fd5ef7f046171c3e3 passed. MySQL volume,
private environment and unrelated applications are preserved; live rollback/DB restore are separate.
The [manual guide](docs/docker-remote-deployment.md) retains initial setup/maintenance context; do
not repeat old build/save/load procedures for routine GHCR delivery. The private `.env.remote`
uses separate remote credentials.
Set `REMOTE_SPRING_PROFILES_ACTIVE=google` for remote login; the synthetic catalogue configuration
is independent of that profile. Remote Nginx forwards HTTPS metadata and session cookies are Secure.

Local and remote Docker deployment is complete: Google OAuth, persistent MySQL storage and health
checks work; remote HTTPS terminates at Caddy. The operator confirms runtime operation and both
existing non-Docker remote applications. These are operator-reported results. Native startup,
existing databases and the native/AWS deployment flow remain separate.

The publish job in `ci.yml` builds and publishes linux/amd64 backend and remote frontend
SHA-tagged images on main after the tests pass. [Publishing setup](docs/docker-publishing.md#github-setup-and-triggers)
owns package permissions and optional dispatch. GitHub only publishes; local operator invocation
controls delivery. Administrator-only [manual rollback](docs/docker-cd.md#health-state-and-manual-rollback)
uses the retained previous pair and requires migration compatibility.

## Kubernetes Deployment

Live application: **[k8s-trade.northgenetics.org](https://k8s-trade.northgenetics.org)**,
with HTTPS and Google OAuth.

A remote single-node kubeadm cluster on the Contabo VPS runs containerd and Flannel.
The dedicated `northtrade` namespace contains frontend/backend Deployments, internal
ClusterIP Services and a MySQL StatefulSet with independent persistent local storage.
ConfigMaps hold application/Nginx settings; private Secrets supply database and OAuth
credentials. Resource requests/limits and startup, readiness and liveness probes are configured.

Live verification confirmed horizontal frontend scaling from one to three replicas,
automatic Service endpoint registration, Pod self-healing, rolling updates/restarts,
version rollback and single-command deployment. The operator also verified deployment
of a new image version, rollback to the previous version and successful redeployment.

Routine delivery: `bash script/deploy-k8s.sh` ([Quick Deployment](#quick-deployment)). It checks
that both GHCR images exist, deploys them, waits for backend/frontend rollouts and checks
public health. Deployment is automated but manually triggered; GitHub Actions does not
initiate it. Current limits are a single node, backend Recreate downtime/session loss
and manual, migration-compatible rollback. See [architecture, verified results and
routine operations](docs/kubernetes.md).

The project favors standard platform tools and focused checks. The retired native framework
is frozen; current delivery uses the documented small scripts. See
[engineering principles](AGENTS.md#engineering-principles) and the
[audit decision](docs/devops-plan.md#native-deployment-complexity-audit-and-freeze).

## Check and build

From `frontend/`:

```sh
npm run lint    # ESLint and Prettier
npm test        # Vitest
npm run build   # TypeScript check and production build
```

CI runs `npm test` and `npm run build`; run `npm run lint` locally before committing.

From `backend/`, without enabling Google in the test process:

```sh
SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest --no-daemon
```

`localIntegrationTest` requires Linux MySQL 8 `mysqld` and `mysql`. It starts its own MySQL process
under a private temporary directory on a random loopback port, migrates/seeds synthetic fixtures,
and stops/removes that process/directory afterwards. It does not use the running shop/system MySQL
or SNPVars. Alternatively, `integrationTest` uses explicitly supplied **disposable**
`WEBSHOP_TEST_DB_URL`, `WEBSHOP_TEST_DB_USERNAME`, `WEBSHOP_TEST_DB_PASSWORD`; tests mutate/delete
fixtures there. Never target the live shop database. Docker is not required.

Build and verify separate artifacts with:

```sh
SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon
```

`sh script/check-local.sh` runs unit tests and both builds; MySQL integration is a separate step.
Keep credential literals out of shared resources before any packaging. Outputs:
`backend/build/libs/webshop-backend-0.1.0-SNAPSHOT.jar`, `frontend/dist/`.
Reports: `backend/build/reports/tests/`; XML under `backend/build/test-results/`.

`GET /api/health` provides public, non-cacheable readiness: HTTP 200 `{"status":"UP"}`
only when Spring is ready and MySQL responds; otherwise HTTP 503 `{"status":"DOWN"}`.
The database wait is bounded to two seconds. See [health checks and limitations](docs/health.md).

Current counts: 39 backend unit/API tests, 18 isolated MySQL tests and 41 frontend tests. Recorded
runs and unresolved dependency findings are in [current status](docs/implementation-status.md).
Operational script tests are local checks, not hosted CI jobs; live OAuth success does not replace
full browser scenario acceptance.

## Project documents

- [Current status and remaining work](docs/implementation-status.md)
- [Architecture](docs/architecture.md); [backend](docs/backend-restructure-plan.md) and
  [frontend](docs/frontend-restructure-plan.md) restructure plans
- [Application plan](docs/project-plan.md) and [phased CI/CD plan](docs/devops-plan.md)
- [CI](docs/ci.md), [image publishing](docs/docker-publishing.md), [Docker delivery](docs/docker-cd.md)
  and [health checks](docs/health.md)
- [Simplified native architecture and VPS transition](docs/native-deployment.md)
- [Kubernetes deployment, verified results and rollback](docs/kubernetes.md)
- [Browser verification](docs/app-verification.md) and [account/order setup](docs/accounts-and-orders.md)
- [Change history and image prompts](docs/changelog.md)
- [Session handoff](docs/session-handoff.md), [startup/permissions](docs/codex-startup.md)
- [Agent instructions](AGENTS.md#documentation-and-progress-records), [historical references](docs/reference-notes.md)

Original [backend](https://github.com/ZininCode/WebshopJava) and
[frontend](https://github.com/ZininCode/WebshopAngularJS) repositories remain references.
