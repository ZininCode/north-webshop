# Manual Docker deployment

Updated 4 December 2026. Local and remote Docker deployment is complete, including Google
OAuth, persistent named MySQL volumes and health checks. The operator confirms the remote
application, Caddy/DNS/HTTPS and readiness at https://docker-trade.northgenetics.org. Local Docker and
both existing native remote applications were also reported working. These are operator reports,
not new remote checks in the commit review. This Docker installation remains separate from the
native/AWS staging installation. A [GHCR workflow](docker-publishing.md) publishes images on
main pushes; use the linked guide to inspect successful runs and image references.
[Operator-initiated WSL delivery](docker-cd.md#routine-single-command-deployment) is installed and
live validated: the operator confirms both app images at 24e961be4f6dcda077f9e27fd5ef7f046171c3e3
and passing health checks. GitHub publishes only. Browser publication/SHA verification precedes the
single local command; no gh login or registry credentials. Root-owned helper/Compose/Nginx and the
existing private env are preserved. No GitHub deployment key or automatic delivery. Do not replay
initial setup; use this guide only for initial-host/reference maintenance and the linked routine.
The commands below document initial setup and later maintenance;
they are not pending actions against the already working environment.

| Setting | Remote value |
| --- | --- |
| SSH target | `nz@vmi3456682.contaboserver.net` |
| Directory | `/opt/northtrade-docker` |
| Compose project | `northtrade-remote` |
| Frontend binding | `127.0.0.1:8083:80` |
| Backend / MySQL | Internal Docker network only |
| Database | `northtrade_remote`, newly initialized with synthetic catalogue |
| Named volume | `northtrade-remote_mysql_data` |
| Public origin | `https://docker-trade.northgenetics.org` |
| Google callback | `https://docker-trade.northgenetics.org/login/oauth2/code/google` |

Use the existing [base Compose](../compose.yaml) with the explicit
[remote override](../compose.remote.yaml). Local `docker compose up` does not load this override.
The override removes build contexts, selects transferred images, replaces the published port,
and mounts [remote Nginx configuration](../frontend/nginx.remote.conf) read-only. Only the
frontend port is published. Project-scoped networks and the new named volume isolate this stack.
Do not pass `-p northtrade-local` or override `COMPOSE_PROJECT_NAME`.

The template disables Google initially; the working remote private environment now enables it.
For a fresh setup, leave `REMOTE_SPRING_PROFILES_ACTIVE` and remote OAuth values empty until ready.
Explicit Flyway migration/seed locations initialize a fresh synthetic catalogue at first startup;
no local database files, accounts or orders are copied. After Google is enabled, new users receive
customer access. Admin elevation requires a separately identified account.

## Completed transfer

Agent-run checks confirmed the image archive and all four transferred configuration files match
local SHA-256 values. Archive `northtrade-docker-images.tar` is 451 MiB; SHA-256:

```text
f6c294f643afaf3b57ec785811c6ab23b05e6f6d26e7aa28fef0d7afe8fc1008
```

No local credentials/database data were transferred. During the agent's transfer task, the local
stack was left running and no remote sudo commands, image loading or startup were performed.
Remote `.env.remote` was created directly on the VPS with new database passwords and initially
empty Google settings; Compose validation passed. The operator subsequently completed startup and
remote OAuth. Do not copy, replace or print the working private file.

## Architecture and prerequisites

Read-only agent checks on 3 December found VPS `uname -m = x86_64`, local images
`linux/amd64`, and Compose v5.8.1 on both machines. Architecture matches; no emulation is needed.
The remote daemon architecture could not be queried: `nz` lacked Docker socket access and
`sudo -n docker version` required a password. Use interactive sudo for the commands below;
do not change socket permissions or group membership as part of this preparation.

For a future initial deployment to a new host, confirm the daemon architecture from WSL:

```sh
ssh -t nz@vmi3456682.contaboserver.net 'uname -m; sudo docker version --format "{{.Server.Os}}/{{.Server.Arch}}"; docker compose version'
```

The daemon must report `linux/amd64`. Stop before image loading/startup if it differs.
Compose 2.24.4+ is required for `!override`, which replaces port 3001 rather than adding
8083 alongside it. See Docker's [Compose merge reference](https://docs.docker.com/reference/compose-file/merge/).
The supplied 10 GiB RAM / 6 CPU / 181 GB disk capacity needs no custom tuning for this initial
three-container setup. Before transfer, the agent confirmed 180 GiB free under /opt and port 8083 free;
check again before startup.

## Build and save images locally

From `/home/q/app/webshopnew`, build new tags without changing the running local containers:

```sh
docker build --platform linux/amd64 -t northtrade-backend:remote-20261203-1 backend
docker build --platform linux/amd64 --build-arg NGINX_CONFIG=nginx.remote.conf -t northtrade-frontend:remote-20261203-1 frontend
docker pull --platform linux/amd64 mysql:8.0
docker image inspect northtrade-backend:remote-20261203-1 northtrade-frontend:remote-20261203-1 mysql:8.0 --format '{{.RepoTags}} {{.Os}}/{{.Architecture}}'
docker save -o /tmp/northtrade-docker-images.tar northtrade-backend:remote-20261203-1 northtrade-frontend:remote-20261203-1 mysql:8.0
cd /tmp
sha256sum northtrade-docker-images.tar > northtrade-docker-images.tar.sha256
cd /home/q/app/webshopnew
```

Every image must show `linux/amd64`. Save/load transfers images, not container data or volumes.
The frontend build option embeds the remote Nginx file; the existing Compose config mount remains
compatible. Omitting that option preserves local Nginx defaults. Existing Dockerfile allowlists
exclude private files. Credentials are runtime environment values;
never add them as build arguments or copy `.env`/`backend/.private` into the archive. Keep image
tags consistent with the remote environment file; use new tags for subsequent builds. These
commands build the working tree and do not claim CI artifact provenance.

## Transfer an explicit allowlist of files

After authorization, create the dedicated directory (inspect it first if it already exists):

```sh
ssh -t nz@vmi3456682.contaboserver.net 'sudo install -d -o nz -g "$(id -gn)" -m 0750 /opt/northtrade-docker /opt/northtrade-docker/frontend'
scp compose.yaml compose.remote.yaml .env.remote.example nz@vmi3456682.contaboserver.net:/opt/northtrade-docker/
scp frontend/nginx.remote.conf nz@vmi3456682.contaboserver.net:/opt/northtrade-docker/frontend/
scp /tmp/northtrade-docker-images.tar /tmp/northtrade-docker-images.tar.sha256 nz@vmi3456682.contaboserver.net:/opt/northtrade-docker/
```

Do not recursively copy the repository, local `.env`, private Google configuration, database
directories or dumps. No application source/build toolchain is needed on the VPS.

## Private environment and Google OAuth

The existing `.env.remote` holds working database and remote OAuth credentials. Preserve it.
For a fresh environment only, create it from [.env.remote.example](../.env.remote.example), mode
0600, with two new database passwords generated on the VPS; keep Google off initially. Never
copy the local `.env`, local Google credentials or a local database. No credentials belong in
image build arguments or rendered configuration output. Use `config --quiet` for validation.

To enter or replace only the remote OAuth settings in an interactive SSH terminal, run from
`/opt/northtrade-docker`. Both prompts are silent; the update preserves every other setting:

```sh
python3 - <<'PYTHON'
import getpass
import os
import re
import tempfile
from pathlib import Path

path = Path('.env.remote')
text = path.read_text()
updates = {
    'REMOTE_GOOGLE_CLIENT_ID': getpass.getpass('Google Client ID (hidden): ').strip(),
    'REMOTE_GOOGLE_CLIENT_SECRET': getpass.getpass('Google Client secret (hidden): ').strip(),
    'REMOTE_SPRING_PROFILES_ACTIVE': 'google',
}
for value in updates.values():
    if not re.fullmatch(r'[A-Za-z0-9._-]+', value):
        raise SystemExit('Empty or unexpected credential format; file unchanged.')
for key, value in updates.items():
    line = f"{key}='{value}'"
    pattern = rf'^{key}=.*$'
    if re.search(pattern, text, re.MULTILINE):
        text = re.sub(pattern, lambda _: line, text, flags=re.MULTILINE)
    else:
        text = text.rstrip() + '\n' + line + '\n'
fd, temporary = tempfile.mkstemp(prefix='.env.remote-', dir='.')
with os.fdopen(fd, 'w') as file:
    file.write(text)
os.replace(temporary, path)
print('OAuth settings updated; private file permissions are 0600.')
PYTHON

sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml config --quiet
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml up -d --no-deps --force-recreate --no-build --pull never --wait --wait-timeout 240 backend
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml restart frontend
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml up -d --no-deps --no-build --pull never --wait --wait-timeout 240 frontend
curl --fail --silent --show-error https://docker-trade.northgenetics.org/api/auth/me
```

Expect `loginAvailable=true`, then verify complete sign-in in a browser. Use the separate remote
Google client with the exact HTTPS callback in the table. `google` enables OAuth; the explicit
Flyway migration/synthetic-seed locations remain independent, preserving existing catalogue data.
MySQL and its volume are not recreated by the backend-only command.

<a id="remaining-manual-load-and-startup"></a>

## Manual load and startup

Initial-deployment reference only; the working deployment has already completed these steps.
In a remote SSH session:

```sh
cd /opt/northtrade-docker
sha256sum -c northtrade-docker-images.tar.sha256
sudo docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
sudo docker load -i northtrade-docker-images.tar
sudo docker image inspect northtrade-backend:remote-20261203-1 northtrade-frontend:remote-20261203-1 mysql:8.0 --format '{{.RepoTags}} {{.Os}}/{{.Architecture}}'
sudo ss -ltn '( sport = :8083 )'
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml config --quiet
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml up -d --no-build --pull never --wait --wait-timeout 240
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml ps
curl --fail --silent --show-error http://127.0.0.1:8083/api/health
curl --fail --silent --show-error http://127.0.0.1:8083/api/products
curl --fail --silent --show-error http://127.0.0.1:8083/api/auth/me
```

For first startup, port 8083 must be free; the existing Docker deployment now owns it.
Do not stop an unrelated service or run initial setup over a working private environment.
Expected results: all services healthy, readiness `UP`, synthetic catalogue and
`loginAvailable=false` for an initial Google-disabled setup, or `true` for the working OAuth setup.
`--no-build --pull never` ensures startup uses the loaded images.
No Caddy reload, native application restart or AWS operation is part of these commands.

For later image updates, restart the frontend after replacing the backend so Nginx resolves its
new container address, then wait for health again:

```sh
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml restart frontend
sudo docker compose --env-file .env.remote -f compose.yaml -f compose.remote.yaml up -d --no-build --pull never --wait --wait-timeout 240
```

## HTTPS and verification limits

The deployed path is browser HTTPS → existing host Caddy → loopback 8083 → Nginx → backend/MySQL.
Remote Nginx supplies the fixed public Host, forwarded host, `https` and port 443, clears the
alternative `Forwarded` header, and replaces forwarded client-address data with its immediate
peer. Original browser IP logging is not provided. This avoids trusting client-supplied proxy
headers. The configuration assumes the published listener stays on loopback behind Caddy.
Backend framework forwarding is inherited; `WEBSHOP_SECURE_COOKIE=true` forces secure session
cookies. Direct HTTP loopback checks establish service readiness, not a working browser session.

The operator confirms DNS/TLS/Caddy, readiness and real Google login. Future acceptance checks
should use the public hostname for frontend routes, catalogue, secure cookies, sign-in and logout;
internal health checks alone do not prove browser OAuth. No remote checks or changes were performed
in this commit review.

Prior agent-run evidence: local image builds, config/image transfer checksums, local readiness/
catalogue/assets/OAuth redirects and a synthetic persistence marker surviving container recreation.
Runtime operator reports above are separate from those checks. Fresh commit-review checks are
recorded in [current status](implementation-status.md). Reboot/backup/restore drills remain unverified.

The remote volume persists across ordinary `down`/`up`; never use `down -v` to update this stack.
Changing passwords in the environment does not rotate passwords in an initialized MySQL volume.
Keep future backups separate from local/native databases; this preparation adds no backup automation.
