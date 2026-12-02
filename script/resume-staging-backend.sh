#!/usr/bin/env bash
# Resume the reviewed, never-started first release. Upload code only; reuse JAR and backup.
set -euo pipefail
umask 077
target=nz@vmi3456682.contaboserver.net
commit=2b6783b5761420cd810bc0103a3209fc15ada3f8
expected=9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f
ci_run_id=46494995206
authorized=0
non_interactive=0
check_only=0
fail() { printf '%s\n' "$1" >&2; exit 1; }
while (( $# )); do
  case $1 in
    --yes) authorized=1; shift ;;
    --non-interactive) non_interactive=1; shift ;;
    --check-only) check_only=1; shift ;;
    --commit|--sha256|--ci-run-id|--ssh-target)
      (( $# >= 2 )) || fail 'Option requires a value.'
      case $1 in --commit) commit=$2 ;; --sha256) expected=$2 ;; --ci-run-id) ci_run_id=$2 ;; --ssh-target) target=$2 ;; esac
      shift 2 ;;
    --help) echo 'Usage: bash script/resume-staging-backend.sh --yes [--non-interactive] [--check-only] [--commit SHA --sha256 HASH --ci-run-id ID]'; exit 0 ;;
    *) fail 'Unknown option.' ;;
  esac
done
[[ $commit =~ ^[0-9a-f]{40}$ && $expected =~ ^[0-9a-f]{64}$ && $ci_run_id =~ ^[0-9]+$ ]] || fail 'Invalid commit/checksum/CI run ID.'
[[ $target =~ ^[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'Invalid SSH target.'
printf 'Resume target: %s\nCommit: %s\nCI run: %s\nJAR SHA-256: %s\n' "$target" "$commit" "$ci_run_id" "$expected"
echo 'Reuses installed release and original verified backup; requires empty staging schema. No JAR upload or reinstall.'
(( authorized )) || fail 'Explicit --yes authorization required; no network operation performed.'
if (( check_only )); then echo 'Local argument validation PASS. No network operation or deployment performed.'; exit 0; fi
if (( ! non_interactive )); then [[ -t 0 && -t 1 ]] || fail 'Run in a WSL terminal for interactive sudo.'; fi
directory=$(cd -- "$(dirname -- "$0")" && pwd)
options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=3)
destination=$(ssh "${options[@]}" "$target" 'umask 077; mktemp -d /tmp/northtrade-upload.XXXXXXXX')
[[ $destination =~ ^/tmp/northtrade-upload\.[A-Za-z0-9]{8}$ ]] || fail 'Unexpected code upload directory.'
for name in deploy-staging-backend-remote.sh inspect_staging_failure.py backend_release.py staging_backend_checks.py; do
  scp "${options[@]}" "$directory/$name" "$target:$destination/$name"
  digest=$(sha256sum "$directory/$name"); digest=${digest%% *}
  ssh "${options[@]}" "$target" "printf '%s  %s\\n' '$digest' '$destination/$name' | sha256sum --check --status"
done
printf 'Retained resume code directory: %s\n' "$destination"
command="/usr/bin/bash '$destination/deploy-staging-backend-remote.sh' --approved-resume '$destination' '$commit' '$expected' '$ci_run_id'"
if (( non_interactive )); then ssh -T "${options[@]}" "$target" "sudo -n $command";
else ssh -t "${options[@]}" "$target" "sudo $command"; fi
