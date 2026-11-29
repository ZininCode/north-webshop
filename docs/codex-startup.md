# Starting or restarting Codex for WebshopNew

Latest: CI workflow creation and push are explicitly authorized. See [CI](ci.md) and
[current status](implementation-status.md) for local validation and unresolved dependency advisories.
Hosted CI result has not yet been observed. User reports local testing; exact scenarios unspecified.
The backend JAR has now been rebuilt during CI preparation. No deployment is authorized.

> **First-commit update, 29 November 2026:** the user now authorizes Git commit/push to private
> `ZininCode/north-webshop`; the earlier hold on repository work is superseded. Local `main` has
> SSH origin configured. Google credentials moved to ignored `backend/.private/google.properties`,
> shared placeholders/imports restored, both launch directories verified. Fresh run passed
> 19 unit/API + 15 MySQL tests, 20 frontend tests and both builds; JAR credential scan passed.
> Superseded for CI: the user subsequently authorized the CI workflow and push. Deployment remains
> unauthorized and unimplemented. See current status for verification and dependency findings.


Current app: **North Trade**, React/TypeScript/Vite and Java 21/Spring Boot/Gradle/MySQL.
Read [AGENTS.md](../AGENTS.md), [session handoff](session-handoff.md),
[current status](implementation-status.md) and [plans](project-plan.md) before continuing.
The catalogue/accounts/cart/orders/admin implementation exists; do not scaffold it again.

## Workspace and effective permissions

Start from `/home/q/app/webshopnew`, not its parent. For a terminal-launched session:

```bash
codex -C /home/q/app/webshopnew --sandbox workspace-write --ask-for-approval on-request
```

The user most recently selected **1. Ask for approval**. Command-specific approved backend tests
ran successfully outside the sandbox. Ordinary commands remain restricted; inspect actual session
policy after each restart. Earlier read-only-cache/wildcard-IP and disabled-approval failures are
historical, not a current blanket blocker or permission to bypass the sandbox.

Writable roots are WebshopNew and `/tmp`. For authorized work blocked by filesystem/network/
loopback restrictions, use the command tool's specific approval flow when the effective policy
permits it. No Full Access, additional SNPVars writable root or global permission changes are
needed for comparisons. An approved command is scoped to its task, not unrelated host operations.

## Current app state

Navigation uses clean browser history paths. Old hash bookmarks convert automatically. Restart
backend for `/account` Google return URLs; the JAR was subsequently rebuilt during CI preparation. Static hosting
will need an index.html fallback for frontend paths, preserving API/OAuth routes. Browser checks
remain pending; routing source/docs are included in the user-requested follow-up commit.

- Latest unit/API result: 19 passing tests. Prior MySQL result: 15 passing tests. Frontend:
  21 passing tests and production build after clean URL navigation. These were separate runs; see status for evidence.
- User confirmed Google login works after secret replacement. No need to repeat credential
  probes. Session/cart/checkout/admin browser verification and fresh install/audit remain.
- Spring uses shared/local/google `.properties` files. The user's Google file currently contains
  private imports: preserved credentials are in ignored `backend/.private/google.properties`.
  Do not print, track or package that file. Shared placeholders and a fresh safe JAR are verified.
- IntelliJ can run the backend with `local,google` profiles and database environment variables;
  Vite frontend runs separately. See [README](../README.md) and [account setup](accounts-and-orders.md).

## Repository and reference boundaries

The user now authorized Git commit/push to private `ZininCode/north-webshop`. Local `main` is
initialized and SSH origin configured. CI workflow creation and push are now authorized; deployment remains outside the request.

`/home/q/app/snpvars` is read-only reference material. Read only relevant source/tests/scripts as
text and non-secret docs. No execution of its scripts/builds/tests, credential/runtime-data reads,
database/service/port changes or production actions. Do not use `--add-dir` for it.
The specific North Trade emblem/font/style adaptation was authorized; preserve it without
interpreting it as general asset-copying or mutation permission.

## Suggested restart message

> Read AGENTS.md and docs/session-handoff.md. Continue the existing North Trade project.
> Google login is user-confirmed; complete remaining browser/session/cart/order/admin checks
> without printing credentials or assuming other flows passed. Inspect actual permissions and
> request command-specific approval if needed. Source credentials have been externalized and
> a fresh safe JAR built. Git commit/push and CI are authorized; no deployment or SNPVars changes.

Restarting Codex does not start app servers, configure Google, clean credentials or deploy anything.
