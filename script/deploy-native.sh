#!/usr/bin/env bash
# One-command native deployment (VPS backend + AWS frontend) for an explicit commit SHA.
# Reuses script/native/: artifacts.sh downloads/verifies, deploy.sh deploys. Rollback stays
# `bash script/native/deploy.sh rollback artifacts/native/PREVIOUS_RELEASE`.
set -euo pipefail
umask 077
fail() { echo "ERROR: $*" >&2; exit 1; }
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
# Without an argument, deploy the current Git HEAD; give a SHA to deploy an older version.
[[ $# -le 1 ]] || fail 'Usage: bash script/deploy-native.sh [FULL_COMMIT_SHA]'
sha=${1:-$(git -C "$root" rev-parse HEAD)}
[[ $sha =~ ^[0-9a-f]{40}$ ]] || fail 'Usage: bash script/deploy-native.sh [FULL_COMMIT_SHA]'
echo "Native deployment of commit $sha"
native=$root/script/native
store=$root/artifacts/native
release=$store/release-$sha
export AWS_PROFILE=${AWS_PROFILE:-northtrade-staging}

if [[ -e $release ]]; then
  # Retained pair: works after GitHub artifacts expire. Re-check identity and both checksums.
  [[ -d $release && ! -L $release ]] || fail "Not a directory: $release"
  [[ $(cat "$release/COMMIT" 2>/dev/null) == "$sha" ]] || fail "$release does not hold commit $sha."
  [[ $(cat "$release/RUN_ID" 2>/dev/null) =~ ^[0-9]{1,20}$ ]] || fail "$release has no valid RUN_ID."
  (cd "$release/backend" && [[ $(cat SHA256SUMS) =~ ^[0-9a-f]{64}'  app.jar'$ ]] &&
    sha256sum --check --status SHA256SUMS) || fail 'Retained backend checksum mismatch.'
  bash "$native/frontend.sh" --check "$release" || fail 'Retained frontend artifact check failed.'
  echo "Reusing verified local artifacts: CI run $(cat "$release/RUN_ID"), commit $sha"
else
  # Newest successful ci.yml run on main for exactly this commit; artifacts.sh re-checks it.
  run=$(gh api "repos/ZininCode/north-webshop/actions/workflows/ci.yml/runs?head_sha=$sha&branch=main&status=success&per_page=100" \
    --jq '.workflow_runs | sort_by(.run_number) | last | .id // empty')
  [[ $run =~ ^[0-9]+$ ]] || fail "No successful main CI run found for $sha."
  # Download beside the store and rename only when complete, so a failed download is never reused.
  partial=$store/.download-$sha
  rm -rf -- "$partial"
  bash "$native/artifacts.sh" "$run" "$partial"
  mv -- "$partial" "$release"
fi

bash "$native/deploy.sh" deploy "$release"
