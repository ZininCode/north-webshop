# Session handoff — 2 December 2026

## Latest local frontend

The current UI source has smaller responsive page titles, lighter buttons and aligned profile/
product actions. Header/account/cart/protected-page sign-in opens a Google-only native dialog;
desktop uses a centered provider window plus bounded session polling, mobile/Safari use same-tab
OAuth and blocked popups offer a fallback. Backend auth/session/CSRF are unchanged.

Product Edit opens a populated centered modal, focuses Name and preserves expected-stock checking.
Save closes on success; errors remain inside. Cancel/Escape/backdrop discard while idle, busy saves
block dismissal, focus returns to Edit. The earlier off-screen/scroll editor is superseded.

Administration is separated into linked pages:

| Path | Purpose |
| --- | --- |
| /admin | Product/stock list with aligned Edit/Delete and modal editing |
| /admin/products/new | Add product; page-local draft and clear action; existing category required |
| /admin/categories | Category add/rename/delete |
| /admin/orders, /admin/orders/:id | Orders/details; ship/cancel placed orders, no order-content editing |

Add/category forms are no longer on the product-list page. Shared navigation supports return links;
API/OAuth URLs remain browser-owned. Latest implementation check: **31 frontend tests and TypeScript/
Vite build passed**. No tests/builds were rerun in this documentation task. Native-dialog interaction,
real Google, direct-refresh/mobile and CRUD acceptance remain manual. UI changes are uncommitted,
local-only and need a new successful CI artifact before any approved staging publication.

## Staging and prepared repairs

Operator confirms working app/OAuth/catalogue/admin staging, both restricted identities' live
permitted/forbidden checks, repaired helper-directory permissions and service boot enablement.
The first unified operation 945c70e2a01e461aa968d500dac2675f completed: backend already current,
readiness passed, frontend/invalidation/27 public checks passed; diagnostic confirmed completed
record, no active reservation and correct pointers. Do not retry/replay/abandon/roll back that run.
This did not exercise a genuinely new backend or paired rollback.

Logging stdout-to-stderr fix and guarded root:root0711 identity-parent repair are prepared; operator
execution has not been reported. Helpers-only update retains a protected backup and preserves
accounts/keys/policies/credentials/services/directory modes. The separate repair changes only the
shared parent after strict ownership/contents/no-symlink/no-active-operation checks. Keep individual
empty 0755 homes unchanged. See [commands](unified-staging-deployment.md#targeted-logging-and-home-parent-repair).

## Outstanding requests and next goals

- Restore deleted products/set each stock to 100: target local versus staging is unconfirmed. No
  inventory/data changes were made by the agent. Do not infer the target or reset/reseed a DB.
- Browser-check the local UI against [acceptance](app-verification.md).
- Confirm prepared repair results. Live config-only/optional env, concurrency/interruption, genuine
  upgrade/paired rollback and reboot/restore exercises are still unconfirmed.
- Review uncommitted frontend/operational work; commit/push only when requested. Existing CI only
  has app backend/frontend jobs; operational tests need hosted integration.
- Phase 6 workflow_dispatch CD with restricted SSH/AWS OIDC is not implemented. Follow the
  [agreed plan](devops-plan.md); remote execution and automatic main delivery need separate approval.

## Evidence and boundaries

Historical operational suite:204 pass/1 optional SQL skip; follow-up14 pass overlaps earlier4 completion/
2 helper-only reports. Do not sum runs or claim fresh tests. Latest frontend31 pass/build result is
separate. User-reported staging observations are not new agent remote/browser checks.

Git HEAD 2b6783b5761420cd810bc0103a3209fc15ada3f8 on main; large pending worktree must be preserved.
No deployment, rebuild of CI artifacts, backend source/config/DB change, commit or push occurred in
this docs task. Private Google imports, staging.env, downloads/temp/caches remain ignored. No
credential contents belong in output. Management key uses ssh-agent; CI key is separate/plain;
host pinning and root-owned helpers remain. SNPVars stays read-only.

Keep Java21/Spring .properties/Gradle and React/TypeScript/Vite; do not scaffold again. MySQL tests
must use isolated disposable synthetic fixtures, never active shop data. Preserve existing durable
reservations/Flyway/config rollback guards; no silent expiry or automatic database restore. Full
source/evidence is in [current status](implementation-status.md); chronology is in [changelog](changelog.md).
