#!/usr/bin/env bash
# Read-only inspection defaults to the reviewed first CI artifact; flags can override defaults.
set -euo pipefail
directory=$(cd -- "$(dirname -- "$0")" && pwd)
exec bash "$directory/diagnose-staging-backend.sh" --failure \
  --commit 2b6783b5761420cd810bc0103a3209fc15ada3f8 \
  --sha256 9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f "$@"
