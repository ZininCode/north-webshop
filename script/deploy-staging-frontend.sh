#!/usr/bin/env bash
# Deploy a verified CI artifact; no build and no credential handling.
set -euo pipefail
directory=$(cd -- "$(dirname -- "$0")" && pwd)
exec python3 -B "$directory/deploy_staging_frontend.py" "$@"
