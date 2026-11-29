# Application plan

> **First-commit update, 29 November 2026:** the user now authorizes Git commit/push to private
> `ZininCode/north-webshop`; the earlier hold on repository work is superseded. Local `main` has
> SSH origin configured. Google credentials moved to ignored `backend/.private/google.properties`,
> shared placeholders/imports restored, both launch directories verified. Fresh run passed
> 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds; JAR credential scan passed.
> Superseded for CI: the user subsequently authorized the CI workflow and push. Deployment remains
> unauthorized and unimplemented. See current status for verification and dependency findings.


Updated **29 November 2026** to reflect implemented source and accepted decisions. Earlier
Angular/AngularJS/Maven recommendations are superseded by React/TypeScript/Vite and Gradle.
History is in [changelog](changelog.md); evidence is in [current status](implementation-status.md).

## Purpose and authorized scope

Build North Trade as a modernized version of the original NZ webshop, then use it for practical
CI/CD and operations learning. One source project contains `backend/`, `frontend/`, `script/`
and `docs/`; future workflows belong in `.github/workflows/`.

The user authorized local catalogue, Google accounts, cart, demonstration checkout/orders,
customer history, admin management and app verification. Those features exist. Full browser
verification and release preparation remain. Clean browser history URLs are implemented;
routing browser acceptance remains pending.
The user has now explicitly requested Git commit/push to private `ZininCode/north-webshop`.
Local main and SSH origin are configured; the earlier hold is superseded. CI is now separately authorized by the user; deployment remains unauthorized.

## Confirmed implementation decisions

| Decision | Current choice |
| --- | --- |
| Backend | Java 21 / Spring Boot 3.5.16 / Gradle 8.14.4 wrapper; executable JAR |
| Frontend | React 19.2.6 / TypeScript 5.9.3 / Vite 7.3.3; static build |
| Runtime tools | Node 22.22.2 / npm 10.9.7 |
| Database | One dedicated webshop MySQL database; JPA/JDBC, Flyway migrations and schema validation |
| Configuration | Shared/local/google `.properties` files; runtime credentials must be external before packaging/Git |
| Navigation | Clean browser history paths and query filters; old hash bookmarks convert automatically |
| Local addresses | Frontend `127.0.0.1:3000`; backend `127.0.0.1:8090` |
| Money | NZD, exact decimals; item-price sum only, no shipping/tax/payment calculation |
| Sample catalogue | 14 synthetic products, 8 categories; bundled generated product images |
| Cart | Browser/origin-local IDs/quantities, 50 distinct lines, quantity 1–99; no device synchronization |
| Cancellation | Customers cancel own PLACED orders; admins ship/cancel PLACED orders; terminal states final |
| Administrator bootstrap | Explicit issuer/subject account selection through the webshop DB; no default admin/public role selection |

Version pins describe this implementation, not a permanent support/security assessment. Update
only when requested or necessary for an actual finding, with suitable checks.

## Milestones and acceptance

| Milestone | Implementation/evidence | Remaining acceptance |
| --- | --- | --- |
| Catalogue/design | APIs, search/categories/pagination/details, North Trade design and clothing photos; automated catalogue tests pass; earlier Chrome operation user-confirmed | Expanded catalogue mobile/keyboard/browser walkthrough |
| Accounts/security | Google OIDC, issuer/subject identity, sessions/CSRF, profiles/ownership/roles; basic Google login user-confirmed after secret replacement | Session refresh/logout, profile persistence and multiple-customer browser checks |
| Cart/orders | Persistent cart, server totals/snapshots, atomic stock, locks/idempotency and cancellation; MySQL correctness/concurrency tests pass | Full browser cart-to-order/failure/retry/history/cancellation journey |
| Administration | Product/category/stock/order services and screens; authorization/CRUD/stale-stock checks pass | Explicit intended-admin setup and browser walkthrough |
| Release preparation | Private credential migration, both builds and artifact scan passed | Resolve eight audited dependency vulnerabilities and remaining browser acceptance |
| CI/CD/operations | CI workflow implemented; hosted result not yet observed | First hosted run; staging/delivery/operations remain future work in [DevOps plan](devops-plan.md) |

First-commit preparation passed all 19 unit/API and 15 MySQL tests, 20 frontend tests and both
builds. See status for commands, artifact checks and browser limits.

## Application rules to preserve

Public browsing does not require login. Google-only login creates a customer identified by
issuer/subject; verified email is required. All new accounts default to customer. Database roles
and server-derived identity guard customer/admin actions. Session cookies are HttpOnly,
SameSite=Lax and Secure for future HTTPS hosting. CSRF protects state changes.

The browser sends product IDs/quantities and delivery details. The server reads current prices,
calculates exact totals and creates immutable name/price/quantity/currency/delivery snapshots.
One transaction creates orders/lines and deducts stock; any failure rolls it back. Lock products
in consistent ID order; serialize each customer's submissions and enforce customer/request-key
uniqueness. Same-key/same-payload retries reuse the order; different payloads conflict.

Cancellation restores stock transactionally once. Shipped/cancelled orders cannot transition to
another state. Referenced categories/products cannot be deleted. Admin stock updates compare
original stock to reject stale forms. Uploaded images and product variants are not part of this
milestone; fashion products are synthetic single-size examples.

Use DTO/validated service boundaries and deliberate response projections. Do not expose entity
relationship graphs or trust submitted customer IDs/prices/totals/roles. Preserve useful failures,
exact money, accessibility, synthetic fixtures and bounded pagination.

## Next application work, in order

1. Complete [browser verification](app-verification.md) while preserving the working Google setup.
   Identify any intended admin explicitly before elevating an account. Record who ran each check.
2. Fix actual findings; rerun checks appropriate to those changes.
3. Complete clean dependency installation/audit and assess actual advisories, without claiming
   unsupported security fixes.
4. Preserve the completed private-configuration migration and verified separate artifacts.
   Never track or package the ignored credential overrides.
5. Reconcile acceptance evidence before moving to CI/CD. CI is separately authorized; no deployment is authorized.

## Future deployment design — not provisioned

```text
Browser -> CloudFront
             |-> private S3: React static output
             |-> API / OAuth routes -> HTTPS Caddy on a separately configured VPS service
                                        |-> Spring Boot under systemd
                                        |-> dedicated MySQL on loopback
```

This is a proposed architecture, not an existing environment or permission to provision one.
Confirm domain, staging/production resources, service account, ports, OAuth callbacks and access
before external changes. Use distinct services, databases, paths, buckets/distributions and
credentials from SNPVars. Frontend/backend artifacts remain separate despite shared source.

Accepted operational features are Flyway, versioned releases, backup/restore, health/watchdog
and the shop admin pattern. Backups need consistency, retention, off-server/encryption choices
and restore tests. Code rollback does not undo schema migrations; design compatibility/recovery.

## Remaining decisions and exclusions

Open for the appropriate later phase: exact hosting names/resources, staging design, deployment
access, GitHub workflow/protection capabilities, backup frequency/retention/off-server location,
monitoring and recovery objectives. Repository name/visibility, stack, currency, cart persistence
and cancellation rules are already decided above.

No password registration/reset, real payment collection, support mailboxes, PDF/TSV exports,
visitor tracking, genetics, AI interpretation, queues, microservices or separate public-demo
mode. No Docker/Kubernetes by default. Old repositories remain references; SNPVars is read-only.
