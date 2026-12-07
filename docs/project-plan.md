# Application and delivery plan

Reviewed 4 December 2026. [Current status](implementation-status.md) owns implementation
and evidence; [DevOps plan](devops-plan.md) owns training phases; [changelog](changelog.md)
preserves decisions. Plans authorize no external action.

## Goals and accepted architecture

North Trade modernizes the original NZ shop and demonstrates practical DevOps with one
Spring backend, static React frontend and independent MySQL per environment. Preserve the
recognizable design and transactional shopping behavior; do not scaffold again.

| Area | Decision |
| --- | --- |
| Source | Private ZininCode/north-webshop; main active, feature/docker retained |
| Backend | Java 21 / Spring Boot 4.2.0 / Gradle; executable JAR, .properties configuration |
| Frontend | React/TypeScript/Vite with React Router, Node 22; Vitest, ESLint, Prettier; static assets, clean paths/SPA fallback |
| Data | MySQL 8.0, Spring Data JPA, Flyway; Hibernate validates, never ddl-auto=update |
| Auth | Google-only OIDC, backend sessions/CSRF, customer/admin ownership boundaries |
| Delivery | Separate native/AWS artifacts and Docker/Kubernetes GHCR images; manually triggered deployment |

## Completed implementation

Catalogue/search/categories/pagination, synthetic seed, Google accounts/profiles, browser
cart, transactional checkout/history/cancellation, product/category/stock/order administration
and DB-aware health are implemented. UI uses a Google sign-in dialog, modal product editing
and dedicated admin pages. Current source includes footer “NORTH TRADE · Edition 2”.

Automated tests cover money/snapshots, atomicity/stock races, duplicate checkout, ownership,
admin authorization, CSRF and stale stock. Broad runtime/Google reports exist; full browser
scenario acceptance is tracked separately in [verification checklist](app-verification.md).

## Shop invariants

- Google issuer/subject identifies customers; new accounts are customers. Admin bootstrap needs
  one explicitly identified account, never an inferred email role or automatic promotion.
- Browser supplies IDs/quantities/delivery details, never authoritative prices, totals or roles.
  BigDecimal/DECIMAL NZD, immutable snapshots, atomic sorted stock locks and customer-scoped
  request-key uniqueness protect checkout. Cancellation restores stock once.
- PLACED may become SHIPPED/CANCELLED; referenced products/categories cannot be deleted.
  Stock edits reject stale expectedStock. Cart is origin-local, up to 50 products, quantities 1–99.
- Flyway seed preserves accounts/orders/existing stock; tests own disposable databases.
  Profiles and private configuration must target the intended environment.

## Completed delivery tracks

| Track | Implementation / verified scope | Canonical guide |
| --- | --- | --- |
| Native/AWS | CI artifact pair, restricted SFTP/systemd, S3/CloudFront; real trial/previous-pair rollback and legacy retirement Steps 1–7 passed | [Native](native-deployment.md) |
| Docker | Local/remote Compose, private independent MySQL volumes, OAuth/HTTPS; restricted WSL launcher delivery and MySQL preservation passed | [Docker CD](docker-cd.md) |
| Kubernetes | Single-node kubeadm, ConfigMaps/Secrets/Services, MySQL static PV; three frontend replicas, self-healing, rolling updates, image deployment/rollback/redeployment passed | [Kubernetes](kubernetes.md) |
| GitHub Actions/GHCR | One CI workflow: test/build artifacts, then full-SHA linux/amd64 image publishing on main; no deployment job | [CI](ci.md), [publishing](docker-publishing.md) |

Last reported runtimes are native 783546a, Docker 24e961b and Kubernetes bf34334e.
Training is complete. Native/Docker/Kubernetes are independent environments, not migrations
of one shared database. Routine commands preserve runtime configuration and data.

## Remaining acceptance and deferred work

- Complete unchecked shopping/admin/session/mobile/accessibility browser scenarios.
- Validate Docker rollback and DB/reboot/recovery drills; backup automation/retention/off-server
  copies and monitoring/alerting remain outside completed training.
- Reassess historical dependency advisories; no security fix is implied by passing CI.
- Clarify inventory restore/stock-100 target before changing data.
- Plan the MySQL 8.0 → 8.4 LTS upgrade (8.0 support ended April 2026) with backups per environment.
- Native Actions CD/AWS OIDC, unattended CD and other platforms remain deferred decisions.

Use the accepted routes for future approved releases; do not expand the retired native
framework. [Complexity audit and freeze](devops-plan.md#native-deployment-complexity-audit-and-freeze)
remain binding. No payment gateway, passwords/reset, support mailboxes, exports, visitor
tracking, genetics/AI functions, queues or microservices are planned. Broader production
readiness is not established by completing deployment training.
