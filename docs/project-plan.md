# Application and delivery plan

Current Kubernetes scope: operator confirms HTTPS/Google OAuth and frontend scaling,
self-healing, rolling restart and frontend rollback. Three frontend replicas/RollingUpdate
are reflected in source. [Minimal Kubernetes launcher](kubernetes.md#kubernetes-deployment-launcher)
is implemented using existing SHA-tagged GHCR images, SSH and kubectl; operator confirms
live checks passed with the existing SHA (both rollouts, health UP). New-image delivery
remains separate. Existing workflows
remain unchanged. This supersedes later-only Kubernetes planning below.

Updated 4 December 2026 from source, Git state and operator-reported Docker/native results. The older
29 November assumption that staging/deployment did not exist is superseded. Current evidence is
in [implementation status](implementation-status.md); chronology is in [changelog](changelog.md).

## Project goals

Maintain North Trade as a modernized NZ webshop and a practical CI/CD learning project. Use one
Java/Spring backend and one static React frontend, preserving working shop data while learning
verified artifacts, private configuration, restricted deployment authorization, release activation,
health verification and guarded recovery. The [DevOps plan](devops-plan.md) defines delivery phases
1–6 for native/AWS delivery and the current Docker → GHCR/CI/CD → Kubernetes learning sequence. Do not scaffold the implemented app again.

## Confirmed decisions

| Area | Decision |
| --- | --- |
| Source | Private ZininCode/north-webshop; active development on main; feature/docker retained |
| Backend | Java 21 / Spring Boot 3.5.16 / Gradle 8.14.4; executable JAR |
| Frontend | React 19.2.6 / TypeScript 5.9.3 / Vite 7.3.3; Node 22.22.2/npm 10.9.7 |
| Persistence | Dedicated MySQL; JPA/JDBC, Flyway schema evolution, Hibernate validation |
| Configuration | Shared/local/google .properties; secrets outside Git and packaged resources |
| Local execution | Backend 127.0.0.1:8090, Vite 127.0.0.1:3000; opt-in local,google profiles |
| Docker environments | Completed: local loopback 3001 and remote loopback 8083 behind HTTPS Caddy; persistent independent MySQL volumes, health checks and Google OAuth |
| Staging execution | Standalone JAR, Java 21/systemd, 127.0.0.1:8082, HTTPS Caddy/CloudFront |
| Static staging | S3/CloudFront at https://trade.northgenetics.org with SPA routing |
| Staging database | northtrade_staging, isolated from SNPVars; google profile plus explicit synthetic Flyway location |
| Releases | Exact successful CI backend/frontend artifacts, commit/run/checksums; no rebuild during deployment |
| Authorization | Separate upload/control roles and fixed root-owned helpers accepted; legacy key/sudo/helper retirement complete; fresh access and legacy-key denial verified |

Version pins describe source, not a fresh support/security audit. Architecture remains Gradle/React/
.properties; AngularJS/Maven suggestions are historical reference material.

## Implemented application and remaining acceptance

| Area | Implemented / evidence | Remaining acceptance |
| --- | --- | --- |
| Catalogue/design | Search, categories, pagination/details; 8 synthetic categories/14 products; operator reports staging catalogue working | Expanded mobile/keyboard/browser walkthrough |
| Accounts/security | Google-only OIDC, profiles, sessions/CSRF, roles/ownership; local and staging Google login user-confirmed | Scenario-level session/logout/profile and multiple-customer browser checks |
| Cart/orders | Browser cart; exact server totals/snapshots, transactional stock, idempotency, history/cancellation; automated correctness/concurrency checks | Full browser checkout/retry/cancellation journey |
| Administration | Local product-list, Add product and Categories pages plus existing orders; modal product Edit; staging admin user-confirmed on the older deployed build | New-route refresh/keyboard, modal save/cancel/errors and CRUD/stale-stock/order walkthrough |
| Health | Public GET /api/health, bounded MySQL readiness, minimal status JSON, no-store | Broader outage/watchdog/recovery exercises |
| Delivery | CI builds/artifacts, accepted small manual native deployment and real trial/rollback | Legacy retirement complete; local WSL Docker delivery installed/live validated; native CD/OIDC deferred |

A successful login or deployment does not establish every browser workflow passed. Preserve the
[browser acceptance checklist](app-verification.md). Dependency vulnerabilities were deferred by the
user while focusing on CI/CD; they remain unresolved, not an automatic blocker invented by this plan.

## Shop invariants

Public browsing does not require login. Verified Google issuer/subject identifies customers; new
accounts receive customer role. Existing admin elevation was explicitly authorized, not inferred
from email. Database roles and server-derived ownership guard all customer/admin actions. Keep
HttpOnly/SameSite cookies, staging Secure cookies, CSRF, same-origin API and forwarded-header rules.

The browser supplies IDs/quantities and delivery details, never authoritative prices/totals/roles.
Use BigDecimal/DECIMAL NZD, immutable order-line/delivery snapshots, atomic stock deduction, sorted
product locks and per-customer request-key uniqueness. Same request/payload retries reuse orders;
conflicting payloads fail. PLACED may become SHIPPED/CANCELLED; cancellation restores stock once.
Referenced categories/products cannot be deleted. Admin stock edits reject stale original quantities.

Cart persistence remains browser/origin-local, up to 50 distinct products and quantity 1–99.
Keep synthetic seed repeatable without resetting accounts, orders or existing stock. Local execution
and remote deployment use the same application; do not enable unrelated local settings on staging.

## Current delivery architecture

Docker (completed; URLs and project/volume names are in [README](../README.md#local-docker-compose-optional)):

```text
Local browser HTTP :3001 -> Nginx/React -> Spring backend -> Docker MySQL/named volume
Remote browser HTTPS docker-trade.northgenetics.org -> Caddy -> 127.0.0.1:8083
    -> Docker Nginx/React -> Spring backend -> separate Docker MySQL/named volume
```

Only Docker Nginx is published. CI publishes public GHCR app images; routine deployment uses the
local WSL launcher and installed restricted helper. [The manual guide](docker-remote-deployment.md)
retains initial environment/OAuth and historical image-transfer setup.
Docker delivery: operator verifies successful main Actions publication/SHA in browser -> WSL
launcher checks both public SHA tags -> local pinned SSH -> root-owned helper -> Compose backend/
frontend update and health checks. No Docker gh login/API requirement. GitHub publishes only, with no deployment SSH secrets.
It reuses the installed root-owned Compose/Nginx files and private environment; configuration updates
remain administrator maintenance. [Setup, permission boundaries and rollback](docker-cd.md).
Setup/access is complete; first live delivery at 24e961b and health checks passed per operator.
MySQL volume, native apps and AWS remain outside the helper.

Existing native/AWS staging remains:

```text
Browser -> CloudFront -> S3 static React / SPA routes
                    -> uncached API/OAuth/login routes -> HTTPS Caddy -> systemd JAR -> MySQL
```

Staging is running independently of Docker and North Genetics. Full production release/promotion
is not claimed. The accepted manual delivery architecture is:

```text
Explicit successful main CI -> gh -> retained backend/frontend artifact pair
  backend -> restricted SFTP inbox -> fixed systemd job -> versioned JAR/current symlink
  frontend -> AWS CLI -> S3 assets then HTML -> CloudFront invalidation/public verification
```

Runtime credentials stay outside routine delivery. Backend activation retains a protected backup;
code-only rollback requires unchanged packaged SQL, environment and Flyway history. No custom
cross-system transaction or automatic DB restore. [Current operating guide](native-deployment.md).
Legacy protocols/configuration transactions/recovery utilities are historical and removed locally.

## Latest frontend implementation

Shared light-grey buttons and smaller responsive page titles are implemented. Profile and product
row actions align. Google-only account dialog/popup and centered product-edit modal reuse existing
backend auth/CRUD semantics. Admin Add product, Categories and Manage orders are ordinary links to
separate routes; the old inline Add/category blocks and scroll-to-edit workaround are superseded.
Latest local run:31 frontend tests and TypeScript/Vite build passed. No backend/dependency changes,
new CI release or deployment is claimed. Manual acceptance remains in app-verification.md.

## Native acceptance and legacy retirement

Steps 1–6 passed, including live role confinement, trial 2b6783b, rollback to baseline 783546a /
CI 46966168058 and operator protected-file/Google/frontend verification. Step 7 is complete:
58 obsolete local files and exclusive installed legacy helpers/keys/sudo rule removed. Operator
privileged output plus agent fresh access/key-denial/health checks passed. Preserve releases/backups/state/credentials and all applications. Exact scope,
limits and evidence are in the [native guide](native-deployment.md#step-7-legacy-retirement--complete).
Source/test/config footprint falls from 8,711 to 883 physical lines; the retained env example adds
19 lines to the earlier 864 estimate. Native Actions CD/OIDC remain deferred. The user accepted
completion; retirement was published in ff6ed01. Active development and CI/GHCR publishing now
target main; feature/docker is retained. The approved integration uses fast-forward only and does
not deploy the application. Inspect Git log/upstream and Actions for publication state.

## Next goals and scope

1. GHCR publishing is implemented for main pushes; earlier feature run 47317800674 was agent-verified
   successful. Inspect the main run for each published commit. See [publishing instructions](docker-publishing.md).
2. Use the accepted single-command Docker delivery for future approved releases; keep rollback/
   restore/browser acceptance separate. No GitHub deployment job or key setup is needed.
3. Follow with standard Kubernetes in a separate learning environment after Docker CI/CD is reliable.
4. Preserve completed legacy retirement, verified access/health and the accepted
   native route and historical evidence. See the
   [audit and strategy](devops-plan.md#native-deployment-complexity-audit-and-freeze) and
   [engineering principles](../AGENTS.md#engineering-principles).
5. Keep browser, backup/restore and monitoring acceptance distinct from successful deployment;
   revisit deferred dependencies separately. Plans do not authorize remote changes.

Both Docker/OAuth deployments and both existing native remote applications are operator-confirmed
working. Preserve all environments and SNPVars' read-only boundary. No real payments, password
registration/reset, support mailboxes, exports, visitor tracking, genetics/AI features, queues or
microservices. Terraform and additional CI platforms remain separate decisions.

Inventory follow-up: restoring deleted samples and setting every stock value to100 remains pending
confirmation of local versus staging target. Preserve existing catalogue/account/order data meanwhile.
