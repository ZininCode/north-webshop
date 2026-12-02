#!/usr/bin/env bash
# Explicit operator action. Native-presence check comes first; existing non-empty values are kept.
set -euo pipefail
directory=$(cd -- "$(dirname -- "$0")" && pwd)
if [[ ${1-} == --help ]]; then
  echo 'Usage: bash script/configure-staging-credentials.sh [--ssh-target USER@HOST]'
  echo 'Requires interactive sudo. Prompts with hidden input only for native-confirmed missing credentials.'
  echo 'Preserves current settings/credentials and permissions; validates a private candidate before atomic save.'
  exit 0
fi
exec bash "$directory/diagnose-staging-backend.sh" --configure-missing "$@"
