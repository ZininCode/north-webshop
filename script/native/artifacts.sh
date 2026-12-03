#!/usr/bin/env bash
# Download an explicit successful main CI run; never build or execute downloaded code.
set -euo pipefail
umask 077
repo=ZininCode/north-webshop
fail() { echo "ERROR: $*" >&2; exit 1; }
[[ $# == 2 && $1 =~ ^[0-9]+$ ]] || fail 'Usage: artifacts.sh RUN_ID NEW_DIRECTORY'
run=$1
[[ ! -e $2 ]] || fail 'Use a new artifact directory.'
info=$(gh api "repos/$repo/actions/runs/$run" --jq \
  '[.status,.conclusion,.head_branch,.path,.event,.head_repository.full_name,.head_sha] | @tsv')
IFS=$'\t' read -r status conclusion branch workflow event source sha extra <<< "$info"
[[ $status == completed && $conclusion == success && $branch == main &&
   $workflow == .github/workflows/ci.yml && $event =~ ^(push|workflow_dispatch)$ &&
   $source == "$repo" && -z ${extra:-} ]] || fail 'Untrusted or unsuccessful CI run.'
[[ $sha =~ ^[0-9a-f]{40}$ ]] || fail 'Invalid CI commit.'
mkdir -p -- "$(dirname -- "$2")"
mkdir -m 700 -- "$2"
destination=$(realpath -- "$2")
gh run download "$run" --repo "$repo" --name "backend-$sha" --dir "$destination/backend"
gh run download "$run" --repo "$repo" --name "frontend-$sha" --dir "$destination/frontend"
# Validate manifests before sha256sum: never let downloaded paths escape the artifact directory.
for kind in backend frontend; do
  directory=$destination/$kind
  mapfile -t entries < <(find "$directory" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort)
  [[ ${#entries[@]} == 2 && -f $directory/SHA256SUMS && ! -L $directory/SHA256SUMS ]] || fail 'Unexpected artifact files.'
  IFS=' ' read -r hash name extra < "$directory/SHA256SUMS"
  [[ $hash =~ ^[0-9a-f]{64}$ && -z ${extra:-} ]] || fail 'Invalid checksum manifest.'
  if [[ $kind == backend ]]; then
    [[ $name =~ ^[A-Za-z0-9._-]+\.jar$ ]] || fail 'Invalid backend filename.'
  else
    [[ $name == frontend.tar.gz ]] || fail 'Invalid frontend filename.'
  fi
  [[ -f $directory/$name && ! -L $directory/$name ]] || fail 'Artifact must be a regular file.'
  [[ $(cat "$directory/SHA256SUMS") == "$hash  $name" ]] || fail 'Expected one checksum entry.'
  (cd "$directory" && sha256sum --check --status SHA256SUMS)
  if [[ $kind == backend ]]; then
    if [[ $name != app.jar ]]; then mv -- "$directory/$name" "$directory/app.jar"; fi
    printf '%s  app.jar\n' "$hash" > "$directory/SHA256SUMS"
  fi
done
printf '%s\n' "$run" > "$destination/RUN_ID"
printf '%s\n' "$sha" > "$destination/COMMIT"
printf 'Verified CI run %s, commit %s, directory %s\n' "$run" "$sha" "$destination"
