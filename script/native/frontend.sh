#!/usr/bin/env bash
# Publish a retained CI frontend using ordinary AWS CLI calls; never delete existing assets.
set -euo pipefail
umask 077
BUCKET=northtrade-staging-frontend
DISTRIBUTION=E3B0X342PJH2DX
PUBLIC=https://trade.northgenetics.org
export AWS_REGION=eu-north-1 AWS_PAGER='' AWS_CLI_AUTO_PROMPT=off
fail() { echo "ERROR: $*" >&2; exit 1; }
check=0
if [[ ${1:-} == --check ]]; then check=1; shift; fi
[[ $# == 1 && -d $1 ]] || fail 'Usage: frontend.sh RETAINED_PAIR_DIRECTORY'
(( EUID != 0 )) || fail 'Run frontend publication as an unprivileged operator.'
pair=$(realpath -- "$1")
sha=$(cat "$pair/COMMIT")
[[ $sha =~ ^[0-9a-f]{40}$ ]] || fail 'Invalid commit.'
cd "$pair/frontend"
IFS=' ' read -r hash name extra < SHA256SUMS
[[ $hash =~ ^[0-9a-f]{64}$ && $name == frontend.tar.gz && -z ${extra:-} ]] || fail 'Invalid frontend manifest.'
[[ $(cat SHA256SUMS) == "$hash  frontend.tar.gz" ]] || fail 'Expected one checksum entry.'
sha256sum --check --status SHA256SUMS
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
# Trusted CI input still gets basic archive traversal/type checks. Extract only as the operator.
tar -tzf frontend.tar.gz > "$work/names"
while IFS= read -r path; do
  [[ $path =~ ^(\./)?[A-Za-z0-9_./@-]+$ && /$path/ != *'/../'* && $path != /* ]] || fail 'Unsafe archive path.'
done < "$work/names"
tar -tvzf frontend.tar.gz > "$work/types"
if grep -Ev '^[-d]' "$work/types" >/dev/null; then fail 'Archive links/special files forbidden.'; fi
mkdir "$work/site"
tar --extract --gzip --file frontend.tar.gz --directory "$work/site" --no-same-owner --no-same-permissions
[[ -f $work/site/index.html ]] || fail 'Missing index.html.'
[[ -d $work/site/assets ]] || fail 'Missing Vite assets.'
# Exclude packaging/private metadata, even if a trusted build accidentally included it.
if find "$work/site" -mindepth 1 \( -name '.*' -o -name '*.env' -o -name '*.pem' \) -print -quit | grep -q .; then fail 'Unexpected private file.'; fi
if (( check )); then echo "Frontend artifact valid: $sha"; exit 0; fi
while IFS= read -r -d '' file; do
  key=${file#"$work/site/"}
  [[ $key != index.html ]] || continue
  cache=public,max-age=300
  if [[ $key =~ ^assets/[^/]+-[A-Za-z0-9_-]{8}\.[A-Za-z0-9]+$ ]]; then cache=public,max-age=31536000,immutable; fi
  aws s3 cp "$file" "s3://$BUCKET/$key" --only-show-errors --cache-control "$cache"
done < <(find "$work/site" -type f -print0)
aws s3 cp "$work/site/index.html" "s3://$BUCKET/index.html" --only-show-errors \
  --cache-control no-cache --metadata "commit=$sha"
id=$(aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION" --paths '/*' --query 'Invalidation.Id' --output text)
aws cloudfront wait invalidation-completed --distribution-id "$DISTRIBUTION" --id "$id"
curl --fail --silent --show-error --connect-timeout 5 --max-time 30 "$PUBLIC/index.html?release=$sha" > "$work/public.html"
cmp -s "$work/site/index.html" "$work/public.html" || fail 'Public frontend differs; publication may be partial.'
curl --fail --silent --show-error --connect-timeout 5 --max-time 15 "$PUBLIC/api/health" |
  grep -Eq '"status"[[:space:]]*:[[:space:]]*"UP"' || fail 'Public backend health failed.'
echo "Native frontend healthy: $sha"
