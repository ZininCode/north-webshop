# Accounts, cart and orders

Reviewed 4 December 2026 against current source. Deployment versions differ by environment;
see [current status](implementation-status.md). No runtime operation in this documentation audit.

## Current account and administration interface

| Page | Current behavior |
| --- | --- |
| /account | Profile and sign-out actions share the same left alignment; signed-out users can open Google sign-in |
| /cart and protected pages | Sign-in prompts open the shared Google dialog |
| /admin | Product/stock list with aligned Edit/Delete columns; no embedded Add/category forms |
| /admin/products/new | Dedicated product creation form; requires an existing category |
| /admin/categories | Category creation/rename/delete forms |
| /admin/orders and /admin/orders/:id | Admin order list/details and permitted status changes |

Shared admin links connect the four administration pages. Client navigation recognizes the new
paths without intercepting API/OAuth URLs. Existing role checks and backend authorization remain.

Product Edit opens a centered native dialog prefilled with the selected values. Name receives focus;
Save closes only after success, while errors remain visible inside. Cancel, Escape and backdrop
close discard unsaved changes while idle; fields/actions/dismissal are blocked during a save. Focus
returns to the Edit trigger. The old distant/scroll-to-form editor is superseded. Shared Add/Edit
fields retain validation and expectedStock concurrency checks. Add product lives on its own page;
its draft is page-local, not persisted across navigation. No order-content editing is implemented.

Google-only sign-in opens a native account dialog styled after the read-only SNPVars reference.
Desktop opens a centered provider window; same-origin session polling refreshes the parent after
login, with cancellation and timeout. Mobile/Safari use same-tab OAuth; blocked desktop popups offer
an explicit fallback. Existing OAuth callback, backend session and CSRF behavior are unchanged.
No email/password flows, reference data or reference-project changes were introduced.

Recorded bf34334e validation: 31 frontend tests and TypeScript/Vite build passed; the restructured
frontend on branch `refactor/frontend-structure` passes 41 Vitest tests. They cover money, cart,
API client, pages and simulated popup sign-in, not real native-dialog interaction or live Google
authentication. The operator separately confirms deployed Google login, including
Kubernetes bf34334e. See [remaining scenario acceptance](app-verification.md).

Implemented locally on 29 November 2026. See [current status](implementation-status.md) for
verification limits. This is demonstration checkout: no real payments, tax calculation,
shipping charges or shipping-provider integration.

## Google configuration

**Recorded result:** local Google sign-in was confirmed on 29 November 2026; native, Docker
and Kubernetes login were subsequently operator-confirmed. The earlier `invalid_client` issue is resolved; do not recreate the
client or repeat probes just because historical diagnostics mention it. Session/cart/logout and
the full shopping/admin browser walkthrough remain unchecked.

Shared settings live in `backend/src/main/resources/application-google.properties` with environment
placeholders and optional private imports. The user's working credentials are preserved in ignored
`backend/.private/google.properties`, outside packaged resources. Imports support backend/ and
project-root launch directories. This file is not committed; fresh clones require private settings.

For a fresh setup, create a dedicated Google OAuth web client for North Trade, separate from
reference-project credentials. The configured local redirect URI must match exactly:

```text
http://127.0.0.1:3000/login/oauth2/code/google
```

Environment-only setup uses `WEBSHOP_GOOGLE_CLIENT_ID` and `WEBSHOP_GOOGLE_CLIENT_SECRET`.
If the optional private file defines the Google properties directly, those overrides take precedence
and these environment placeholders are unused. Keep credentials out of frontend variables, logs and chat. For IntelliJ,
use an unshared run configuration; terminal variables and IDE variables belong to different
launching processes. Keep any private override outside tracked and packaged resources.

Enable both profiles before starting backend (or set active profiles in IntelliJ):

```sh
export SPRING_PROFILES_ACTIVE=local,google
./gradlew bootRun
```

Existing database variables from the README are still required. Vite proxies `/api`, `/oauth2`
and `/login/oauth2`. Use `http://127.0.0.1:3000` consistently, rather than switching between
localhost and 127.0.0.1. `WEBSHOP_GOOGLE_REDIRECT_URI` can override the callback for a deliberately
configured environment. Login success/failure destinations use `WEBSHOP_FRONTEND_URL`, default
`http://127.0.0.1:3000`; when changing frontend ports, update both the frontend URL and Google
callback configuration. The user created/configured the Google client; no client was provisioned
by the agent. Restart the backend after configuration/code changes. Authorized JavaScript
origins can stay empty because this is backend OAuth, without Google's browser JavaScript SDK.

Login success returns to `/account`; failure returns to `/account?login=failed&reason=<safe-code>`.
These are frontend paths. The Google callback above is unchanged by clean URL navigation, so
this routing change does not require editing the Google client configuration. Restart the backend
to load the updated return destinations; the JAR was subsequently rebuilt during CI preparation.

Without the `google` profile, public browsing and the cart work; the account page explains that
Google login is unavailable. There is no fallback password, fake login or automatic administrator.

Spring Security validates Google OIDC login. A verified email is required. Accounts are keyed
by provider issuer plus subject, with a database uniqueness constraint; email is profile data.
Login creates a customer, preserves edited display/delivery details, and refreshes provider email.
The backend owns the session, rotates its ID on authentication, and checks database roles on
private requests. Sessions expire after 30 minutes of inactivity; restarting the backend ends
in-memory sessions. The session cookie is HttpOnly and SameSite=Lax.

Staging HTTPS uses `WEBSHOP_SECURE_COOKIE=true`; the local HTTP default remains false.
Native/AWS, remote Docker and Kubernetes HTTPS/proxy/OAuth configurations are implemented
and operator-verified; they use same-origin API routing, not a separate cross-origin API.
Do not expose the local development server as production hosting.

If login returns with `login=failed`, the account page now shows an allowlisted OAuth error code.
Share only that code for diagnosis, never the secret, authorization code, token response or full
Google callback query. Token exchange failures can expose a safe underlying code such as
`invalid_client` (client authentication rejected), `invalid_grant` (authorization code rejected),
`token_tls_error`, `token_dns_error`, `token_timeout` or `token_connection_error`. These are
classifications only; raw exception/provider messages are never logged or sent to the browser. Success/failure return to the frontend, even if the proxy uses backend Host.

## Explicit administrator bootstrap

After the intended administrator has signed in once, use the **new webshop database only**
through its local administrator client. Inspect issuer and subject for that specific account,
then deliberately grant its role. Never grant administrator by a public form, Google email alone,
or a role claimed by the browser. The following is a template, not an executed command:

```sql
SELECT id, issuer, subject, display_name, role FROM customers;
UPDATE customers SET role = 'ADMIN'
WHERE issuer = 'https://accounts.google.com' AND subject = '<intended Google subject>';
```

Confirm exactly one intended row changed. Revocation sets the role back to `CUSTOMER`.
Reload the account page to refresh navigation. The backend checks the current database role even
if the UI still shows old navigation. There is no role-management endpoint or default admin seed.

## Cart and checkout rules

- The browser stores product IDs and quantities in `north-cart` local storage; it survives refresh,
  logout and Google redirects on the same browser/origin. It is not synchronized across devices.
- Maximum 50 distinct products, 1–99 units per line. Duplicate submitted product lines are rejected.
- The cart loads current catalogue prices/stock. Integer cents (`bigint`) calculate display totals.
  Prices at the moment of server checkout are authoritative; an open cart's displayed price may
  change before submission. There is no price reservation or stock reservation.
- Checkout requires Google authentication, recipient and delivery address. Delivery details are
  kept in memory while editing; saved profile details live in the backend. Browser storage does
  not store delivery addresses or Google credentials.
- All shop tables live in one dedicated database; Google customer records do not use a second
  permanent DB. Disposable integration databases are separate.
- The server calculates the NZD total from exact database prices. It creates order/line snapshots
  and deducts stock in one transaction. Any unavailable line prevents the entire order.
- Product row locks are taken in product-ID order. Administrator edits use original `expectedStock`
  to reject stale stock forms. Submitted customer IDs, totals, prices and role claims are not
  used to authorize access or calculate money.
- Checkout uses a customer-scoped UUID key and payload hash. Same-key/same-payload retries return
  the original order without a second deduction; a different payload with that key gets 409.
  Per-customer row locking serializes submissions, and a database unique constraint enforces keys.
- The frontend retains a key and SHA-256 payload digest for retries, including refresh with the
  same entered details. A failed submission retains the cart. Success clears it. Editing the cart
  starts a new submission; check order history before changing/replacing an uncertain checkout.

## Order states and administration

`PLACED -> SHIPPED` or `PLACED -> CANCELLED`. Customers can cancel their own placed orders;
administrators can ship or cancel placed orders. Cancellation restores stock in the same
transaction, once. Repeating the same terminal action is harmless. Shipped/cancelled orders
cannot move to another state. Returns/refunds and real shipping are outside this milestone.

Customers see only their own order list/details; another customer's ID returns 404.
Order lists use 25-row pages. Order lines retain original product IDs, names, unit prices,
quantities and currency; recipient/address are also snapshots. Later profile/catalogue edits
must not rewrite historical orders.

Admins can create/edit/delete products and categories, set available stock, and inspect/manage
orders. Product images refer to bundled `/assets/` paths; uploads are not implemented. A category
used by a product or product used by an order cannot be deleted. Set stock to zero to make a
historical product unavailable. Names and prices remain editable.

## API summary

Public: catalogue GET routes, `GET /api/auth/me`, `GET /api/auth/csrf`, Google OAuth routes.
`/me` returns authentication/login availability and, when signed in, the current customer.
The frontend obtains a fresh session-backed masked CSRF token before mutations, following
[Spring Security's CSRF guidance](https://docs.spring.io/spring-security/reference/servlet/exploits/csrf.html).

Authenticated:

- `PUT /api/account`: display name, recipient and address for the session's customer.
- `POST /api/orders`: request key, recipient/address and product ID/quantity lines.
- `GET /api/orders?page=0`, `GET /api/orders/{id}`, `POST /api/orders/{id}/cancel`.
- `POST /api/auth/logout`: CSRF-protected session invalidation.

Administrator database role required:

- `GET /api/admin/products?page=0`, `POST /api/admin/products`.
- `PUT /api/admin/products/{id}` (including original `expectedStock`), `DELETE` same path.
- `POST /api/admin/categories`, `PUT/DELETE /api/admin/categories/{id}`.
- `GET /api/admin/orders?page=0`, `GET /api/admin/orders/{id}`.
- `PUT /api/admin/orders/{id}/status`: `SHIPPED` or `CANCELLED`.

Validation failures return 400, unauthorized private requests/role/CSRF failures 403,
unknown/unowned records 404, stock/state/retry/constraint/concurrent-edit conflicts 409.
No API accepts a customer ID as the caller's authority.

### Staging operator helper

For an explicitly approved email/account, run `bash script/grant-staging-admin.sh --yes EMAIL`
from the local WSL project terminal. It uses strict SSH and interactive sudo and changes only
northtrade_staging. A single locked transaction resolves the exact email to one persisted Google
issuer/subject, rejects zero/ambiguous/non-Google matches and grants ADMIN only to that identity.
Existing ADMIN is a no-op. No password, subject or other account data is printed. No application
restart is needed: refresh the account page. The helper does not create accounts or change any
other role. Sign in with the intended Google account first if it does not yet exist.

The helper has five recorded offline tests and syntax/transaction checks. Its initial interactive
sudo limitation was historical; the operator subsequently confirmed the authorized staging admin
works. That report does not prove a specific later helper invocation ran. Do not repeat bootstrap
or grant a Kubernetes/Docker admin by assuming the native account applies across databases.
