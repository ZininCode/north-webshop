# Application verification checklist

## Latest frontend evidence and pending browser acceptance

The latest implementation run passed **31 frontend tests and TypeScript/Vite build**. No tests or
build were rerun for this documentation update. Earlier 26/28-test results are historical subsets,
not extra tests to add to that count. Current tests use models, static React rendering and simulated
navigation/popup sessions; native-dialog interaction and real OAuth/CRUD still need a browser.
Prior operator staging sign-in success describes the deployed version, not all new local controls.

- [ ] Smaller titles and lighter buttons look correct on desktop/mobile, with readable focus/hover.
- [ ] Profile Save/Sign out align; product Edit/Delete columns remain aligned with long names.
- [ ] /admin shows products and links; Add product and Categories appear only on their own pages.
- [ ] New admin paths support direct load/refresh, Back/Forward and shared return links; ordinary
      users remain blocked from every admin route.
- [ ] Product create/clear handles existing/no categories and backend validation correctly.
- [ ] Category add/rename/delete still enforce backend constraints; order details/status actions work.
- [ ] Product Edit opens the populated modal with Name focused and keyboard focus contained.
- [ ] Save closes only on success; validation/stale-stock/network failures remain inside the dialog.
- [ ] Cancel/Escape/backdrop discard edits while idle; dismissal/repeated submit is blocked during save;
      focus returns to Edit. No scroll to the old inline form.
- [ ] Account sign-in dialog opens from header, account, cart and protected-page prompts.
- [ ] Desktop Google completion refreshes the parent and preserves cart/route; mobile/Safari use
      the same-tab callback. Blocked/cancelled/timed-out attempts have a usable fallback.
- [ ] Both dialogs fit narrow viewports and close via keyboard without leaving background controls active.

The earlier request to restore deleted products/set stock to100 awaits a local-vs-staging target;
no catalogue reseed, inventory reset or database inspection/mutation was performed by the agent.
That request is not a reason to run migrations or test against the live database.

Use only synthetic accounts/data in the new webshop database. No reference-project services,
credentials or databases. See [current results](implementation-status.md); unchecked items below
are pending, not claims of completion.

## Earlier application evidence and next checks

These are recorded results from 29 November 2026, not new runs in the documentation update:

| Scope | Historical result |
| --- | --- |
| Backend unit/API | Clean URL change: 19 passed, zero failures/errors/skips: `./gradlew test --no-daemon` from backend/ |
| MySQL integration | 15 passed, zero failures/errors/skips in the preceding `test localIntegrationTest` run; database code unchanged by subsequent diagnostics/routing edits |
| Frontend | Clean URL change: `npm test` passed 21 tests; `npm run build` passed. Model/API/server markup and simulated history checks, not browser interaction |
| Google browser login | User reported success after client secret replacement; not observed by the agent |
| Backend JAR | Rebuilt during CI preparation, including clean URL redirects; first-commit credential scan is historical evidence |

Existing MySQL checks cover schema/seed/constraints, 14-product/eight-category catalogue, exact
money/snapshots, rollback after a forced mid-write failure, stock races, retry mismatch/concurrent
same-key submission, ownership/admin boundaries, CSRF, CRUD/stale-stock edits and cancellation.
Do not equate these API/database tests with completion of the browser checklist.

For relevant source changes, use from `backend/`:

```sh
SPRING_PROFILES_ACTIVE= ./gradlew test localIntegrationTest --no-daemon
```

The test task uses synthetic OIDC and needs no real Google credentials. The integration task
owns a temporary MySQL process/database and cleans it up; requires Linux MySQL 8 `mysqld`/`mysql`
and permitted loopback/process execution. Alternative `integrationTest` targets only an explicitly
supplied disposable DB: tests migrate/seed/delete fixtures there. Never use the live shop/SNPVars DB.

Frontend checks from `frontend/`: `npm test`, `npm run build`. Clean `npm ci` and fresh `npm audit`
remain pending; record actual results/advisories. Do not rerun unrelated checks for docs-only edits.

## Release-preparation gate

- [x] Move Google credential literals to private runtime configuration and restore placeholders,
      preserving working local login. Exclude private IDE/run configuration from tracking/artifacts.
- [ ] Complete normal clean frontend install and fresh dependency audit; assess findings.
- [x] After cleanup, run relevant checks and `bootJar` to produce a fresh safe backend artifact.
- [x] Verify JAR credential content and exclude private/build outputs from the first Git commit.

`build` and `script/check-local.sh` also package a JAR; do not run them with credential literals
in bundled source configuration. First-commit preparation completed credential cleanup, both builds and artifact checks.

## Local browser walkthrough

Google login is already configured and user-confirmed. Keep the IntelliJ backend (`local,google`)
and Vite frontend running separately, and use `http://127.0.0.1:3000` consistently. No public
release is needed. Consult [account setup](accounts-and-orders.md) without printing credentials.
The checklist below tracks browser evidence only; backend checks above do not tick these items.

- [x] Basic local Google sign-in — user reported success on 29 November 2026 after replacing
      the client secret; not observed by the agent.
- [ ] Verify clean paths for home, products, cart, account, orders and admin, including direct
      loads, refresh, Back/Forward, opening links in another tab and catalogue query filters.
- [ ] Open an old `#!/` or `#/` bookmark; confirm conversion to the corresponding clean path.
- [ ] Restart backend and verify Google success returns to `/account`; verify safe failure-code
      display at `/account?login=failed&reason=access_denied` without triggering credential probes.
- [ ] Browse catalogue, search/filter/page, open a product, inspect console/network errors.
- [ ] Add two different products, change quantities/remove, check exact totals, reload the page.
- [ ] Start Google login, return to account, verify the cart survived. Reload to restore session.
- [ ] Save name/recipient/address, sign out and back in, confirm saved profile values.
- [ ] Place a synthetic order; confirm the order detail, total, snapshots and cleared cart.
- [ ] Open history and refresh; verify the order persists in MySQL.
- [ ] Lose the checkout response or retry the same request/key; confirm one order/stock deduction.
- [ ] Try a cart with insufficient stock; verify no partial order/deduction and cart retained.
- [ ] Use two separate customer sessions to buy the last unit; only one order succeeds.
- [ ] Use the second account to request the first account's order; expect 404.
- [ ] Verify a customer gets 403 on admin routes, even when navigation or role data is forged.
- [ ] Omit/change CSRF on a mutation; expect 403 and no change.
- [ ] Cancel a placed order, repeat the request and verify stock restored once.
- [x] Explicit administrator bootstrap — user identified the intended account; agent granted and
      verified ADMIN for exactly one Google identity in the webshop DB. No UI verification implied.
- [ ] As that admin, add/edit/delete an unused category/product and change stock; confirm the
      public catalogue reflects changes.
- [ ] Load an admin product form, then buy that product elsewhere; saving the stale form should
      conflict and require reload, preserving the checkout deduction.
- [ ] Mark a placed order shipped; verify customer/admin cancellation is refused afterward.
- [ ] Edit product price/name and profile address; verify older orders retain their snapshots.
- [ ] Attempt deletion of referenced category/product; expect a useful conflict.
- [ ] Sign out; verify private API access fails and the old session is invalidated.
- [ ] Check keyboard operation, labels, desktop/mobile layouts and navigation for all new screens.

The user's earlier Chrome confirmation covered the pre-account React catalogue only.
The user later confirmed successful Google sign-in after replacing the secret. Other new browser
interactions remain pending, including cart preservation, session persistence and logout. A mocked OIDC test is
not a real Google round trip; a compilation/build is not a passing database test.
