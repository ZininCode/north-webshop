# GitHub Actions CI

The user authorized this workflow and its push to private `ZininCode/north-webshop` main.
Source: [ci.yml](../.github/workflows/ci.yml). It runs on main pushes, pull requests targeting main,
and manual **Actions → CI → Run workflow** requests. No remote server setup or repository secrets
are needed. The workflow tests/builds; it does not deploy.

## Checks

- **Backend tests and build:** Ubuntu 24.04, Temurin Java 21, pinned Gradle wrapper; installs
  MySQL server/client binaries and runs `./gradlew test localIntegrationTest bootJar --no-daemon`.
  Google profile is disabled. Tests create their own temporary MySQL processes/databases with
  generated credentials and synthetic fixtures. No live shop or reference database is used.
- **Frontend tests and build:** Ubuntu 24.04, Node 22.22.2, `npm ci`, `npm test`, `npm run build`.
  Test output is retained and failures preserve a nonzero exit code through Bash pipefail.

Jobs have timeouts, repository permissions are `contents: read`, checkout does not persist Git
credentials, and actions are pinned to verified commit SHAs. Gradle and npm dependencies are cached.
Newer runs for the same ref cancel obsolete runs. Pull requests use `pull_request`, not privileged
`pull_request_target`. This CI workflow itself contains no VPS deployment steps or AWS OIDC setup. Restricted deployment
identities exist for manual native staging. Docker delivery is initiated from the installed, live-validated
[local WSL launcher](docker-cd.md#routine-single-command-deployment). Both GitHub workflows are unchanged; no Actions
deployment job or deployment SSH secrets are used. Docker delivery does not require gh API/login;
the operator verifies the publishing run/SHA in the browser and the launcher checks public tags.

## Reports and artifacts

Open [repository Actions](https://github.com/ZininCode/north-webshop/actions), choose **CI**, then
the run matching the pushed commit. Both jobs must be green before treating a build pair as verified.
Tests are automated API/model/database checks, not Google sign-in or interactive browser acceptance.

Reports are uploaded even after a test/build failure when files exist. Each successful job uploads
its own artifact, named with the workflow commit SHA:

- `backend-<sha>`: executable JAR and `SHA256SUMS`.
- `frontend-<sha>`: `frontend.tar.gz` containing static output and `SHA256SUMS`.
- `backend-reports-<sha>` and `frontend-reports-<sha>`: available test reports/output.

Retention is seven days. These are CI build outputs, not production releases. A successful job's
artifact can exist while its sibling job fails; do not use that partial run for deployment.
After downloading/unpacking an artifact, use `sha256sum -c SHA256SUMS` inside its directory.
Only selected build/report paths are uploaded; private overrides and the full repository are excluded.

## Verification and limits

Local preparation on 29 November 2026 passed actionlint 1.7.12, a clean `npm ci`, 21 frontend tests,
TypeScript/Vite build and 15 rerun isolated MySQL tests. Gradle reused the unchanged 19 unit/API
results and rebuilt the backend JAR. This does not establish the hosted run result.
Subsequently the operator confirmed successful run 46494995206 for commit
2b6783b5761420cd810bc0103a3209fc15ada3f8. Both explicit/latest artifact retrieval were exercised and
the downloaded manifests/checksums inspected locally. The first unified live deployment later
completed with those release components; see [current status](implementation-status.md). No fresh
GitHub query was made by the documentation review.

The fresh `npm audit --json` reported 8 vulnerable packages: 2 low, 1 moderate and 5 high.
Affected packages: `@babel/core`, `baseline-browser-mapping`, `browserslist`, `esbuild`, `nanoid`,
`postcss`, `source-map-js`, and `vite`. These are frontend build/development dependencies;
exposure and compatible updates need assessment. No dependencies were upgraded in this CI task.
Audit is not an enforced CI gate in this first tests/build workflow, and passing CI is not a security
clearance. Staging, deployment scripts, pre-deployment backups and guarded rollback are now
implemented; broader live recovery/restore acceptance remains. Findings above are historical audit
results, not a new advisory scan.

Action references: [checkout](https://github.com/actions/checkout),
[setup-java](https://github.com/actions/setup-java), [setup-node](https://github.com/actions/setup-node),
and [upload-artifact](https://github.com/actions/upload-artifact).

## Next CI/CD work

ci.yml still has backend/frontend jobs only and is unchanged. The separate
[Docker publishing workflow](docker-publishing.md) tests/builds/publishes GHCR images on
main pushes, including documentation pushes. Deployment is separate: an operator invokes the
[WSL launcher](docker-cd.md) with a selected SHA after verified setup. Main is the active
development branch. Both workflows run on main pushes; PRs targeting main run native CI only.

The [small manual native replacement](native-deployment.md) reuses the successful main CI artifacts
through gh. Its focused operational tests are local evidence, not hosted CI jobs. Legacy phase-6
plans are frozen reference material; native CD and AWS OIDC remain deferred; manual remote deployment/rollback acceptance has passed. Next training priorities are simple Docker delivery automation,
then Kubernetes in a separate learning environment. See the [current plan](devops-plan.md).
