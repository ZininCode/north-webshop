# Starting or restarting work on North Trade

Read [AGENTS.md](../AGENTS.md), [current status](implementation-status.md),
[handoff](session-handoff.md), [project plan](project-plan.md) and [DevOps plan](devops-plan.md).
Inspect `git status --short`, branch/history/upstream and current source before editing.

## Current baseline

Application, native delivery/retirement, Docker delivery and Kubernetes training are implemented.
Last reported runtimes: native/AWS 783546a, remote Docker 24e961b, Kubernetes bf34334e.
Kubernetes new-version deployment, rollback and redeployment passed by operator report;
[guide](kubernetes.md) owns commands and limits. [Docker CD](docker-cd.md) owns its separate
restricted role/launcher; [native guide](native-deployment.md) owns the accepted manual route.
Do not replay setup, retirement, key generation, deployment or completed experiments.

Main is active; feature/docker is retained. Main pushes run CI and GHCR publication only.
Deployment automation is manually triggered; publishing source/images does not update runtime.
Further native framework development is frozen. Legacy runbooks/removed scripts are history.
Remaining browser/recovery/security work is listed once in current status and handoff.

## Workspace and authorization

Project writes stay within `/home/q/app/webshopnew` (temporary work under `/tmp`).
SNPVars is a read-only reference: no builds/tests, writes, credentials/data inspection or service
changes there. Preserve all applications, native releases/backups/state, working credentials,
current administrator/deployment access and locked legacy accounts/SSH restrictions.
Do not weaken the sandbox or access rules to bypass a problem; check effective permissions.

The user approved this audit for documentation-only commit/push to main; no remote deployment.
Earlier publication/operational approvals do not authorize a new action. Future deployments,
AWS/database mutations, service changes and admin elevation require their own task scope;
identify the target environment/account explicitly. Plans and operator reports are not permission
to repeat operations.

## Checks and secrets

Docs-only edits need link/reference/command/whitespace checks, not another application test run.
Tests needing MySQL must use disposable fixtures, never a live shop or reference database.
Distinguish agent-run checks, historical reports and operator runtime evidence; do not sum counts
or equate mocks/builds with browser acceptance. Hosted Actions status needs its exact run/SHA.

Keep private Google imports, .env files, SSH/AWS configuration, backups, logs, screenshots,
artifacts and build outputs outside Git. Never print/copy working secrets or repeat old probes
without an authorized diagnostic need. Use current native/Docker/Kubernetes guides for their
actual locking, access and rollback limits; no legacy durable-reservation protocol is current.
