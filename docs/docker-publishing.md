# GHCR image publishing from feature/docker

[docker-publish.yml](../.github/workflows/docker-publish.yml) is separate from unchanged native
[ci.yml](../.github/workflows/ci.yml). It runs on pushes to `feature/docker` and retains optional
`workflow_dispatch`. Every job also requires `refs/heads/feature/docker` and one of those events.
Other branch/tag pushes and pull requests do not start publishing. Manual runs on another ref
skip the jobs. No main merge or default-branch registration is needed for the push trigger.
There is no VPS deployment step. Git history/upstream tracking records workflow publication.

| State | Evidence |
| --- | --- |
| Implemented | Local workflow, test gates, branch restrictions, SHA tags and remote frontend build configuration |
| Validated locally | Workflow lint/model checks, tests/builds and image/configuration/credential checks; results in implementation status |
| GitHub result (operator report) | Publishing succeeded on the second attempt after temporary Maven Central rate limiting; run metadata not independently inspected |

## What the workflow does

1. Runs the existing CI's pinned checkout/setup actions, Ubuntu 24.04, Java 21 and Node 22.22.2.
   Backend checks use `./gradlew test localIntegrationTest bootJar --no-daemon` with Google off
   and disposable MySQL. Frontend uses `npm ci`, `npm test`, `npm run build`. The commands are
   copied because the native workflow is not reusable and must remain unchanged.
2. After both test jobs pass, builds both app images for `linux/amd64` with the existing
   Dockerfiles. Frontend uses `--build-arg NGINX_CONFIG=nginx.remote.conf`, verifies the image's
   Nginx file against source, then runs `nginx -t`. Without that option, the Dockerfile still
   uses `nginx.conf` for local Compose. The remote Compose read-only config mount remains valid.
3. Logs in using the built-in `GITHUB_TOKEN` and pushes only these full 40-character commit-SHA
   tags, with repository-source and revision labels:

```text
ghcr.io/zinincode/northtrade-backend:<full-commit-SHA>
ghcr.io/zinincode/northtrade-frontend:<full-commit-SHA>
```

The run summary records both tag and digest references. There is no `latest` tag. Use the pair
from a successful run; two registry pushes are not atomic. SHA tags identify source, but rebuilds
can differ because upstream base images use tags. Digest references identify exact image bytes
for a future reviewed deployment. This workflow does not change remote environment files or pull
images on the VPS; the existing [manual deployment](docker-remote-deployment.md) stays in place.

## GitHub setup and triggers

Push the reviewed commit to `feature/docker` normally; this triggers tests, builds and GHCR
publishing without merging into main. The workflow file comes from the pushed branch.
[GitHub push-event documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#push).
Every later push to this branch repeats the pipeline, including documentation-only pushes.
Only image publication is automatic; the VPS and running containers are never changed.

To inspect the resulting run, use GitHub's Actions tab or:

```sh
gh run list --repo ZininCode/north-webshop --workflow docker-publish.yml --branch feature/docker
```

Manual dispatch is retained as an optional future route. GitHub requires the workflow on the
default branch before workflow_dispatch can be used, even with `--ref`. No such registration
or main change is part of this task; it is unnecessary for branch pushes. If separately registered,
choose **Actions → Publish Docker images → Run workflow → feature/docker**, or:

```sh
gh workflow run docker-publish.yml --repo ZininCode/north-webshop --ref feature/docker
```

[GitHub manual workflow documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

For each publication selected for deployment, record the run URL, source SHA and both published image digests
from a successful feature/docker run. Confirm backend, frontend and publish jobs actually ran,
and both full-SHA tags exist in GHCR. A run whose jobs were skipped is not publication evidence.
Keep live-run evidence separate from the local validation below; a successful Git push alone
does not prove registry authentication or successful image publication.

Repository/account checks:

- Enable GitHub Actions for `ZininCode/north-webshop`, allowing the pinned official checkout,
  setup-java and setup-node actions. The workflow declares `contents: read`; only its publishing
  job adds `packages: write`. No broader contents, OIDC or attestation permissions are needed.
- No PAT or repository secret is required for publishing: GitHub supplies `GITHUB_TOKEN`.
  If account/organization policy restricts package publishing, an administrator must allow it.
  Do not add OAuth, database, VPS, AWS or SSH credentials to Actions for this workflow.
- If either target package already exists, connect it to `ZininCode/north-webshop` and grant
  that repository **Write** under the package's **Manage Actions access** settings if it does
  not inherit access. Source labels and workflow-token publishing link newly created packages
  to the repository. New GHCR packages default to private; leave visibility private unless a
  public release is separately intended.

See GitHub's [container registry authentication/linking guidance](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
and [package access settings](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility).
No live GitHub settings or package-permission inspection was performed in this task.

## Credentials and validation

Allowlist Docker contexts exclude private env/config files, build outputs and databases. The only
build argument selects a public Nginx file; no runtime credentials or registry token enter builds.
Checkout credentials are not persisted. Registry login happens after building/testing images,
receives the token only in that step, uses a temporary Docker config outside build contexts and
logs out afterward. Test jobs have no package-write permission.

Local validation uses actionlint plus workflow guard/permission/dependency and shell-syntax
checks, backend/frontend tests/builds, and local image builds with both remote and default Nginx
configurations. Image inspection checks architecture, config contents/syntax and credential
exclusion. Exact results are in [implementation status](implementation-status.md).
The operator reports successful publication on attempt two after temporary Maven Central rate
limiting; no run URL, SHA or digests were supplied for independent inspection. No retry mechanism
or dependency change is implied by that report. The optional manual-dispatch path
remains separately unverified. No VPS changes or deployment are authorized by this pipeline.
