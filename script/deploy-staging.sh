#!/usr/bin/env bash
set -euo pipefail
directory=$(cd -- "$(dirname -- "$0")" && pwd)
exec python3 -B "$directory/deploy_staging.py" "$@"
