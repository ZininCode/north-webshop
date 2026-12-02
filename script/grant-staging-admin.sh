#!/usr/bin/env bash
# Explicit, single-account administrator assignment for North Trade staging only.
set -euo pipefail
umask 077
[[ $# == 2 && $1 == --yes ]] || { echo 'Usage: bash script/grant-staging-admin.sh --yes EMAIL' >&2; exit 1; }
email=$2
[[ $email =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]] || { echo 'Invalid account email.' >&2; exit 1; }
[[ -t 0 && -t 1 ]] || { echo 'Run from your WSL terminal for interactive sudo.' >&2; exit 1; }
directory=$(cd -- "$(dirname -- "$0")" && pwd)
target=nz@vmi3456682.contaboserver.net
options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=3)
printf 'Target: North Trade staging; account: %s; role: ADMIN\n' "$email"
destination=$(ssh "${options[@]}" "$target" 'umask 077; mktemp -d /tmp/northtrade-admin.XXXXXXXX')
[[ $destination =~ ^/tmp/northtrade-admin\.[A-Za-z0-9]{8}$ ]] || { echo 'Unexpected script upload path.' >&2; exit 1; }
scp "${options[@]}" "$directory/grant_staging_admin.py" "$target:$destination/grant_staging_admin.py"
digest=$(sha256sum "$directory/grant_staging_admin.py"); digest=${digest%% *}
ssh "${options[@]}" "$target" "printf '%s  %s\\n' '$digest' '$destination/grant_staging_admin.py' | sha256sum --check --status"
ssh -t "${options[@]}" "$target" "sudo /usr/bin/python3 -I -B '$destination/grant_staging_admin.py' --yes '$email'"
