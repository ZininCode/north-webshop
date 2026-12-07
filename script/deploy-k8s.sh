#!/usr/bin/env bash
# Operator verifies the successful main publishing run for this SHA before deployment.
set -euo pipefail
fail() { echo "ERROR: $*" >&2; exit 1; }
# Without an argument, deploy the current Git HEAD; give a SHA to deploy an older version.
[[ $# -le 1 ]] || fail 'Usage: bash script/deploy-k8s.sh [FULL_COMMIT_SHA]'
sha=${1:-$(git -C "$(dirname -- "$0")/.." rev-parse HEAD)}
[[ $sha =~ ^[0-9a-f]{40}$ ]] || fail 'Usage: bash script/deploy-k8s.sh [FULL_COMMIT_SHA]'
echo "Kubernetes deployment of commit $sha"
# Both public images must exist before the backend (Recreate) is touched, as in deploy-docker.sh.
registry=$(mktemp -d)
trap 'rm -rf -- "$registry"' EXIT
for image in ghcr.io/zinincode/northtrade-backend ghcr.io/zinincode/northtrade-frontend; do
  DOCKER_CONFIG=$registry docker manifest inspect "$image:$sha" >/dev/null ||
    fail "Image $image:$sha is not published; push and wait for CI first."
done
if ! ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 \
  nz@vmi3456682.contaboserver.net bash -s -- "$sha" <<'REMOTE'
set -euo pipefail
trap 'echo "ERROR: remote Kubernetes deployment stopped at line $LINENO." >&2' ERR
sha=$1
printf 'Previous images (retain these for manual rollback):\n'
kubectl -n northtrade get deployment backend frontend \
  -o custom-columns='NAME:.metadata.name,IMAGE:.spec.template.spec.containers[*].image'
kubectl -n northtrade set image deployment/backend \
  backend="ghcr.io/zinincode/northtrade-backend:$sha"
kubectl -n northtrade rollout status deployment/backend --timeout=10m
kubectl -n northtrade set image deployment/frontend \
  frontend="ghcr.io/zinincode/northtrade-frontend:$sha"
kubectl -n northtrade rollout status deployment/frontend --timeout=5m
health=$(curl --fail --silent --show-error --connect-timeout 5 --max-time 20 \
  https://k8s-trade.northgenetics.org/api/health)
printf '%s\n' "$health"
printf '%s\n' "$health" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"UP"'
printf 'Kubernetes deployment healthy: %s\n' "$sha"
REMOTE
then
  echo 'ERROR: Kubernetes deployment failed; inspect current state before retrying or rolling back.' >&2
  exit 1
fi
