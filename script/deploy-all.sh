#!/usr/bin/env bash
# Deploy one commit to Docker, Kubernetes and native in turn, stopping at the first failure.
# Each script keeps all of its own checks. Without an argument, the current Git HEAD is used.
set -euo pipefail
dir=$(cd -- "$(dirname -- "$0")" && pwd)
[[ $# -le 1 ]] || { echo 'Usage: bash script/deploy-all.sh [FULL_COMMIT_SHA]' >&2; exit 1; }
sha=${1:-$(git -C "$dir/.." rev-parse HEAD)}
echo "Deploying commit $sha to Docker, Kubernetes and native"
for target in docker k8s native; do
  echo "== $target"
  bash "$dir/deploy-$target.sh" "$sha"
done
echo "All three environments deployed: $sha"
