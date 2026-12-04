# Kubernetes — HTTPS, OAuth and frontend rolling updates

## Current evidence and scope

The operator confirms public HTTPS and Google OAuth working at
https://k8s-trade.northgenetics.org. MySQL/storage are initialized; existing Caddy
proxies to frontend ClusterIP `10.104.189.131:80`. These are operator-verified results,
not fresh agent runtime checks. No remote commands, commit or push in this task.

### Verified frontend experiments

- Scaled frontend from one to three replicas; Service endpoints registered automatically.
- Deleted a frontend Pod; Kubernetes replaced it (self-healing).
- Set RollingUpdate with maxSurge 1 and maxUnavailable 0; rolling restart succeeded.
- Rolled back revision 3 to revision 2; Kubernetes recorded the rollback as revision 4.
- Backend and MySQL remained running and unchanged throughout.
- Public health returned UP after each experiment.

The repository frontend manifest matches the final three replicas and rolling strategy.
Deployment revision numbers are live history, not fields to encode in YAML. This validates
frontend rollout/rollback experiments, not backend rollback or database restore. Health
samples after each experiment do not prove uninterrupted availability throughout a rollout.

`HTTPS → existing Caddy → frontend:80 → backend:8090 → mysql:3306`

Namespace `northtrade` contains one frontend Deployment, one backend Deployment and
one MySQL StatefulSet with internal ClusterIP Services. Both application images remain
`24e961be4f6dcda077f9e27fd5ef7f046171c3e3`; no rebuild is required. Existing native and
Docker deployments, GitHub workflows and application source are unchanged.

## Configuration

Backend retains `local` and adds `google` (`local,google`), preserving existing Flyway
migration/seed locations. Database URL, username and mysql-secret reference are unchanged.
Public frontend URL and explicit Google callback use the Kubernetes HTTPS domain;
Secure, HttpOnly, SameSite=Lax session cookies remain managed by Spring. Forwarded-header
strategy is `framework`, as in Docker. A dedicated `google-oauth-secret` supplies only
`client-id` and `client-secret` through backend environment references. No Google values
belong in manifests, frontend, command arguments, Git or build artifacts.

Nginx's Kubernetes ConfigMap overrides the image's Docker-specific default.conf.
It proxies `/api`, `/oauth2` and `/login/oauth2`, keeps the SPA fallback, and fixes Host,
X-Forwarded-Host, HTTPS protocol and port 443 to match the public Caddy endpoint. It clears
Forwarded so client-supplied values cannot override these settings. This follows the
working Docker Nginx pattern without editing Docker files. Nginx's connection to Caddy
is HTTP, so `$scheme` would incorrectly report HTTP. Google sign-in now requires the
public HTTPS origin; plain HTTP port-forward is suitable only for catalogue/health checks.
ClusterIP is not a network security boundary; plain Flannel provides no NetworkPolicy
enforcement. No ingress or Caddy changes are part of this rollout.

## Completed OAuth setup — reference only

OAuth is working; do not repeat Secret creation or this completed rollout. The following
setup commands are retained for reference. Frontend configuration is now RollingUpdate;
backend remains a single Recreate replica.

### Original OAuth rollout — local WSL

Transfer **only** the two changed manifests, preserving the VPS-specific storage node
label and all existing runtime files. The directory is the stage-1 deployment directory:

```bash
cd /home/q/app/webshopnew
scp k8s/config.yaml k8s/backend.yaml \
  nz@vmi3456682.contaboserver.net:northtrade-k8s-stage1/k8s/
ssh nz@vmi3456682.contaboserver.net
```

### Original OAuth rollout — VPS

Confirm the intended context, existing Pods/storage and frontend IP before any changes:

```bash
cd "$HOME/northtrade-k8s-stage1"
kubectl config current-context
kubectl -n northtrade get pods,svc,pvc
kubectl get pv northtrade-mysql
kubectl -n northtrade get svc frontend -o jsonpath='{.spec.clusterIP}{"\n"}'
```

Expect the existing running app, Bound storage, and frontend IP `10.104.189.131`.
Do not recreate the Service: Caddy currently targets that IP.

In Bash, create the **new** OAuth Secret using hidden prompts. Paste the separate
Kubernetes Google client's values, not the native/Docker client's credentials.
Temporary files are private and removed on exit; values stay out of shell history.
Do not enable shell tracing (`set -x`).

```bash
(
  set -e
  set +x
  umask 077
  oauth_dir="$(mktemp -d)"
  trap 'rm -rf -- "$oauth_dir"' EXIT

  read -r -s -p 'Kubernetes Google Client ID: ' client_id
  printf '\n'
  read -r -s -p 'Kubernetes Google Client secret: ' client_secret
  printf '\n'
  test -n "$client_id"
  test -n "$client_secret"

  printf '%s' "$client_id" > "$oauth_dir/client-id"
  printf '%s' "$client_secret" > "$oauth_dir/client-secret"
  unset client_id client_secret

  kubectl -n northtrade create secret generic google-oauth-secret \
    --from-file=client-id="$oauth_dir/client-id" \
    --from-file=client-secret="$oauth_dir/client-secret"
)
```

Stop if Secret creation fails. If it already exists, do not delete or overwrite it
blindly. Kubernetes Secrets are readable by cluster administrators and are not
necessarily encrypted at rest; do not print their YAML/data. No mysql-secret changes.

Validate the two updated manifests, then apply and wait in order:

```bash
kubectl apply --dry-run=server -f k8s/config.yaml -f k8s/backend.yaml
kubectl apply -f k8s/config.yaml
kubectl apply -f k8s/backend.yaml
kubectl -n northtrade rollout status deployment/backend --timeout=10m
kubectl -n northtrade rollout restart deployment/frontend
kubectl -n northtrade rollout status deployment/frontend --timeout=5m
```

Stop if backend rollout fails. Adding the Secret environment references changes its
Pod template and starts a new backend Pod; no extra backend restart is needed on this
first OAuth rollout. Frontend restart is required because the ConfigMap uses a subPath
mount. Recreate strategy means brief downtime; existing backend sessions are lost.
No MySQL/StatefulSet, PV/PVC, namespace, database Secret or frontend Service is applied.
Do not run `kubectl apply -f k8s/` for this update.

## Verification — VPS and browser

```bash
kubectl -n northtrade get pods,svc,pvc
kubectl get pv northtrade-mysql
kubectl -n northtrade exec deployment/frontend -- nginx -t
curl --fail --silent --show-error https://k8s-trade.northgenetics.org/api/health
curl --fail --silent --show-error https://k8s-trade.northgenetics.org/api/products
curl --silent --show-error --output /dev/null --write-out 'OAuth start HTTP %{http_code}\n' \
  https://k8s-trade.northgenetics.org/oauth2/authorization/google
```

Expect Nginx validation success, health UP, catalogue JSON and OAuth start HTTP 302.
A redirect alone does not establish successful login. Open
https://k8s-trade.northgenetics.org in your browser and complete Google sign-in. If the
Google client is in testing mode, use a configured test user. Confirm return to `/account`,
authenticated account details, refresh and logout. In browser developer tools confirm
NORTH_SESSION is Secure/HttpOnly/SameSite=Lax without sharing cookie values. Google
redirect_uri must exactly match the registered HTTPS callback. No SSH tunnel is needed.
Existing role checks remain: Google login does not grant administrator privileges.
Do not bootstrap an admin without explicit account identification/authorization.

For failures, inspect `kubectl -n northtrade describe pod POD` and local backend logs
privately; logs can contain account information or OAuth URLs. Do not copy raw output
into Git/chat. Record actual rollout/login results separately from local checks.
For later ConfigMap or Secret updates, explicitly restart backend after applying the
reviewed configuration, because existing environment variables do not refresh in place.

## Storage, resources and recovery limits

The original static local PV remains reserved for PVC `data-mysql-0`, with Retain and
node affinity. Its dedicated directory is `/var/lib/northtrade-k8s/mysql`; never reuse
native/Docker data paths. The 10Gi capacity is not a filesystem quota or backup.
Namespace/Secret/storage initialization is already complete: do not repeat it or replace
the VPS storage manifest with the repository's hostname placeholder.
Steady-state requests total 575m CPU / 1120Mi RAM; limits total 2.75 CPU / 2432Mi RAM.
One frontend surge Pod adds 25m/32Mi requests and 250m/128Mi limits; terminating Pods
can temporarily add further usage. Keep capacity available on this shared single node.
Backend DB-aware readiness and TCP liveness, MySQL readiness and startup budgets remain
unchanged. Single-node/local-disk failure and memory-only sessions remain limitations.

`backend:8090` resolves to the stable backend Service IP; backend Pod replacement needs
no Nginx restart for DNS. Service recreation requires frontend restart; frontend Service
recreation additionally requires reviewing Caddy's IP target. Preserve both Services.
Rollback requires restoring the matching prior ConfigMap and Deployment configuration;
Deployment undo alone does not restore ConfigMaps. No database restoration or migration
rollback is involved in this OAuth-only change. Frontend rollback is operator-verified as described above; backend rollback and
database backup/restore remain unvalidated. Do not delete the namespace, PVC/PV or directory to stop the app.


## Kubernetes deployment launcher

[script/deploy-k8s.sh](../script/deploy-k8s.sh) is the local WSL entry point.
It uses existing administrator SSH access as `nz@vmi3456682.contaboserver.net` and
that user's existing VPS kubectl configuration. It requires the existing SSH key/agent
and known host pin; BatchMode fails instead of prompting for SSH authentication.
It does not use the restricted Docker delivery role, install helpers or create credentials.

Inspection of `.github/workflows/ci.yml` and `docker-publish.yml` confirms separate
CI artifacts and test-gated main GHCR publication with matching full-SHA linux/amd64
images. Neither workflow deploys; both remain unchanged. No new GitHub secrets,
registry login, public Kubernetes API, paid service or runner is needed.

Before running, verify the successful main publishing run in GitHub and both image
references for its exact full SHA. The launcher validates SHA syntax, not Actions
provenance or registry availability. Kubernetes pulls the existing public images;
an unavailable image fails the rollout. Keep one operator/deployment at a time.
Review Flyway compatibility and retain the previous image references printed by the
launcher before considering a rollback.

From **local WSL**, for a separately approved deployment:

```bash
cd /home/q/app/webshopnew
bash script/deploy-k8s.sh FULL_COMMIT_SHA
```

Replace FULL_COMMIT_SHA with the actual 40-character lowercase hexadecimal SHA.
The launcher prints the previous image pair, updates backend, waits up to 10 minutes,
updates frontend, waits up to 5 minutes, then checks the public health endpoint for HTTP
success and status UP. SSH, kubectl, rollout timeout and health failures return a nonzero
exit code and an error. It stops before the next step on failure; it does not automatically
roll back. No MySQL, storage, Secrets, ConfigMaps, Services, replica counts or strategies
are changed. Three frontend replicas/RollingUpdate and backend Recreate are preserved.
Backend replacement still causes brief API downtime and session loss. Two image updates
are not atomic: partial delivery is possible. If SSH disconnects, inspect live state before
retrying because an accepted Kubernetes rollout can continue independently.

Operator confirms successful live launcher verification using the existing image SHA:
both backend/frontend rollout checks passed and public health returned UP. This validates
the launcher path with existing images, not delivery of a newly built image. The next
frontend image has footer marker “NORTH TRADE · Edition 2”; no new deployment occurred
in this task. After an accepted
release, verify browser catalogue/OAuth and reconcile both repository image references
to the delivered SHA in a separately authorized source update. Otherwise a later manifest
apply can revert an imperative image update.

## Manual rollback

Use the previous full image references printed by the launcher. Only roll back backend
when its version is compatible with the database's current Flyway schema. Frontend
revision 3 → 2 was verified earlier; backend rollback/database restore remain unvalidated.
Deployment undo does not restore ConfigMaps or identify a matching backend/frontend pair.
Do not undo migrations, restore a database or delete storage as part of this procedure.

From **local WSL**:

```bash
ssh nz@vmi3456682.contaboserver.net
```

On the **VPS**, substitute the recorded previous full image references:

```bash
kubectl -n northtrade get deployment backend frontend \
  -o custom-columns='NAME:.metadata.name,IMAGE:.spec.template.spec.containers[*].image'
kubectl -n northtrade set image deployment/backend \
  backend=ghcr.io/zinincode/northtrade-backend:PREVIOUS_BACKEND_FULL_SHA
kubectl -n northtrade rollout status deployment/backend --timeout=10m
```

Stop if backend rollback fails. After it succeeds:

```bash
kubectl -n northtrade set image deployment/frontend \
  frontend=ghcr.io/zinincode/northtrade-frontend:PREVIOUS_FRONTEND_FULL_SHA
kubectl -n northtrade rollout status deployment/frontend --timeout=5m
kubectl -n northtrade get pods
curl --fail --silent --show-error --connect-timeout 5 --max-time 20 \
  https://k8s-trade.northgenetics.org/api/health
```

Confirm health UP and browser catalogue/OAuth. For a known compatible previous release
whose two images share the same SHA, the local launcher can also deploy that previous
SHA; the explicit commands above support independently recorded previous image tags.
