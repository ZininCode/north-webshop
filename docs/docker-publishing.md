# GHCR image publishing from main

[docker-publish.yml](../.github/workflows/docker-publish.yml) is separate from unchanged native
[ci.yml](../.github/workflows/ci.yml). It runs on pushes to `main` and retains optional
`workflow_dispatch`. Every job also requires `refs/heads/main` and one of those events.
Other branch/tag pushes and pull requests do not start publishing. Manual runs on another ref
skip the jobs. Main is the active development branch; the retained feature/docker branch no longer
triggers publishing. Main pushes run both native CI and this separate publishing workflow.
There is no deployment job. The operator verifies successful main publication/SHA in the browser;
the [Docker launcher](docker-cd.md) checks both public tags and initiates restricted SSH;
the separate [Kubernetes launcher](kubernetes.md) uses existing administrator SSH/kubectl.
Docker delivery requires no gh authentication/API access; its key stays in local WSL. Git history/upstream records publication;
both delivery paths are implemented and live-verified within their recorded scopes.

| State | Evidence |
| --- | --- |
| Implemented | Local workflow, test gates, branch restrictions, SHA tags and remote frontend build configuration |
| Validated locally | Workflow lint/model checks, tests/builds and image/configuration/credential checks; results in implementation status |
| Earlier feature-branch result (agent-inspected) | [Run 47317800674](https://github.com/ZininCode/north-webshop/actions/runs/47317800674) succeeded for ff6ed01 before the main-only trigger change |
| Current main result | Inspect the [main publishing runs](https://github.com/ZininCode/north-webshop/actions/workflows/docker-publish.yml?query=branch%3Amain) for the exact pushed commit and both image digests |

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
from a successful run; two registry pushes are not atomic. Kubernetes overrides the baked
Docker Nginx configuration through its own ConfigMap. SHA tags identify source, but rebuilds
can differ because upstream base images use tags. Digest references identify exact image bytes
for a reviewed deployment. Publishing itself does not change remote environment files or pull
images on the VPS. The [Docker](docker-cd.md) and [Kubernetes](kubernetes.md) launchers start delivery only
when explicitly invoked. These are manually triggered automated deployments, not automatic CD.

## GitHub setup and triggers

Push the reviewed commit to `main` normally; this triggers tests, builds and GHCR
publishing. The workflow file comes from the pushed main commit.
[GitHub push-event documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#push).
Every later push to this branch repeats the pipeline, including documentation-only pushes.
Only image publication is automatic. Successful publication does not update the VPS. After
verified setup, the operator invokes the local launcher with a selected full SHA. It verifies the
two public tags before SSH; you must verify successful main publication and the SHA in your browser. The
VPS helper changes only backend/frontend; native apps, AWS, MySQL/volumes and credentials stay intact.

To inspect the resulting run, use GitHub's Actions tab or:

```sh
gh run list --repo ZininCode/north-webshop --workflow docker-publish.yml --branch main
```

The workflow is on main; manual dispatch is available (no separate live-dispatch acceptance recorded). Select **Actions → Publish Docker images → Run workflow → main**, or:

```sh
gh workflow run docker-publish.yml --repo ZininCode/north-webshop --ref main
```

[GitHub manual workflow documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

For each publication selected for deployment, record the run URL, source SHA and both published image digests
from a successful main run. Confirm backend, frontend and publish jobs actually ran,
and both full-SHA tags exist in GHCR. A run whose jobs were skipped is not publication evidence.
Keep live-run evidence separate from the local validation below; a successful Git push alone
does not prove registry authentication or successful image publication.

Repository/account checks:

- Enable GitHub Actions for `ZininCode/north-webshop`, allowing the pinned official checkout,
  setup-java and setup-node actions. The workflow declares `contents: read`; only its publishing
  job adds `packages: write`. No broader contents, OIDC or attestation permissions are needed.
- No PAT or repository secret is required for publishing: GitHub supplies `GITHUB_TOKEN`.
  If account/organization policy restricts package publishing, an administrator must allow it.
  Do not add OAuth, database, AWS or SSH credentials to Actions. The deployment key/host pin
  remain in local WSL OpenSSH configuration; see docker-cd.md.
- If either target package already exists, connect it to `ZininCode/north-webshop` and grant
  that repository **Write** under the package's **Manage Actions access** settings if it does
  not inherit access. Source labels and workflow-token publishing link newly created packages
  to the repository. The operator confirms both North Trade packages are public, so VPS pulls
  need no registry credentials. This task does not change package visibility.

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
The earlier feature-branch [run 47317800674](https://github.com/ZininCode/north-webshop/actions/runs/47317800674)
was independently inspected as successful for ff6ed01. Current main publication must be checked
against its own SHA and job results; historical success does not establish a newer run. The optional
manual-dispatch path remains separately unverified. [Local Docker delivery](docker-cd.md) is
installed and first live delivery passed by operator report. Kubernetes new-version deployment,
rollback and redeployment are also operator-verified; this audit did not inspect new hosted run
metadata/digests. Future deployment requires an explicit
operator command; pushing source or publishing images never starts it automatically. No workflow enablement or deployment secrets are required.
