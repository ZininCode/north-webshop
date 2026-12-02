#!/usr/bin/env bash
set -euo pipefail
directory=$(cd -- "$(dirname -- "$0")" && pwd)
exec python3 -B "$directory/provision_staging_access.py" "$@"
