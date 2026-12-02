#!/usr/bin/env bash
# Upload only diagnostic code; private configuration never leaves the VPS.
set -euo pipefail
umask 077
target=nz@vmi3456682.contaboserver.net
commit=
upload=
non_interactive=0
native=0
configure=0
failure=0
expected=
fail() { printf '%s\n' "$1" >&2; exit 1; }
while (( $# )); do
  case $1 in
    --commit|--upload|--ssh-target|--sha256)
      (( $# >= 2 )) || fail 'Option requires a value.'
      case $1 in --commit) commit=$2 ;; --sha256) expected=$2 ;; --upload) upload=$2 ;; --ssh-target) target=$2 ;; esac
      shift 2 ;;
    --non-interactive) non_interactive=1; shift ;;
    --native) native=1; shift ;;
    --failure) failure=1; shift ;;
    --configure-missing) configure=1; native=1; shift ;;
    --help)
      echo 'Usage: bash script/diagnose-staging-backend.sh [--commit SHA] [--upload /tmp/northtrade-upload.XXXXXXXX] [--ssh-target USER@HOST] [--non-interactive] [--native]'
      echo 'Failure inspection: --failure --sha256 HASH (read-only metadata/log/backup/history checks; no native probe). '
      echo 'Default: read-only aggregate inspection. --native adds a short-lived native environment/DB probe, never the app.'
      exit 0 ;;
    *) fail 'Unknown option.' ;;
  esac
done
directory=$(cd -- "$(dirname -- "$0")" && pwd)
if (( configure && non_interactive )); then fail 'Hidden credential input requires an interactive terminal.'; fi
[[ -n $commit ]] || commit=$(git -C "$directory/.." rev-parse HEAD)
[[ $commit =~ ^[0-9a-f]{40}$ ]] || fail 'Full commit SHA required.'
[[ -z $upload || $upload =~ ^/tmp/northtrade-upload\.[A-Za-z0-9]{8}$ ]] || fail 'Invalid retained upload path.'
[[ $target =~ ^[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'Invalid SSH target.'
if (( ! non_interactive )); then [[ -t 0 && -t 1 ]] || fail 'Run this diagnostic in a WSL terminal for interactive sudo.'; fi
if (( failure )); then
  (( ! native && ! configure )) || fail 'Failure inspection cannot configure credentials or launch native probes.'
  [[ $expected =~ ^[0-9a-f]{64}$ ]] || fail 'Failure inspection requires the reviewed CI JAR --sha256.'
fi
options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=3)
destination=$(ssh "${options[@]}" "$target" 'umask 077; mktemp -d /tmp/northtrade-diagnostic.XXXXXXXX')
[[ $destination =~ ^/tmp/northtrade-diagnostic\.[A-Za-z0-9]{8}$ ]] || fail 'Unexpected diagnostic upload path.'
names=(staging_backend_checks.py deploy-staging-backend-remote.sh)
if (( failure )); then names=(inspect_staging_failure.py); fi
for name in "${names[@]}"; do
  scp "${options[@]}" "$directory/$name" "$target:$destination/$name"
  digest=$(sha256sum "$directory/$name");digest=${digest%% *}
  ssh "${options[@]}" "$target" "printf '%s  %s\\n' '$digest' '$destination/$name' | sha256sum --check --status"
done
command="/usr/bin/python3 -I -B '$destination/staging_backend_checks.py' --diagnose --commit '$commit' --helper '$destination/deploy-staging-backend-remote.sh'"
if (( failure )); then
  command="/usr/bin/python3 -I -B '$destination/inspect_staging_failure.py' --commit '$commit' --sha256 '$expected'"
elif (( configure )); then
  (( ! non_interactive )) || fail 'Hidden credential input requires an interactive terminal.'
  command="/usr/bin/python3 -I -B '$destination/staging_backend_checks.py' --configure-missing"
elif (( native )); then command+=" --native"; fi
[[ -z $upload ]] || command+=" --upload '$upload'"
printf 'Diagnostic target: %s\nDiagnostic code directory: %s\n' "$target" "$destination"
if (( non_interactive )); then ssh -T "${options[@]}" "$target" "sudo -n $command";
else ssh -t "${options[@]}" "$target" "sudo $command"; fi
