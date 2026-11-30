# Session handoff — 30 November 2026

Latest: CI workflow creation and push are explicitly authorized. See [CI](ci.md) and
[current status](implementation-status.md) for local validation and unresolved dependency advisories.
The user reported the first hosted CI run green; no agent-observed remote result. User reports local testing; exact scenarios unspecified.
The backend JAR has now been rebuilt during CI preparation. No deployment is authorized.

## Latest local change: readiness endpoint

`GET /api/health` is implemented with readiness/MySQL checks, status-only JSON, 200/503,
no-store, a two-second database wait and one worker/no queue. See [health](health.md).
Fresh backend run passed 32 unit/API and 16 temporary MySQL tests; frontend 21 tests/build passed.
JAR rebuilt. The follow-up review authorizes commit/push to main; new hosted CI/artifact
verification is pending authenticated GitHub access. No deployment/CD/VPS/AWS access. Staging infrastructure was supplied
by the user and remains unverified; see current status. Dependency fixes are deferred by the user.

## Previous local change: clean URLs

Verification for this change: `npm test` passed 21 frontend tests; `npm run build` passed;
`./gradlew test --no-daemon` from backend passed 19 unit/API tests. MySQL tests were not rerun.
These checks do not constitute browser verification.

Frontend navigation now uses browser history paths instead of hashbang links. Existing hash
bookmarks convert to paths. Google redirects now use `/account`; restart the backend. Future
static hosting must provide an index.html fallback for frontend routes. Browser verification pending.


> **First-commit update, 29 November 2026:** the user now authorizes Git commit/push to private
> `ZininCode/north-webshop`; the earlier hold on repository work is superseded. Local `main` has
> SSH origin configured. Google credentials moved to ignored `backend/.private/google.properties`,
> shared placeholders/imports restored, both launch directories verified. Fresh run passed
> 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds; JAR credential scan passed.
> Superseded for CI: the user subsequently authorized the CI workflow and push. Deployment remains
> unauthorized and unimplemented. See current status for verification and dependency findings.


Read [AGENTS.md](../AGENTS.md), [README](../README.md), [current status](implementation-status.md),
[app plan](project-plan.md), [DevOps plan](devops-plan.md) and [browser checklist](app-verification.md).
The latest implementation replaced hashbang routing with clean URLs; this follow-up reconciled docs.
The user requested committing and pushing those changes. Earlier work committed/pushed the initial source and
safely externalized local credentials.
Initial source commit `ba7c9c1` reached origin/main. Private imports, all checks and the fresh JAR
were verified; source remains separate from ignored runtime/build/IDE data.

## Preserve the implemented app

North Trade already has React/TypeScript/Vite catalogue and 14 synthetic products across 8
categories, Google accounts, profiles, browser-persisted cart, transactional/idempotent checkout,
customer history/cancellation and admin products/categories/stock/orders. Java 21/Spring Boot/
Gradle/MySQL/Flyway backend. Do not scaffold a second app or revert to Angular/Maven/YAML.
Shared/local/google Spring settings use `.properties`. Keep the existing North Trade design/assets.

The user authorized local app implementation and verification. Their latest request was to
update docs first. Complete browser verification/fix actual findings when continuing app work;
CI workflow creation and push are explicitly authorized; infrastructure/deployment remain later work.

## Verified results, with limits

- Latest normal Gradle unit/API run: **19 passed**, zero failures/errors/skips.
- Preceding MySQL run: **15 passed**, including catalogue, transaction rollback, ownership,
  stock races, same-key checkout and admin management. Not rerun for the routing change.
- Frontend: **21 tests and TypeScript/Vite build passed** for clean URL navigation. Coverage
  includes history events/bookmark migration with simulated browser objects, model/API and server
  markup; it is not interactive browser verification.
- **User confirmed local Google sign-in works after replacing the secret.** Earlier Chrome
  catalogue operation was user-reported too. Do not treat login as still blocked.
- First-commit preparation reran all 19 unit/API and 15 MySQL tests, 20 frontend tests and both
  builds successfully. The first-commit JAR passed a credential-content scan but predates the clean URL redirect change.

The wrong-port Google return was fixed using explicit frontend URL (default port 3000).
Earlier synthetic probes found 401 `invalid_client`; secret replacement resolved it. Do not repeat
probes or ask for credentials without a new reason. Safe OAuth/transport error categories remain.

## Credentials and runtime

Google credentials are preserved in ignored `backend/.private/google.properties`, outside
packaged resources. Shared Google properties contain placeholders/private imports, verified
from backend/ and root launch directories. Do not print, track, overwrite or package the private
file. Fresh clones need their own private runtime configuration.

Backend `127.0.0.1:8090`, frontend `127.0.0.1:3000`, profiles `local,google`.
Callback `http://127.0.0.1:3000/login/oauth2/code/google`. Backend and frontend are separate
processes. One persistent webshop DB; integration tests own temporary DB processes. Do not
inspect live customer records for convenience or stop an unrelated server.

## Next bounded work

1. Recheck permissions and Git state; the first push is complete. Preserve uncommitted clean URL
   source/documentation changes. Restart backend to load `/account` redirects before browser checks.
2. Verify session refresh/logout, cart across login, profile persistence and full checkout/history/
   cancellation/admin flows in Chrome; record user vs agent checks separately. Explicitly
   identify any future target account before changing roles. The user-requested initial admin
   grant is complete and verified for exactly one matching Google account; refresh UI for Admin.
   No private account identifiers are stored in these records.
3. Check mobile/keyboard/error states and fix actual findings, then run relevant checks.
4. Complete clean frontend install/audit. Credential externalization and a fresh scanned JAR
   are complete; maintain private imports and keep credentials outside tracking/artifacts.
5. Keep status/history synchronized; do not mark unchecked walkthrough items complete.

## Permissions and external boundaries

The user selected **1. Ask for approval**. Approved backend execution outside the sandbox worked;
earlier cache/wildcard-IP and disabled-approval failures are historical. Default sandbox/network
restrictions remain. Recheck effective policy after restart and request narrowly scoped approval
for blocked authorized commands. Do not loosen reference-project boundaries.

User-created private repo: `https://github.com/ZininCode/north-webshop`; user now explicitly
requested commit/push, superseding the earlier hold. CI is separately authorized; provisioning/deployment remain unauthorized. SNPVars remains read-only: no edits/builds/tests/secrets/services/databases/production actions.
