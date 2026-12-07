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
- **Frontend tests and build:** Ubuntu 24.04, Node 22.22.2, `npm ci`, `npm test` (Vitest, TAP
  output saved as `test-results.tap`), `npm run build` (TypeScript check, including tests, and Vite
  build). Failures keep a nonzero exit code through Bash pipefail. `npm run lint` is local only.
- **Publish (main only):** after both jobs pass, builds and pushes the GHCR images; see
  [image publishing](docker-publishing.md).

Jobs have timeouts, repository permissions are `contents: read`, checkout does not persist Git
credentials, and actions are pinned to verified commit SHAs. Gradle and npm dependencies are cached.
Newer pull request runs for the same ref cancel obsolete ones; main runs are never cancelled, so
image publication is not interrupted. Pull requests use `pull_request`, not privileged
`pull_request_target`. This CI workflow itself contains no VPS deployment steps or AWS OIDC setup. Restricted deployment
identities exist for manual native staging. Docker delivery is initiated from the installed, live-validated
[local WSL launcher](docker-cd.md#routine-single-command-deployment). No Actions
deployment job or deployment SSH secrets are used. Docker delivery does not require gh API/login;
the operator verifies the publishing run/SHA in the browser and the launcher checks public tags.

## Reports and artifacts

Open [repository Actions](https://github.com/ZininCode/north-webshop/actions), choose **CI**, then
the run matching the pushed commit. Backend and frontend jobs (and publish, on main) must be green
before treating a build pair as verified.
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

The historical `npm audit --json` reported 8 vulnerable packages: 2 low, 1 moderate and 5 high.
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

## Completed delivery integration

ci.yml has backend and frontend test/build jobs and a [publish job](docker-publishing.md) that
builds and pushes GHCR images after both pass, on main pushes (including documentation-only
pushes) and manual main runs. PRs to main skip publishing. Because the publish job is part of the
run, a main run whose publication fails is not successful, and the native artifact script, which
requires a successful ci.yml run, will not use it. No Actions run of the merged workflow has been
queried here.

[Native delivery](native-deployment.md) uses successful CI artifacts through gh.
[Docker delivery](docker-cd.md) and [Kubernetes delivery](kubernetes.md) reuse published image
pairs through their WSL commands. Both are implemented and live-verified within their documented
scopes, including Kubernetes new-version rollback/redeployment. Deployment is automated with
manual triggering, not automatic on publication. No deployment SSH secrets or unattended job.

Operational-script tests are local evidence, not hosted CI jobs. Legacy phase-6 plans are
superseded/frozen; native Actions CD/AWS OIDC remain deferred. Browser scenario acceptance,
Docker rollback and database restore/recovery remain separate from passing tests/builds.
See [remaining scope](devops-plan.md#remaining-acceptance-and-deferred-scope).
