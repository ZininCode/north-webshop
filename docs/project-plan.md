# Application and delivery plan

Updated 3 December 2026 from source, Git state and operator-reported Docker/native results. The older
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
| Source | Private ZininCode/north-webshop; Docker work on feature/docker, separate from main |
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
| Authorization | Current legacy CI/management identities remain; replacement uses separate upload/control access and fixed root-owned helpers, pending cutover |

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
| Delivery | CI builds/artifacts, restricted staging deployment, unified scripts and first successful live run | Native framework frozen; outstanding repair/recovery evidence retained, phase 6 not implemented |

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

Only Docker Nginx is published. App images are built locally and delivered manually by
save/SSH/load; [the manual guide](docker-remote-deployment.md) includes environment and OAuth setup.
Existing native/AWS staging remains:

```text
Browser -> CloudFront -> S3 static React / SPA routes
                    -> uncached API/OAuth/login routes -> HTTPS Caddy -> systemd JAR -> MySQL
```

This staging architecture exists per operator confirmation. Full production release/promotion is
not claimed. Application/runtime credentials remain private; the CI identity cannot replace them.
The unified entry supports normal deployment, optional --env-file and config-only; backend precedes
frontend with durable reservation, health checks, retained artifacts and guarded paired recovery.
See [the runbook](unified-staging-deployment.md) for precise limitations and prepared repair commands.

## Latest frontend implementation

Shared light-grey buttons and smaller responsive page titles are implemented. Profile and product
row actions align. Google-only account dialog/popup and centered product-edit modal reuse existing
backend auth/CRUD semantics. Admin Add product, Categories and Manage orders are ordinary links to
separate routes; the old inline Add/category blocks and scroll-to-edit workaround are superseded.
Latest local run:31 frontend tests and TypeScript/Vite build passed. No backend/dependency changes,
new CI release or deployment is claimed. Manual acceptance remains in app-verification.md.

## Simplified native replacement

Approved local implementation replaces custom orchestration with gh, SFTP/SSH, systemd, shell and
AWS CLI; existing Flyway handles migrations. Preserve private configuration and deployment isolation,
health, backups and basic migration-aware rollback. Advanced transactions/recovery/custom protocols
are intentionally absent. [Architecture and transition](native-deployment.md) and
[measured status](implementation-status.md#simplified-native-deployment--local-replacement) distinguish
local tests from pending VPS acceptance. Old scripts stay unchanged until cutover. Native CD/OIDC
remain deferred. Source publication on feature/docker is requested; no infrastructure changes,
legacy removal or main merge before separately approved remote acceptance.

## Next goals and scope

1. GHCR publishing is implemented and operator-reported successful on the second attempt after
   temporary Maven Central rate limiting. See [publishing instructions](docker-publishing.md).
2. Next design simple Docker CI/CD using standard Actions/Compose functionality, published image
   references, health checks and basic rollback; VPS automation is not implemented yet.
3. Follow with standard Kubernetes in a separate learning environment after Docker CI/CD is reliable.
4. Keep the legacy native framework frozen and intact through replacement validation/cutover.
   The approved local replacement is ready for separate VPS transition review. See the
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
