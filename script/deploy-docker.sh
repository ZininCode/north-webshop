#!/usr/bin/env bash
# WSL operator entry point; GitHub publishes images but holds no deployment key.
set -euo pipefail
umask 077
fail() { echo "ERROR: $*" >&2; exit 1; }
[[ $# == 1 && $1 =~ ^[0-9a-f]{40}$ ]] || fail 'Usage: bash script/deploy-docker.sh FULL_COMMIT_SHA'
sha=$1
# Operator verifies the successful main publishing run for this SHA in GitHub first.
# Confirm both public SHA tags still exist, without using local registry credentials.
registry=$(mktemp -d)
trap 'rm -rf -- "$registry"' EXIT
for image in ghcr.io/zinincode/northtrade-backend ghcr.io/zinincode/northtrade-frontend; do
  DOCKER_CONFIG=$registry docker manifest inspect "$image:$sha" >/dev/null
done
printf 'Both public image tags exist for SHA %s; confirm Actions success in your browser.\n' "$sha"
# The alias holds only local WSL key/pin paths; the VPS key permits one fixed helper.
printf '%s\n' "$sha" | ssh -T -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes northtrade-docker-control
printf 'Docker deployment healthy: %s\n' "$sha"
