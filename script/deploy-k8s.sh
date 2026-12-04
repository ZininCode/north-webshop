#!/usr/bin/env bash
# Operator verifies the successful main publishing run for this SHA before deployment.
set -euo pipefail
[[ $# == 1 && $1 =~ ^[0-9a-f]{40}$ ]] || {
  echo 'Usage: bash script/deploy-k8s.sh FULL_COMMIT_SHA' >&2
  exit 1
}
if ! ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 \
  nz@vmi3456682.contaboserver.net bash -s -- "$1" <<'REMOTE'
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
