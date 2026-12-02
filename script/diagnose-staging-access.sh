#!/usr/bin/env bash
# Read-only administrative diagnostic; sends code via SSH command, creates no remote upload.
set -euo pipefail
directory=$(cd -- "$(dirname -- "$0")" && pwd)
exec python3 -B "$directory/diagnose_staging_access.py" "$@"
