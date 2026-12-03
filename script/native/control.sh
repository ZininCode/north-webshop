#!/usr/bin/env bash
# Root-owned forced command for the control key; no eval, forwarding or arbitrary commands.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
read -r action sha extra <<< "${SSH_ORIGINAL_COMMAND:-}"
[[ $sha =~ ^[0-9a-f]{40}$ && -z ${extra:-} ]] || exit 126
case $action in
  deploy) exec sudo -n /usr/bin/systemctl start "northtrade-release@$sha.service" ;;
  rollback) exec sudo -n /usr/bin/systemctl start "northtrade-rollback@$sha.service" ;;
  *) echo 'Only deploy FULL_SHA or rollback FULL_SHA is allowed.' >&2; exit 126 ;;
esac
