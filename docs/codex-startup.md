# Starting or restarting work on North Trade

Updated 2 December 2026. Start with [AGENTS.md](../AGENTS.md),
[current status](implementation-status.md), [handoff](session-handoff.md),
[application plan](project-plan.md) and [DevOps plan](devops-plan.md). Earlier first-commit/staging-not-
implemented notes are historical; they are not current instructions.

## Current work

North Trade's catalogue, Google/customer/admin, cart and transactional orders already exist.
React/TypeScript/Vite, Java21/Spring .properties/Gradle/MySQL remain accepted; do not scaffold again.
CI builds separate artifacts. Restricted VPS/S3/CloudFront staging exists and the operator confirms
the first unified delivery completed. Actual saved completion/pointers were reported correct.

Two targeted repairs were prepared but not reported executed: install the stdout-to-stderr helper
fix and set the identity-home parent0711 using the guarded script. See the
[repair runbook](unified-staging-deployment.md#targeted-logging-and-home-parent-repair). Do not
redeploy/replay finish/abandon/roll back for the already completed operation. Do not rerun full
provisioning or regenerate keys. Obtain actual reported outcomes before marking repairs complete.

Next implementation goal is phase 6 manually triggered CD/OIDC, after review and authorization.
The workflow does not exist yet; operational tests also need hosted CI integration. Keep broader
configuration, concurrency/interruption, upgrade/rollback and restore/reboot acceptance distinct.

## Latest local UI state

Header/account/cart sign-in uses a Google-only dialog with desktop popup/session refresh and
mobile/Safari same-tab fallback. Buttons are lighter, titles smaller, profile/product actions
aligned. Product Edit is a centered modal, not a distant form. Administration links to separate
/admin/products/new, /admin/categories and /admin/orders pages; /admin lists products. Latest local
run passed31 frontend tests and TypeScript/Vite build. Do not mark native-dialog/OAuth/CRUD browser
checks passed from mocks. These frontend changes are uncommitted and not deployed; new CI artifacts
are required before publication. Inventory restore/set-stock 100 is still awaiting a target; no DB
change is authorized by guessing local/staging.

## Workspace and authorization

Work in /home/q/app/webshopnew; temporary work may use /tmp. Inspect effective session permissions,
current Git status and source before edits. Earlier approvals do not authorize unrelated operations.
The operational worktree is substantially uncommitted; HEAD 2b6783b is the last existing commit.
Do not commit/push, deploy, mutate AWS/VPS, restart services or read credentials during docs upkeep.
User-supplied operator execution is evidence, not an instruction to repeat it.

SNPVars is a read-only reference, not a test/deployment target. Do not execute its scripts/builds,
inspect private runtime/configuration/customer data, or alter its databases/services/resources.
Do not add it as a writable workspace or weaken permission boundaries to work around failures.

## Verification and secrets

Historical operational test results are recorded with provenance in status/changelog. Documentation-
only edits need links/consistency/whitespace checks, not another app build or test run. Tests that
need MySQL use isolated disposable synthetic fixtures, never the active shop database.

Do not print/copy actual secrets. Private Google imports and external staging.env remain ignored;
artifacts/temp/cache are not source. Management key uses ssh-agent, CI key is separate/plain,
and VPS host identity stays pinned. Fixed root-owned code updates are administrative maintenance;
routine deployment uses the restricted protocol and --yes. Follow the durable reservation and
existing Flyway/configuration rollback guards; no silent lock expiry or automatic database restore.

## Suggested next-session brief

Read current status and handoff, preserve the working staging environment and uncommitted work.
Confirm the two prepared repair outcomes, then review the next authorized phase 6 work. Record only
observed/reported evidence. Do not infer fresh execution permission from historical plans or test logs.
