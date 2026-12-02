#!/usr/bin/env bash
# Code-only transport. Changes occur only after explicit operator authorization.
set -euo pipefail
umask 077
target=nz@vmi3456682.contaboserver.net
authorized=0
non_interactive=0
check_only=0
fail() { printf '%s\n' "$1" >&2; exit 1; }
while (( $# )); do
  case $1 in
    --yes) authorized=1; shift ;;
    --non-interactive) non_interactive=1; shift ;;
    --check-only) check_only=1; shift ;;
    --ssh-target) (( $# >= 2 )) || fail 'SSH target required.'; target=$2; shift 2 ;;
    --help) echo 'Usage: bash script/initialize-staging-catalogue.sh --yes [--non-interactive] [--check-only]'; exit 0 ;;
    *) fail 'Unknown option.' ;;
  esac
done
[[ $target =~ ^[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'Invalid SSH target.'
directory=$(cd -- "$(dirname -- "$0")" && pwd)
seed=$directory/../backend/src/main/resources/db/local/R__synthetic_catalogue.sql
seed_sha=$(sha256sum "$seed"); seed_sha=${seed_sha%% *}
printf 'Target: %s; northtrade.service; northtrade_staging\nSeed SHA-256: %s\n' "$target" "$seed_sha"
echo 'Back up staging DB, enable packaged synthetic Flyway seed, restart North Trade and verify. Existing credentials/records preserved.'
(( authorized )) || fail 'Explicit --yes required; no network operation performed.'
if (( check_only )); then echo 'Local argument/seed validation PASS. No network operation.'; exit 0; fi
if (( ! non_interactive )); then [[ -t 0 && -t 1 ]] || fail 'Run in your WSL terminal for interactive sudo.'; fi
options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=3)
destination=$(ssh "${options[@]}" "$target" 'umask 077; mktemp -d /tmp/northtrade-catalogue.XXXXXXXX')
[[ $destination =~ ^/tmp/northtrade-catalogue\.[A-Za-z0-9]{8}$ ]] || fail 'Unexpected code upload directory.'
for name in initialize_staging_catalogue.py staging_backend_checks.py; do
  scp "${options[@]}" "$directory/$name" "$target:$destination/$name"
  digest=$(sha256sum "$directory/$name"); digest=${digest%% *}
  ssh "${options[@]}" "$target" "printf '%s  %s\\n' '$digest' '$destination/$name' | sha256sum --check --status"
done
printf 'Retained initialization code: %s\n' "$destination"
command="/usr/bin/python3 -B '$destination/initialize_staging_catalogue.py' --yes --seed-sha '$seed_sha'"
if (( non_interactive )); then ssh -T "${options[@]}" "$target" "sudo -n $command";
else ssh -t "${options[@]}" "$target" "sudo $command"; fi
