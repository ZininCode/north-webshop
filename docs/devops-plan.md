# DevOps and CI/CD plan

Reviewed 4 December 2026. Training through Kubernetes is complete; ongoing acceptance
and deferred work are distinct below. [Current status](implementation-status.md) owns
version/evidence details; [changelog](changelog.md) preserves dated implementation history.
Plans grant no permission to deploy, alter infrastructure or mutate data.

## Completed training phases

| Phase | Result / evidence |
| --- | --- |
| CI artifacts | GitHub Actions backend/frontend tests/builds; separate SHA-named JAR/static artifacts and checksums |
| Native/AWS delivery | Accepted manual script/native route, one command via `script/deploy-native.sh [FULL_SHA]` (or `deploy-all.sh` for all three); restricted SFTP/systemd activation, AWS S3/CloudFront publication, health and pre-release backup |
| Native acceptance/retirement | Steps 1–7 complete: controlled trial, previous-pair rollback, protected-file/Google/frontend sign-off, old tooling/access retirement and independent access/health checks |
| Docker Compose | Local and remote stacks, independent persistent MySQL, remote HTTPS and Google OAuth verified |
| GHCR publishing | Test-gated main push/manual-dispatch workflow, full-SHA linux/amd64 app images and built-in token; no deployment job |
| Docker delivery | WSL launcher/restricted root-owned helper, app-only update and health verified; original MySQL container/volume preserved |
| Kubernetes | Single-node kubeadm, Deployments/Services/ConfigMaps/Secrets, static local MySQL PV, OAuth/HTTPS; scaling/self-healing/rolling updates and new-version deployment/rollback/redeployment verified |

Native phases 1–5 of the **retired framework** are historical, not pending reimplementation.
Its phase 6 (Actions native CD/AWS OIDC) remains deferred. Native transition Steps 1–7 are
a separate completed acceptance sequence; do not confuse those numbering systems.

## Current delivery boundary

GitHub Actions CI and GHCR publishing run on main pushes; PRs to main run CI only.
One ci.yml workflow tests, then publishes on main; it also supports manual dispatch, which lacks
a recorded live acceptance. The publish job guards main and the allowed events and is the only
job with package-write permission. Feature/docker is retained and no longer publishes.

Docker/Kubernetes launchers automate delivery **after manual operator invocation**. They are
not fully automated continuous deployment. No new GitHub deployment secrets, runner, registry
login or public Kubernetes API is needed. The operator verifies that the main CI run passed for
the deployed SHA (current Git HEAD by default, or one given explicitly); public tag existence alone is not provenance or test evidence.
Routine commands: [Quick Deployment](../README.md#quick-deployment).

| Route | Routine operation / rollback |
| --- | --- |
| [Native](native-deployment.md) | Explicit successful CI pair via gh, restricted upload/control, systemd backend then AWS frontend; guarded recorded previous pair |
| [Docker](docker-cd.md) | WSL public-tag checks then restricted helper; app-only pull/update, health, flock; administrator-only retained previous-pair rollback (not live-tested) |
| [Kubernetes](kubernetes.md) | Existing admin SSH/kubectl; backend then frontend image changes, rollout waits and public health; manually selected compatible previous SHA (live-tested) |

Preserve runtime credentials/data, existing apps, versioned releases/backups/state and current
access. Use one operator/no concurrent publishers. A source push does not update any runtime.
Image/code rollback does not undo Flyway DDL or restore data. Brief backend downtime and session
loss remain; Kubernetes frontend rolling updates do not make a single-node backend/DB HA.

## Native deployment complexity audit and freeze

At historical commit 0200cfb, custom tooling totaled 61 files/7,963 physical lines:
4,239 operational Python, 909 shell and 2,815 test lines. Gradle wrapper was excluded.
Layered SSH protocols, durable reservations, configuration transactions, paired recovery and
broad mocked infrastructure were disproportionate to this shop/training project. The earlier
25–40% consolidation estimate was superseded by replacing the framework with standard tools.

**Accepted decision:** freeze that framework, adopt script/native and retire its exclusive
code/access after live acceptance. Retirement is complete, not merely approved. The immediate
before/after measurement was 8,711 → 883 tracked script, test and configuration lines; this includes the
replacement coexisting before deletion and excludes later Docker/Kubernetes launchers.
[Measurement and evidence](implementation-status.md#measured-retirement-reduction--4-december-2026)
and [native acceptance](native-deployment.md#step-7-legacy-retirement--complete) retain provenance.

Keep historical runbooks/Git history, but never execute retired finish/repair/provisioning
commands, regenerate legacy keys or reinstall their access. Prefer standard GitHub Actions,
Compose, kubectl, Flyway, systemd and CLI functionality. Do not introduce a replacement
framework or substantial complexity without explicit approval. Use harmless, scoped security
probes; never test destructive denials against unrelated applications.

## Remaining acceptance and deferred scope

- Browser scenario acceptance remains in [checklist](app-verification.md); successful OAuth
  and deployment do not prove every shopping/admin/mobile/accessibility flow.
- Docker live rollback and database restore/reboot drills remain unverified. Native pre-release
  backups and Kubernetes persistent volumes do not establish restore-tested recovery.
- Scheduled backups, retention, off-server copies/encryption, recovery objectives and broader
  monitoring/alerting are not implemented as a complete operational program.
- Dependency advisories remain deferred; a fresh assessment is needed. No vulnerability fix
  or production-hardening certification is claimed by completed training.
- Operational script tests remain local, outside hosted CI; adding such jobs is a future decision.
- Native Actions CD/AWS OIDC and unattended delivery remain deferred; Helm, Terraform, extra
  CI platforms and HA are not required next steps and have no implementation authorization.

Tests use disposable synthetic MySQL, never a running shop or SNPVars. Preserve the read-only
reference boundary. Future work requires its own scope; no additional deployment is pending
merely because this roadmap lists a limitation.
