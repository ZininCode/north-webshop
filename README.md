# WebshopNew — North Trade

A local webshop modernization and DevOps learning project. Catalogue, Google accounts, profiles,
cart, demonstration checkout, history/cancellation and admin management are implemented. The user
confirmed local catalogue operation and Google sign-in. Remaining browser acceptance/release
preparation is listed in [current status](docs/implementation-status.md) and the
[verification checklist](docs/app-verification.md). No real payments are collected.

## Stack and repository

Java 21 / Spring Boot 3.5.16 / Gradle 8.14.4; MySQL 8.0.16+, JPA/JDBC and Flyway.
React 19.2.6 / TypeScript 5.9.3 / Vite 7.3.3; Node 22.22.2 / npm 10.9.7.
Spring configuration uses `.properties`, not YAML. React/Gradle supersede earlier Angular/Maven choices.
Backend JAR and static frontend output are separate artifacts.

Repository: [ZininCode/north-webshop](https://github.com/ZininCode/north-webshop), created private
by the user. The first source commit (`ba7c9c1`) was pushed successfully to `main`; SSH origin
is configured. Docker work is maintained on `feature/docker`, separately from `main`.
GitHub Actions CI is configured in [.github/workflows/ci.yml](.github/workflows/ci.yml);
see [CI checks and artifacts](docs/ci.md). No automated deployment is configured. SNPVars remains an independent read-only reference.

## Current interface and admin pages

The current frontend includes: smaller page titles, lighter grey buttons,
aligned profile/product actions, a Google sign-in dialog and modal product editing. Admin navigation
uses separate pages:

| Path | Purpose |
| --- | --- |
| /admin | Products/stock list, aligned Edit/Delete actions; Edit opens a populated modal |
| /admin/products/new | Add product form and clear action |
| /admin/categories | Add, rename and delete categories |
| /admin/orders | View orders/details, ship or cancel placed orders |

These pages remain admin-only. Shared links support navigation between them. The old inline editor/
scroll workaround is superseded; order contents/prices are not editable. Google sign-in uses a desktop
popup with session refresh and a same-tab mobile/Safari/blocked-popup fallback. Backend auth is
unchanged. Latest local evidence: **31 frontend tests and TypeScript/Vite build passed**; browser,
refresh and real OAuth/CRUD acceptance is still listed in the [checklist](docs/app-verification.md).
Docker builds include this UI; native/AWS delivery continues to use its separately verified CI artifacts.

## Staging deployment

A [simplified manual native replacement](docs/native-deployment.md) is implemented and tested locally:
trusted CI artifacts via gh, SFTP/systemd backend activation, standard AWS CLI frontend publication,
health checks and migration-aware basic rollback. It is **not installed on the VPS**. Its planned
post-cutover footprint is approximately 850 lines including tests/config and retained small helpers;
[current status](docs/implementation-status.md#simplified-native-deployment--local-replacement)
records the 854-line post-cutover total (89.3% below the audited baseline), including supporting
configuration. This reduction is expected after retirement, not achieved while both coexist. Native
CD/OIDC are deferred. The existing process below remains
usable until separately approved cutover; never run both processes concurrently.

The operator confirms working backend/frontend/OAuth/catalogue/admin staging and completed restricted
SSH authorization/boot enablement. The [unified deployment](docs/unified-staging-deployment.md) is implemented and its first live run
completed, including frontend publication and 27 public checks (operator-reported). A logging fix
and home-parent repair are prepared; their execution is not yet confirmed. Normal deployment
retrieves exact artifacts from a successful CI run:

```bash
bash script/deploy-staging.sh --yes
```

Use --ci-run-id RUN_ID for reproducibility; optional --env-file supplies your external private
configuration. --env-file with --config-only performs no artifact retrieval or AWS access. The
unified flow coordinates backend first, then frontend, durable locking and guarded recovery.
The [legacy backend guide](docs/staging-backend-deployment.md) remains for exceptional bootstrap;
do not use first-deployment/resume against this initialized staging database. No automated CD
workflow exists yet. The [release guide](docs/staging-release-delivery.md) documents resolver details.

## Database and configuration

See [configuration management](docs/staging-configuration-management.md), the secret-free
[staging.env example](script/staging.env.example) and [restricted SSH](docs/staging-access-provisioning.md).
Keep private staging.env outside Git. Routine unified deployments use restricted identities without
personal sudo; privileged helper maintenance remains administrative. Without --env-file, the working
VPS configuration is preserved. No phase 5 remote changes were performed by the agent.

Use the existing dedicated webshop database/account, separate from SNPVars. On a fresh setup,
create a dedicated MySQL database/user with schema/data privileges for Flyway. The app uses
**one permanent database**, selected by `WEBSHOP_DB_URL`; all catalogue/customer/order tables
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

Keep both processes running and open **http://127.0.0.1:3000**. Vite proxies `/api`, `/oauth2`
and `/login/oauth2` to backend. Navigation uses clean paths such as `/products/1`, `/cart` and `/account`. Old hash bookmarks
are converted to clean paths. Vite supports direct page loads and refreshes. Future static hosting
must serve `index.html` for frontend routes while preserving API/OAuth proxy routes. The dev server is local;
the staging version is already hosted separately. `npm run preview` serves built frontend output locally.

Google authorized callback:

```text
http://127.0.0.1:3000/login/oauth2/code/google
```

After login, the app returns to `/account`; failures use `/account?login=failed&reason=<safe-code>`.
Restart the backend to apply the clean URL redirect change. The Google callback above is unchanged.

Use this origin consistently. Authorized JavaScript origins can remain empty for this backend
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

The [manual deployment guide](docs/docker-remote-deployment.md) covers the explicit
[remote override](compose.remote.yaml), [.env.remote.example](.env.remote.example), image
build/save/SSH/load commands and secure OAuth input. Remote images are built locally for
`linux/amd64` and loaded on the VPS under `/opt/northtrade-docker`; that remains the current
deployment path. A separate [GHCR publishing workflow](docs/docker-publishing.md) runs on pushes
to `feature/docker`; the operator reports successful publication on the second attempt after
temporary Maven Central rate limiting. No automatic
VPS deployment exists. The private `.env.remote` uses separate remote credentials.
Set `REMOTE_SPRING_PROFILES_ACTIVE=google` for remote login; the synthetic catalogue configuration
is independent of that profile. Remote Nginx forwards HTTPS metadata and session cookies are Secure.

Local and remote Docker deployment is complete: Google OAuth, persistent MySQL storage and health
checks work; remote HTTPS terminates at Caddy. The operator confirms runtime operation and both
existing non-Docker remote applications. These are operator-reported results. Native startup,
existing databases, the native/AWS deployment flow and its CI workflow remain separate and unchanged.

The new `docker-publish.yml` runs tests then builds/publishes `linux/amd64` backend and remote
frontend images with full commit-SHA tags on pushes to `feature/docker`, without a main merge.
[GitHub setup](docs/docker-publishing.md#github-setup-and-triggers) covers package permissions and
optional manual dispatch. No PAT/runtime credentials are needed in Actions. Select images from a
successful run and retain their SHA/digests; VPS deployment automation and Kubernetes remain future work.

This small webshop and practical DevOps training project favors standard platform tools and
focused tests. The native deployment complexity audit led to a freeze on further framework
development; existing code and operating guides are preserved while the approved small manual
native replacement is prepared for separate cutover approval. Next: simple Docker CI/CD, then
standard Kubernetes implementations, preserving isolation, health checks and basic rollback.
See the [engineering principles](AGENTS.md#engineering-principles) and
[audit and training plan](docs/devops-plan.md#native-deployment-complexity-audit-and-freeze).

## Check and build

From `frontend/`:

```sh
npm test
npm run build
```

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

First-commit preparation reran 19 unit/API and 15 MySQL tests, 20 frontend tests and both builds:
all passed. The fresh JAR includes the Google fixes and passed a credential-content check.
Detailed browser acceptance and deferred dependency findings remain; see
[evidence/limits](docs/implementation-status.md). Operational tests currently run locally and are
not yet included in the hosted CI workflow.

## Project documents

- [Current status and remaining work](docs/implementation-status.md)
- [Application plan](docs/project-plan.md) and [phased CI/CD plan](docs/devops-plan.md)
- [Simplified native architecture and VPS transition](docs/native-deployment.md)
- [Browser verification](docs/app-verification.md) and [account/order setup](docs/accounts-and-orders.md)
- [Change history and image prompts](docs/changelog.md)
- [Session handoff](docs/session-handoff.md), [startup/permissions](docs/codex-startup.md)
- [Agent instructions](AGENTS.md#documentation-and-progress-records), [historical references](docs/reference-notes.md)

Original [backend](https://github.com/ZininCode/WebshopJava) and
[frontend](https://github.com/ZininCode/WebshopAngularJS) repositories remain references.
