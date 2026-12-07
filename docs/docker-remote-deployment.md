# Remote Docker environment

The operator confirms remote Docker HTTPS/Google OAuth, persistent MySQL and readiness at
https://docker-trade.northgenetics.org. Local Docker and existing native applications were
also reported working. These are recorded results, not fresh remote checks in this audit.

Routine updates use the [WSL launcher](docker-cd.md#routine-single-command-deployment).
The first GHCR update used both app images at 24e961be4f6dcda077f9e27fd5ef7f046171c3e3;
health passed and the operator verified the original MySQL container/start time/volume were
preserved. Live Docker rollback, reboot/DB restore and full browser acceptance remain separate.

## Installed configuration

| Setting | Value |
| --- | --- |
| Administrator SSH | `nz@vmi3456682.contaboserver.net` |
| Directory / project | `/opt/northtrade-docker` / `northtrade-remote` |
| Frontend binding | `127.0.0.1:8083:80`, behind existing HTTPS Caddy |
| Backend / MySQL | Internal Docker network only |
| Database / volume | `northtrade_remote` / `northtrade-remote_mysql_data` |
| Google callback | `https://docker-trade.northgenetics.org/login/oauth2/code/google` |

[Base Compose](../compose.yaml) plus [remote override](../compose.remote.yaml) select GHCR
images, remove remote build contexts, override the local port and mount the
[remote Nginx file](../frontend/nginx.remote.conf) read-only. Compose 2.24.4+ is required
for `!override`; app images are linux/amd64. Local plain Compose remains independent.

Backend uses explicit Flyway migration/synthetic-seed locations and `google` in the private
remote profile setting. The public frontend URL/callback, Secure cookies and framework
forwarded-header support match HTTPS Caddy. Nginx fixes public Host/HTTPS/443, clears
Forwarded and uses its immediate peer for forwarded client-address data. Real browser IP
logging is not provided. Direct HTTP loopback checks test readiness, not browser OAuth.

The root-owned `.env.remote` holds independent DB/Google credentials; preserve it and do
not print rendered Compose configuration. Changing an env password does not rotate an
initialized MySQL account. New users receive customer access; admin elevation needs one
explicitly identified account. No accounts, orders or database files are copied from local/native.

## Routine delivery and maintenance boundary

From the existing agent-enabled **local WSL** terminal, after the main CI run (including publish)
has passed for the commit to deploy ([Quick Deployment](../README.md#quick-deployment)):

```bash
bash /home/q/app/webshopnew/script/deploy-docker.sh    # current Git HEAD, or add FULL_COMMIT_SHA
```

[Docker CD](docker-cd.md) owns key/agent prerequisites, installed role/helper, locking, health
and manual rollback commands. GitHub only tests/builds/publishes; deployment is automated
with manual triggering. No gh login, registry credentials or GitHub deployment secrets.

Routine delivery updates only backend/frontend, preserving MySQL and its volume. The helper
force-recreates Nginx after backend so DNS resolves the replacement container. Private env,
Compose and Nginx files are root-owned; future configuration changes require reviewed admin
maintenance. Do not copy source directly over privileged files or change directory ownership
to replay old SCP setup. Do not run broad Compose up/down as an app-image update.
Never use `down -v`, prune retained rollback images or overwrite live credentials.

For approved configuration maintenance, validate with `config --quiet`, apply only affected
services and recheck health/browser OAuth using the accepted image references. The CD helper's
root-only current/previous image files override older references in `.env.remote`; direct
Compose commands omitting those overrides can select obsolete tags. Do not edit that state
or reconstruct a deployment from old startup examples.

<a id="manual-load-and-startup"></a>
<a id="remaining-manual-load-and-startup"></a>

## Completed initial setup — historical reference

On 3 December, linux/amd64 images were built/save-transferred and checked against SHA-256
manifests, without transferring credentials or DB data. The operator then completed initial
load/startup, Caddy/HTTPS and Google OAuth using a separately created remote client. Later GHCR
publishing and the restricted delivery helper superseded build/save/load for routine releases.
The deployment directory was subsequently made root-owned for restricted delivery.

The verified image-only archive was 451 MiB, SHA-256
`f6c294f643afaf3b57ec785811c6ab23b05e6f6d26e7aa28fef0d7afe8fc1008`.
Detailed transfer evidence and dated setup decisions remain in [changelog](changelog.md).
Initial owner-changing/SCP/load/credential-input snippets were removed from this current guide
because they no longer match the installed ownership and image-state model. Setup is complete;
do not regenerate keys, replay the temporary installer or reinitialize the MySQL volume.

Local agent evidence includes earlier builds/config checks, transfer checksums and a synthetic
record surviving local container recreation. Operator runtime reports are separate. See
[current evidence](implementation-status.md#docker-delivery--live-validated); no new build,
remote inspection, credential check or deployment was performed for this documentation audit.
