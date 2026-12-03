#!/usr/bin/env bash
# Operator runs this locally. No credential values or remote environment files are transferred.
set -euo pipefail
umask 077
fail() { echo "ERROR: $*" >&2; exit 1; }
[[ $# == 2 && $1 =~ ^(deploy|rollback)$ && -d $2 ]] || fail 'Usage: deploy.sh deploy|rollback RETAINED_PAIR_DIRECTORY'
mode=$1
pair=$(realpath -- "$2")
sha=$(cat "$pair/COMMIT")
run=$(cat "$pair/RUN_ID")
[[ $sha =~ ^[0-9a-f]{40}$ && $run =~ ^[0-9]{1,20}$ ]] || fail 'Invalid retained release identity.'
[[ -f $pair/backend/app.jar && -f $pair/frontend/frontend.tar.gz ]] || fail 'Incomplete artifact pair.'
directory=$(cd -- "$(dirname -- "$0")" && pwd)
bash "$directory/frontend.sh" --check "$pair"
# Dedicated host aliases/key paths are standard OpenSSH configuration, not application config.
# Holding this lock serializes manual calls on this operator machine only.
exec 9> "$pair/../native-deploy.lock"
flock -n 9 || fail 'Another deployment from this artifact store is running.'
if [[ $mode == deploy ]]; then
  (cd "$pair/backend" && [[ $(cat SHA256SUMS) =~ ^[0-9a-f]{64}'  app.jar'$ ]] && sha256sum --check --status SHA256SUMS) || fail 'Backend checksum mismatch.'
  # A single batch uses one SFTP session; partial files cannot be activated without matching hashes.
  batch=$(mktemp)
  trap 'rm -f -- "$batch"' EXIT
  # Escape local SFTP quoted path syntax; reject line breaks instead of inventing a transfer protocol.
  [[ $pair != *$'\n'* && $pair != *$'\r'* && $pair != *'"'* && $pair != *'\'* ]] || fail 'Unsupported artifact directory characters.'
  printf '%s\n' "-mkdir /inbox/$sha" "put \"$pair/backend/app.jar\" /inbox/$sha/app.jar" \
    "put \"$pair/backend/SHA256SUMS\" /inbox/$sha/SHA256SUMS" "put \"$pair/RUN_ID\" /inbox/$sha/RUN_ID" > "$batch"
  sftp -b "$batch" northtrade-native-upload
fi
ssh -T northtrade-native-control "$mode $sha"
# Backend success precedes frontend. Failed AWS work is explicit, never automatically resumed.
if ! bash "$directory/frontend.sh" "$pair"; then
  echo 'Frontend publication failed. Backend may be updated. Retry deploy with this pair, or explicitly roll back to the recorded previous pair.' >&2
  exit 1
fi
echo "Native $mode complete: CI run $run, commit $sha"
