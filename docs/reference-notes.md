# Reference inspection notes

> **Historical reference inspection, not the current implementation plan.** The current app uses
> React/TypeScript/Vite, Java 21/Spring Boot/Gradle and `.properties`. Google sign-in is user-confirmed;
> latest routing checks passed 19 unit/API and 21 frontend tests; the preceding MySQL run passed 15 tests.
> See [current status](implementation-status.md) and the reconciled [application plan](project-plan.md).
> Old Angular/Maven observations below describe the references only. No external action is authorized.

Inspected 29 November 2026 from temporary Git clones. These findings describe source inspection,
not a successful runtime test, vulnerability assessment, or production verification.

## Old backend

Repository: https://github.com/ZininCode/WebshopJava

- 32 main Java files, no backend test files in the inspected checkout.
- Java 11, Spring Boot 2.6.3, Maven, WAR, provided Tomcat.
- MySQL/JPA; multiple overlapping data starters and a manually pinned Hibernate dependency.
- `javax.persistence` annotations; modern Spring requires the appropriate Jakarta migration.
- `Controllers/`, `Services/`, `models/`, `repositories/` under `nz.webshop`.
- Product/category/customer/order entities, product-category and order-product joins.
- Products have names, descriptions, image references, prices, stock, categories.
- Orders contain customer/date/product quantities. Purchase-price snapshots are absent.
- SQL setup/seed scripts in `Sql/`; schema evolution is not implemented with Flyway.
- Configuration is in tracked application properties. Inspect variable names only where secrets
  may exist; move new app credentials to environment/protected files, never copy old values.

Concrete issues to fix:

- `CustomerServices` saves the submitted password directly and login compares it via a query.
- `GET /api/customerpw/{id}` returns a DTO with the stored password.
- Customer entity relationships can expose more data than a deliberate DTO would.
- No Spring Security dependency establishes protected customer/admin actions in this checkout.
- Client-provided customer IDs are used for order creation and customer/order lookup.
- Unrestricted `@CrossOrigin` annotations; no centralized production-origin policy.
- `OrderServices.addOneOrder` saves an order then its lines and subtracts stock without one
  service transaction, stock/quantity validation, or a concurrency strategy.
- Monetary product fields use Double; another form DTO uses Integer for price.
- Date/time is formatted into a String with SimpleDateFormat.
- `/uploadFile` and `ImageServices` name a product/image operation, but the current implementation
  accepts an image-name String and stores its reference; it does not implement binary image storage.
- Field injection, entity serialization, repeated queries, and inconsistent DTO responsibilities
  should be improved as part of the modernization.

Temporary inspection clone: `/tmp/webshop-java-inspect-20261129`. It may not survive cleanup or
machine restart. Clone the original repository into a temporary folder again if needed; do not
assume the old backend should be edited directly.

## Old frontend

Repository: https://github.com/ZininCode/WebshopAngularJS
Inspected frontend HEAD: `6a87d95`, dated 13 June 2022.

- AngularJS 1.6.x declared in `bower.json`, angular-route, UI Bootstrap, Bootstrap 3.3.7.
- Bower postinstall and lite-server; no modern Angular CLI/TypeScript build.
- Modules/controllers/services/templates for products, categories, login, registration, cart,
  profile, order history, and order details.
- `index.html` contains the navbar and `ng-view`. `style.css` and `logins.css` define the visuals.
- Search is a browser-side AngularJS filter over loaded products.
- Cart and login state are held in JavaScript service memory. Page refresh loses that state.
- Cart sends customerId and product IDs/quantities to the backend. It clears state before the
  HTTP order operation succeeds; modern behavior should preserve the cart on failure.
- Profile code calls the password-returning endpoint to populate/update customer information.
- Product images are assets under `app/productImages/`; logo/assets under `app/images/`.
- Existing UI identity: grey navbar, shop branding/logo, Home, category dropdown, search,
  checkout/account links, product image/detail rows, simple forms and tables, profile/history columns.

Temporary clone: `/tmp/webshop-frontend-inspect-20261129`. No dependency install, build, browser
render, or old-backend startup was performed. Preserve visual direction; do not claim pixel-perfect
reproduction without viewing/running the original frontend or reviewing screenshots later.

AngularJS 1.x and Angular are different frameworks. Official AngularJS support ended in 2021.
A modern Angular implementation is a port/rebuild based on old templates and behavior, not a
package-version bump.

## SNPVars as a READ-ONLY pattern reference

Path: `/home/q/app/snpvars`. Read `AGENTS.md` there when comparing. It is a separate project
with its own boundaries; none of its paths, config, production services, or working files are
writable targets for WebshopNew.

Useful source locations (verify current code instead of assuming this list is permanent):

- `backend/src/main/java/com/snpvars/security/SecurityConfig.java`: session security, CSRF, CORS,
  public/normal routes and OAuth login configuration.
- `security/GoogleOAuth2SuccessHandler.java`, `service/AuthService.java`: Google identity/account
  creation pattern. Current code finds accounts by email; the new shop should use issuer/sub.
- `service/CurrentUserService.java`: authenticated identity and database administrator checks.
- `service/AdminDashboardService.java`: admin-only service boundaries and cross-user admin views.
- `repository/UserRepository.java`: explicit row locking pattern for a different domain.
- `controller/AuthController.java`, `frontend/src/api/client.ts`: `/me`, logout and CSRF interaction.
- `backend/src/main/resources/db/migration/`: Flyway schema evolution.
- `frontend/src/components/AdminDashboard.tsx`: historical UI-pattern reference only. The new shop
  has its own React admin implementation; do not copy reference-domain logic/components wholesale.
- `script/deploy-production.sh`, `script/deploy-production-remote.sh`: builds, versioned releases,
  protected environment installation, backups, restart, health checks, frontend publication.
- `script/backup-production-user-files.sh`, `script/production-db-backup-retention.sh`: private
  archives and daily backup expiry; not a complete disaster-recovery system.
- `script/test-user-file-backup.sh`, `script/test-db-backup-retention.sh`,
  `script/test-deployment-backup-failure.sh`: useful operational test scenarios.
- `script/production-watchdog.sh`, `script/install-production-watchdog.sh`: availability checks.
- `docs/production-deployment-status.md`, `docs/deployment.md`, `docs/deletion.md`: operational
  notes and limitations. Repository implementation does not prove live installation/verification.

Do not reuse SNPVars genetics logic, AI code, support messages, PDF/TSV reporting, analytics,
analysis-specific deletion semantics, uploaded files, environment files, or credentials.
Do not execute its scripts/tests/builds for comparison; those can mutate the reference project
or production. Read code only. If a pattern must be executed, adapt an isolated synthetic fixture
inside WebshopNew first.

## Technical sources consulted

- AngularJS end of official support:
  https://blog.angular.dev/discontinued-long-term-support-for-angularjs-cc066b82e65a
- Angular release/support policy: https://angular.dev/reference/releases
- Angular/Node/TypeScript compatibility: https://angular.dev/reference/versions
- Java LTS roadmap: https://www.oracle.com/java/technologies/java-se-support-roadmap.html
- Spring Boot compatibility: https://docs.spring.io/spring-boot/system-requirements.html
- Spring Security OAuth2/OIDC: https://docs.spring.io/spring-security/reference/servlet/oauth2/
- Spring Data JPA locking: https://docs.spring.io/spring-data/jpa/reference/jpa/locking.html
- GitHub Actions Java/Gradle tutorial (conceptual reference; this shop uses Gradle):
  https://docs.github.com/en/actions/tutorials/build-and-test-code/java-with-gradle
- GitHub deployment environments:
  https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments
- AWS CodePipeline integrations/source options: https://aws.amazon.com/codepipeline/faqs/

Recheck current support and compatibility when implementation begins. Do not infer framework
versions or GitHub plan capabilities permanently from this planning snapshot.
