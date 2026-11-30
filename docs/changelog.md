# Change history

Dated summaries of meaningful changes. This is not a release/deployment record.
For what exists now and its verification limits, read [current implementation status](implementation-status.md).
Entries record implementation history, including initial source commit `ba7c9c1`.
No formal release or external deployment has been performed.

## 2026-11-30

- Added anonymous GET `/api/health` with Spring readiness and actual MySQL validation, exact
  UP/200 or DOWN/503 JSON, no-store responses and unchanged security for other methods/routes.
  Chose a custom controller/service over Actuator; one worker, no queue and a two-second response
  wait bound database probes, with best-effort cancellation. Added failure/deadline/privacy/security
  tests and a real disposable MySQL endpoint check. Backend `test localIntegrationTest bootJar`
  passed: 32 unit/API and 16 MySQL tests; JAR rebuilt. Frontend 21 tests and build passed.
- Recorded the user's green first CI run and supplied staging infrastructure as user-reported
  evidence. No remote access, deployment, CD workflow or infrastructure/credential changes.
  Dependency findings remain deferred and unresolved.

## 2026-11-29

- Added authorized GitHub Actions CI for main pushes, pull requests targeting main and manual runs.
  Separate jobs run backend unit/API and temporary MySQL tests, frontend tests and both builds;
  reports and commit-labelled build artifacts include checksums and seven-day retention.
  Workflow has read-only repository permissions and no deployment credentials/actions.
  Local verification: actionlint 1.7.12 passed; clean npm install, 21 frontend tests/build passed;
  15 MySQL tests reran, 19 unit/API results were reused by Gradle, backend JAR rebuilt.
  Fresh npm audit reported 8 vulnerable packages (2 low, 1 moderate, 5 high), unresolved.
  Hosted CI result not yet observed. User reported local testing without scenario-level results.

- Replaced hashbang navigation with clean browser history paths, including catalogue filters,
  cart/order/admin links and Google return URLs. Old hash bookmarks convert to clean paths.
  The earlier claim that the original app required hashbang URLs was not verified.
  Validation: 21 frontend tests, TypeScript/Vite build and 19 backend unit/API tests passed.
  Browser checks remain pending; MySQL integration tests were not rerun for routing changes.

- Recorded the independent webshop and DevOps scope, read-only SNPVars boundary and phased plan.
- Confirmed AngularJS 1.8.x (pinned to 1.8.3) and Gradle instead of the initial Angular/Maven
  recommendations. Authorized and implemented the local catalogue milestone.
- Added Spring Boot/Gradle backend, MySQL/Flyway schema and synthetic catalogue, validated
  public APIs, decimal money and denied write/admin routes.
- Added AngularJS catalogue/detail views, search/categories, pagination, URL filters,
  loading/error/empty states and a static build/local proxy server.
- Added unit/API tests, isolated MySQL integration checks and separate frontend/backend builds.
  Recorded passing results: ten backend tests and eight frontend behaviour tests.
- Resolved local dependency installation through the user's terminal. User reported successful
  backend startup and local browser operation after setting up the separate webshop database.
- Reviewed the supplied AngularJS audit warning and selected advisories. User retained AngularJS;
  vulnerabilities remain unresolved and public-deployment suitability has not been established.
- Established North Trade branding: separate serif wordmark and adapted cart/bag emblem,
  grey top bar, realistic synthetic product images and `24.90:-` price display.
- Refined the compact catalogue controls, white content areas, borderless rows, light-grey image
  areas and light Search button. Frontend builds passed after the changes; browser verification
  was not performed by the agent.
- Established documentation policy: current implementation snapshot, separate dated change
  history, evidence-labelled verification and updates after meaningful changes.

At the initial catalogue stage, no pushes, external deployments or SNPVars modifications were performed.

### React migration

- User explicitly replaced the AngularJS framework decision with React.
- Ported catalogue, product details, filters, pagination, request/retry/error states and
  exact decimal display to React 19.2.6 with TypeScript 5.9.3 and Vite 7.3.3.
- Preserved North Trade styling, assets, backend endpoints and existing `#!/` links.
  Moved static assets to `frontend/public/assets/` without changing served `/assets/` URLs.
- Removed AngularJS packages, templates, runtime and custom development-server/build tools.
  Vite now provides hot reload, separate static production output and the local API proxy.
- Replaced the Angular mock harness with 16 model/API and real React markup-rendering tests.
  Tests, strict TypeScript checks and production build passed. Browser/DOM interaction checks
  and a fresh online dependency audit remain pending. Clean offline install with scripts disabled
  passed; normal install and Vite listening hit documented sandbox restrictions.
- Updated current status, setup instructions and agent rules. Backend source/database unchanged.

### Restart and permissions handoff

- User selected “Ask for approval” in the Codex permissions menu. Updated session instructions
  now permit requesting broader execution for specific blocked commands; workspace and reference
  boundaries remain unchanged. No previously blocked check was retried after that change.
- Updated startup guidance, current status and a standalone session handoff for the restart.
  Recorded pending React browser verification and online audit without claiming they passed.
- Documentation-only update; application tests/builds were not rerun and host settings, services
  and reference-project files were not changed by this documentation task.

### Accounts, shopping and administration

- User reported successful local React catalogue operation in Chrome and creation of private
  `ZininCode/north-webshop`; explicitly requested no work on that repository yet. No Git/remote
  changes were made.
- User authorized Google accounts, persistent cart, checkout/orders, customer history, admin
  management and app verification. Added opt-in Google OIDC configuration, verified-email
  issuer/subject accounts, sessions/CSRF/logout, profiles, ownership and database roles.
- Added V2 customer/order/line schema, exact server totals and snapshots, sorted stock locks,
  transactional order creation, customer-scoped retry protection and explicit order transitions.
- Added cart/account/history/admin React screens, browser cart persistence, integer-cent display
  totals, protected requests, product/category/stock/order management and stale-stock conflicts.
- Added five unit/API tests and ten MySQL integration tests, plus four frontend tests. Frontend
  20-test suite and strict TypeScript/Vite build passed. All Java main/test sources compiled with
  cached libraries; a supplementary JUnit launcher passed 11 unit/API tests. Cached OAuth libs
  differ from the BOM, so this is not a verified Gradle build/dependency graph.
- Normal Gradle tests/build and MySQL tests could not start because of sandbox cache/network
  initialization limits; escalation was rejected by current policy. No V2 migration or new
  database/concurrency test was executed. Existing JAR/MySQL reports predate this work.
- Documented Google callback/private setup, explicit admin bootstrap, cart/cancellation rules,
  API behavior, verification checklist, pending live OAuth/browser/MySQL checks and fresh audit.
  No CI, deployment, payment collection, credential provisioning or SNPVars change occurred.

### Clothing catalogue

- Added eight synthetic fashion products: sage cotton T-shirt, off-white linen shirt, oatmeal
  ribbed jumper, charcoal zip hoodie, sand wide-leg trousers, mid-blue straight jeans, terracotta
  wrap midi dress and indigo denim jacket.
- Added Tops, Knitwear, Bottoms, Dresses and Outerwear categories. A fresh local/test seed has
  14 products and 8 categories; insert-only behaviour preserves existing rows and stock edits.
- Generated eight separate realistic product photographs with the built-in image tool and bundled
  them under `frontend/public/assets/product-photos/`. No external/reference imagery was copied.
- Updated setup/status and catalogue integration expectations. Active database was not changed;
  backend restart with the local profile applies the repeatable seed. Frontend 20 tests and
  TypeScript/Vite build passed; all eight packaged PNGs validated and were visually inspected.
  Updated catalogue integration test compiled using cached libraries, but MySQL/browser checks
  remain pending under the recorded Gradle environment blocker.

### Approved backend verification

- User selected **1. Ask for approval** again; the effective session policy permitted escalation
  and the user approved the exact backend test/build command.
- Ran `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon` in
  `backend/` outside the sandbox. Gradle reported BUILD SUCCESSFUL: 11 unit/API tests and
  15 MySQL integration tests, zero failures/errors/skips, verified from the JUnit XML reports.
- Verified the executable JAR exists and packages OAuth client/core/JOSE 6.5.11, matching the BOM.
  No disposable MySQL temporary directories remained. No active shop/reference database or
  running server was changed.
- Reconciled status, handoff, startup guidance and verification checklist. Earlier environment
  blockers and mixed-library fallback checks are superseded by this successful normal run.
  Live Google/browser verification and the fresh dependency audit remain pending; no GitHub,
  infrastructure or deployment action occurred.

### Properties configuration

- At the user's request, converted shared, local and Google Spring Boot configuration from YAML
  to `application.properties`, `application-local.properties` and `application-google.properties`.
  Removed the YAML counterparts; environment placeholders, defaults and profiles are preserved.
- Re-ran `SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest bootJar --no-daemon` with
  approved execution: 11 unit/API and 15 disposable MySQL tests passed, zero failures/errors/skips;
  Gradle reported BUILD SUCCESSFUL. Inspected the JAR: only the three properties configuration
  files are packaged, with no stale YAML copies. Frontend source unchanged; frontend checks not rerun.
- Updated configuration/setup/status documentation. No credentials, active database, running
  service, reference project, GitHub or deployment configuration was changed.

### Google login return destination

- User reported that the site loaded on port 3000 but login failed after Google account selection,
  landing on port 8090 with `login=failed`. Fixed the application's relative redirect destinations:
  success/failure now return to the explicit frontend URL (default port 3000, configurable by
  `WEBSHOP_FRONTEND_URL`), independent of the development proxy's backend Host header.
- Added allowlisted OAuth failure-code logging/display; provider messages, credentials, tokens
  and unknown error strings are not exposed. The live login failure cause is not yet established.
- Added four regression tests. Approved Gradle `test localIntegrationTest` passed 15 unit/API and
  15 MySQL tests with zero failures/errors/skips; frontend 20 tests and production build passed.
- User-entered local credential literals were preserved and never displayed. No backend JAR was
  built during this fix to avoid packaging those values. User must restart IntelliJ's backend and
  retry the real login. No active database, reference project, GitHub or deployment was changed.

### Token-exchange failure diagnostics

- User's next live Google attempt returned `invalid_token_response`. Checked configuration
  structure/format only, without displaying or changing credential values; no obvious formatting
  issues found. Actual credential validity and the login failure cause remain unconfirmed.
- Refined error classification to expose only allowlisted nested OAuth errors and generic
  DNS/TLS/timeout/connection categories. Raw exceptions/provider bodies and unknown strings
  remain private. Added four regression tests for wrapped provider codes, transport failures
  and redaction.
- Approved `SPRING_PROFILES_ACTIVE= ./gradlew test --no-daemon` passed 19 unit/API tests with
  zero failures/errors/skips. No JAR built; database/frontend code unchanged, their previous
  test results not rerun. User must restart backend and retry to obtain the safe refined code.

### Google credential rejection diagnosis

- User retried and still received generic `invalid_token_response`. Confirmed token endpoint
  HTTPS reachability without credentials, then performed two explicitly approved synthetic-code
  probes with the configured pair against Google's official token endpoint (Basic and form-based
  client authentication). Both returned HTTP 401 / `invalid_client`.
- Reported only status and safe error category. Credential values and raw response descriptions
  were never displayed or recorded; local configuration was read without mutation. No Google
  Cloud configuration, real user session, shop database or source code changed. Tests not rerun.
- Next step is user correction of the intended North Trade web client's ID/matching active secret,
  backend restart and a fresh real login. No successful Google login is claimed.

### Google sign-in confirmed by user

- User replaced the Google client secret and reported successful local sign-in. Marked the
  earlier credential rejection resolved, distinguishing user-reported browser evidence from
  agent-run automated tests and pending session/cart/checkout/admin browser checks.
- Documentation-only record update; no credentials displayed, no source/configuration changed,
  no tests rerun, and no GitHub/deployment/reference-project action performed.

### Documentation, plans and instructions reconciliation

- At the user's request, reconciled README, implementation status, application/DevOps plans,
  handoff/startup guide, agent instructions, workflow setup and verification checklist with source
  and existing reports. Consolidated current status instead of retaining resolved problems as blockers.
- Replaced superseded Angular/Maven planning guidance with confirmed React/TypeScript/Vite,
  Java 21/Spring Boot/Gradle and shared/local/google properties configuration. Marked implemented
  milestones separately from remaining browser/release acceptance and future CI/CD phases.
- Recorded current evidence accurately: 19 unit/API tests, preceding 15 MySQL tests, 20 frontend
  tests/build; Google login user-confirmed after secret replacement. Kept JAR age, pending clean
  install/audit, local credential migration and unverified browser/admin flows explicit.
- Preserved private repository no-action instruction, reference-project read-only boundaries,
  command-specific approval guidance, and the ban on packaging credential literals. No source,
  credential, run configuration, database, server, GitHub or deployment changes were made.
- Documentation-only validation: local links/anchors, formatting and cross-document consistency
  checked. Existing test XML inspected; application tests/builds not rerun.

### First Git commit preparation

- User explicitly requested commit/push to private `ZininCode/north-webshop`, superseding the
  earlier repository hold. Initialized local main and SSH origin; remote was empty. CI/deployment
  remain outside the request.
- Preserved working Google credentials in ignored `backend/.private/google.properties` (mode 600,
  private directory mode 700), restored shared placeholders and optional imports outside packaged
  resources. Spring config loading passed from both backend and project-root launch directories.
- Reran 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds: all passed. Fresh JAR
  contains login fixes and no preserved credential values/private overrides. Temporary MySQL
  directories cleaned up.
- Expanded ignores for private runtime/IDE/agent files/screenshots. Staged-content scan checked
  configured credential bytes, secret patterns, excluded paths and oversized files; none found.
  Source/docs/assets and the necessary Gradle wrapper are selected; build outputs, dependencies
  and local tools are excluded. Git commit/push outcomes are recorded separately after execution.

### First source push completed

- Created initial commit `ba7c9c1` (86 source/documentation/asset files) and successfully ran
  `git push -u origin main` to `ZininCode/north-webshop`. Local main tracks origin/main.
- Exact staged-content checks passed before commit: no configured credential bytes, known
  secret patterns, private/generated paths or files over 50 MiB. Largest file was 3.20 MiB.
  The credential override and tools/dependencies/builds/IDE/screenshots remain ignored locally.
- Recorded the completed push in status/handoff/instructions. No CI, deployment or reference
  mutation occurred. No application checks rerun for this follow-up documentation record.

### Clean URL commit review

- User requested a follow-up commit/push to `ZininCode/north-webshop` main. Review caught and
  corrected a duplicate slash in the Google account return URL and its expected test values.
  Reran `./gradlew test --no-daemon`: 19 unit/API tests passed after correction.

### Clean URL documentation reconciliation

- Updated setup/account guidance, current status, handoff/startup instructions, plans and browser
  checklist for clean paths, backend restart, unchanged OAuth callback and future static fallback.
- Recorded 21 frontend and 19 backend tests as prior routing-task results, with MySQL and JAR
  checks retained as first-commit evidence. The JAR predates routing changes; browser checks remain pending.
- Documentation-only follow-up: checked local Markdown links and formatting; no application tests
  rerun, commit/push, server restart or deployment performed.

### Explicit administrator grant

- User explicitly requested ADMIN for their identified Google account. Agent verified project
  process/database scope, expected migration and exactly one matching identity, then updated
  only that row by ID/issuer/subject in a transaction and verified ADMIN before commit.
- No credential/private account values recorded. No unrelated account, inventory/order data,
  reference service, source configuration or GitHub change. Admin browser walkthrough remains
  pending; application tests were not rerun for this runtime-only role change.

## Asset generation record

Built-in image generation/editing was used; no CLI/API fallback was used.

Emblem edit prompts: replace only the lower-left DNA with a blue cart; replace the upper-right
human with a bag; remove that bag's circle/square; refine the bag into a compact mostly blue
body with two cream slits and an open handle. Each edit requested preservation of the remaining
emblem and transparency. Exact pixel-identical preservation by generative editing is not claimed.
Saved PNG and SVG transport wrapper: `frontend/public/assets/shop-emblem.{png,svg}`
(moved from `frontend/src/assets/` during the React migration).
The reference project's source image was read-only throughout.

Product prompt set: realistic ecommerce studio photography, fully visible centered product,
white background, soft light and subtle contact shadow, no illustration/cartoon styling,
text, logos, people or props. Subjects: navy ceramic mug; ochre 18-litre daypack; natural cotton
canvas tote; matte green insulated steel bottle; fern-green linen cushion cover on a photography
insert; exactly three navy/green/kraft stitched pocket notebooks.
Saved PNGs: `frontend/public/assets/product-photos/{mug,daypack,tote,bottle,cushion,notebooks}.png`
(moved from `frontend/src/assets/` during the React migration).
Existing product SVG URLs embed those photos to avoid database image-path changes.

### Clothing photo prompt set

Built-in image generation, one call per product; no CLI/API fallback. Shared prompt:

> Use case: product-mockup. Asset type: individual fashion ecommerce product photograph for
> North Trade. Subject: [garment below]. Photorealistic professional studio product photography,
> realistic fabric weave, seams and natural folds, accurate construction. One garment only,
> entirely visible and centered with generous white margins on all sides, front view, neatly
> arranged as a ghost-mannequin garment or flat lay, no person, no visible mannequin or hanger.
> Pure white seamless background, soft diffuse studio lighting and subtle natural shadow.
> Square composition. No text, labels with readable text, logos, branding, props, collage,
> frame, illustration or cartoon.

Subject/filename pairs (all saved beneath `frontend/public/assets/product-photos/`):

- `cotton-tee.png`: one sage-green short-sleeve crew-neck cotton T-shirt.
- `linen-shirt.png`: one off-white long-sleeve linen button-front shirt.
- `ribbed-jumper.png`: one oatmeal ribbed crew-neck knitted jumper.
- `zip-hoodie.png`: one charcoal-grey zip-front cotton hoodie.
- `wide-leg-trousers.png`: one pair of sand-beige high-waisted wide-leg tailored trousers.
- `straight-jeans.png`: one pair of mid-blue straight-leg denim jeans.
- `midi-dress.png`: one terracotta short-sleeve wrap midi dress.
- `denim-jacket.png`: one dark-indigo denim trucker jacket.
