#!/usr/bin/env bash
# Install root:root 0755 as /usr/local/sbin/northtrade-docker-deploy.
# WSL supplies one SHA on stdin; only an administrator may invoke --rollback.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
fail() { echo "ERROR: $*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Run through the fixed sudo grant.'
mode=deploy
if [[ $# == 1 && $1 == --rollback ]]; then
  mode=rollback
elif [[ $# == 0 ]]; then
  IFS= read -r sha || fail 'Supply a commit SHA on stdin.'
  [[ $sha =~ ^[0-9a-f]{40}$ ]] || fail 'Expected a full lowercase commit SHA.'
else
  fail 'Usage: supply SHA on stdin, or administrator --rollback.'
fi
exec </dev/null
root=/opt/northtrade-docker
state=/var/lib/northtrade-docker-cd
trusted() {
  local permissions
  [[ ! -L $1 && $(stat -c %u -- "$1") == 0 ]] || fail "Untrusted path: $1"
  permissions=$(stat -c %a -- "$1")
  (( (8#$permissions & 8#022) == 0 )) || fail "Writable trusted path: $1"
}
for path in / /opt "$root" "$root/frontend" /var /var/lib "$state" \
  /usr /usr/local /usr/local/sbin /usr/local/sbin/northtrade-docker-deploy \
  "$root/compose.yaml" "$root/compose.remote.yaml" "$root/.env.remote" "$root/frontend/nginx.remote.conf"; do
  trusted "$path"
done
exec 9>"$state/lock"
flock -n 9 || fail 'Another Docker deployment or rollback is running.'
trap 'rm -f -- "$state/candidate.env" "$state/baseline.env"' EXIT
docker=(/usr/bin/env -i PATH="$PATH" HOME=/root DOCKER_CONFIG="$state/docker" /usr/bin/docker --host unix:///var/run/docker.sock)
base=("${docker[@]}" compose --project-name northtrade-remote --project-directory "$root"
  --env-file "$root/.env.remote" -f "$root/compose.yaml" -f "$root/compose.remote.yaml")
for file in current.env previous.env; do
  if [[ -e $state/$file || -L $state/$file ]]; then trusted "$state/$file"; fi
done
if [[ $mode == rollback ]]; then
  [[ -f $state/previous.env ]] || fail 'No previous successful image pair recorded.'
  cp -- "$state/previous.env" "$state/candidate.env"
else
  printf 'REMOTE_BACKEND_IMAGE=ghcr.io/zinincode/northtrade-backend:%s\nREMOTE_FRONTEND_IMAGE=ghcr.io/zinincode/northtrade-frontend:%s\n' \
    "$sha" "$sha" > "$state/candidate.env"
fi
compose=("${base[@]}" --env-file "$state/candidate.env")
"${compose[@]}" config --quiet
if [[ $mode == deploy ]]; then
  # Pull both images before changing either container; MySQL is excluded.
  "${compose[@]}" pull backend frontend
else
  # Rollback requires retained local images, including the initial manually loaded pair.
  "${compose[@]}" config --images | xargs "${docker[@]}" image inspect --format '{{.Id}}' >/dev/null
fi
if [[ ! -f $state/current.env ]]; then
  # Bootstrap once from running containers; never copy/render their secret environment.
  for service in backend frontend; do
    id=$("${base[@]}" ps --status running --quiet "$service")
    [[ $id =~ ^[0-9a-f]{12,64}$ ]] || fail "Expected one running $service container."
    image=$("${docker[@]}" inspect --format '{{.Config.Image}}' "$id")
    printf 'REMOTE_%s_IMAGE=%s\n' "${service^^}" "$image"
  done > "$state/baseline.env"
  mv -- "$state/baseline.env" "$state/current.env"
fi
# Preserve the last successful pair on failed/repeated attempts, not a partially updated pair.
if [[ $mode == deploy ]] && ! cmp -s "$state/current.env" "$state/candidate.env"; then
  cp -- "$state/current.env" "$state/previous.env"
fi
echo 'Updating only northtrade-remote backend and frontend; no automatic rollback.'
"${compose[@]}" up -d --no-deps --no-build --pull never --wait --wait-timeout 240 backend
# Recreate Nginx even for an unchanged image so it resolves the new backend address.
"${compose[@]}" up -d --no-deps --force-recreate --no-build --pull never --wait --wait-timeout 240 frontend
for url in http://127.0.0.1:8083/api/health https://docker-trade.northgenetics.org/api/health; do
  curl --fail --silent --show-error --max-time 10 --retry 3 --retry-delay 2 --retry-connrefused "$url" |
    grep -Eq '"status"[[:space:]]*:[[:space:]]*"UP"'
done
curl --fail --silent --show-error --max-time 10 https://docker-trade.northgenetics.org/ >/dev/null
if [[ $mode == rollback ]]; then cp -- "$state/current.env" "$state/previous.env"; fi
mv -- "$state/candidate.env" "$state/current.env"
echo "Docker $mode passed; successful image references:"
cat "$state/current.env"
