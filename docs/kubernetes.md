# Kubernetes — completed training deployment

North Trade runs at https://k8s-trade.northgenetics.org with Google OAuth.
The operator verified deployment of `bf34334ea1a938b9fdd97b06351f7c3c4682a806`,
rollback to `24e961be4f6dcda077f9e27fd5ef7f046171c3e3`, and redeployment of
`bf34334ea1a938b9fdd97b06351f7c3c4682a806`. Both manifest image references match
that current deployed version, whose footer reads “NORTH TRADE · Edition 2”.
These are the last operator-reported live results; no fresh cluster inspection or repeat
operation was performed for this documentation audit. Newer documentation commits do not
change the reported runtime version.

## Implementation and verified results

`HTTPS → Caddy → frontend ClusterIP → backend → MySQL`

Namespace `northtrade` contains three frontend replicas (RollingUpdate, maxSurge 1,
maxUnavailable 0), one backend replica (Recreate) and one MySQL StatefulSet.
Internal Services, ConfigMaps, private mysql-secret/google-oauth-secret, resource
budgets and health probes are implemented. Google uses `local,google`, the public
HTTPS callback, Secure session cookies and fixed HTTPS Nginx forwarding headers.
Caddy targets frontend Service `10.104.189.131:80`; preserve that Service IP.

The independent MySQL database uses a retained static 10Gi local PV at
`/var/lib/northtrade-k8s/mysql`, bound to PVC `data-mysql-0` with node affinity.
No dynamic provisioner is required. The directory's declared capacity is not a disk
quota or backup. Namespace/storage/Secrets are already initialized; do not repeat
setup or replace the VPS storage manifest with the repository's hostname placeholder.

Operator-verified training results:

- Working public HTTPS and Google OAuth.
- Frontend scaling 1 → 3 and automatic Service endpoint registration.
- Pod-deletion self-healing, rolling restart and frontend rollback revision 3 → 2,
  recorded as revision 4; backend/MySQL unchanged during those frontend experiments.
- Public health UP after each experiment.
- Live launcher check with existing images, followed by new-version deployment,
  rollback to the previous image pair and redeployment of the latest version.

Training is complete. Native/Docker deployments and both existing workflows remain
separate and unchanged. CI builds artifacts; Docker publishing tests and publishes
matching full-SHA linux/amd64 GHCR images. Neither workflow deploys to Kubernetes.

## Kubernetes deployment launcher

On **local WSL**, first verify successful main publication and both image references
for the chosen full SHA in GitHub, then run:

```bash
cd /home/q/app/webshopnew
bash script/deploy-k8s.sh            # current Git HEAD
bash script/deploy-k8s.sh FULL_SHA   # a specific (older) version
```

Without an argument it deploys the current Git HEAD; pass a full SHA to deploy an older version. The SHA is the 40-character lowercase commit ID and is printed first.
Since 7 December 2026 the launcher first checks anonymously that both public GHCR images exist
for that SHA, as the Docker launcher does, so an unpublished commit stops before the backend
(Recreate) is stopped.
The [launcher](../script/deploy-k8s.sh) uses existing SSH key/agent and known-host pin
for `nz@vmi3456682.contaboserver.net`, plus nz's VPS kubectl configuration. It prints
previous image references, updates backend and waits up to 10 minutes, updates frontend
and waits up to 5 minutes, then checks public health for HTTP success and status UP.
Errors stop with nonzero status. It changes no storage, Secrets, Services, replica
counts or strategies. No new GitHub secrets, registry login or deployment helper.

Keep one deployment/operator at a time. Review Flyway compatibility and retain the
printed previous image pair. The script checks SHA syntax and image existence, not Actions provenance;
verify publishing success first. After delivery, check browser catalogue/OAuth and
reconcile repository image references to the accepted runtime version before a later
manifest apply. A source push publishes images but does not deploy them.

## Manual rollback

Rollback is operator-triggered, never automatic. For a known compatible previous
image pair sharing one SHA, run the same launcher from **WSL**:

```bash
bash script/deploy-k8s.sh 24e961be4f6dcda077f9e27fd5ef7f046171c3e3
```

That pair was successfully tested; review database migration compatibility for every
future rollback. To restore independently recorded previous image references, connect
with `ssh nz@vmi3456682.contaboserver.net`, then run on the **VPS**:

```bash
kubectl -n northtrade set image deployment/backend \
  backend=ghcr.io/zinincode/northtrade-backend:PREVIOUS_BACKEND_FULL_SHA
kubectl -n northtrade rollout status deployment/backend --timeout=10m
```

Stop on failure. After backend is ready:

```bash
kubectl -n northtrade set image deployment/frontend \
  frontend=ghcr.io/zinincode/northtrade-frontend:PREVIOUS_FRONTEND_FULL_SHA
kubectl -n northtrade rollout status deployment/frontend --timeout=5m
curl --fail --silent --show-error --connect-timeout 5 --max-time 20 \
  https://k8s-trade.northgenetics.org/api/health
```

Confirm health UP and browser operation. Deployment revision numbers do not identify
a matching application pair. Image rollback cannot reverse Flyway migrations or restore
data; database restore was not tested. Deployment undo does not restore ConfigMaps.

## Current limitations

- Single-node kubeadm cluster and local disk: no node/storage high availability.
- Manually triggered automated deployment over administrator SSH; no unattended CD.
- Backend Recreate causes brief API downtime and loses memory-only sessions.
- Manual rollback; sequential image updates are not atomic and failures can leave a
  partial release. After SSH loss, inspect live state before retrying.
- Frontend rolling updates do not make backend/database highly available; sampled
  health UP does not prove uninterrupted service throughout a rollout.
- ClusterIP is not a network security boundary; plain Flannel does not enforce
  NetworkPolicy. Kubernetes Secrets are readable by cluster administrators.

Preserve MySQL/PVC/PV/Secrets and existing applications. ConfigMap environment changes
require backend restart; Nginx's subPath mount requires frontend restart. Backend Service
recreation requires Nginx DNS refresh; frontend Service recreation requires reviewing
Caddy's IP target. Keep private logs/credentials out of Git and chat.
