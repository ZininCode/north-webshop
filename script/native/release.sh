#!/usr/bin/env bash
# Installed root-owned. Only systemd runs this file; uploads are data, never root code.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
BASE=/opt/northtrade-simple
CURRENT=/opt/northtrade/current
ENVIRONMENT=/etc/northtrade/staging.env
STATE=/var/lib/northtrade-simple
UPLOAD=/var/lib/northtrade-simple-upload/inbox
BACKUPS=/var/backups/northtrade-simple
SERVICE=northtrade.service
MYSQL=(mysql --no-defaults --protocol=SOCKET --socket=/run/mysqld/mysqld.sock --user=root --batch --skip-column-names northtrade_staging)
fail() { echo "ERROR: $*" >&2; exit 1; }
sha_valid() { [[ $1 =~ ^[0-9a-f]{40}$ ]]; }
# Only dedicated, administrator-created directories are accepted. No recursive chmod/chown.
protected() {
  [[ -d $1 && ! -L $1 && $(stat -c %u "$1") == 0 ]] || fail 'Unsafe deployment directory.'
  (( (8#$(stat -c %a "$1") & 8#022) == 0 )) || fail 'Writable deployment directory.'
}
health() {
  local url attempt
  for url in http://127.0.0.1:8082/api/health https://trade.northgenetics.org/api/health; do
    for attempt in {1..12}; do
      if curl --fail --silent --connect-timeout 3 --max-time 5 "$url" |
          grep -Eq '"status"[[:space:]]*:[[:space:]]*"UP"'; then break; fi
      (( attempt < 12 )) || return 1
      sleep 2
    done
  done
}
history() {
  "${MYSQL[@]}" --execute='SELECT installed_rank,version,script,checksum,success FROM flyway_schema_history ORDER BY installed_rank;' > "$1" || fail 'Flyway history query failed.'
  [[ -s $1 ]] || fail 'Missing Flyway history; bootstrap is an administrator procedure.'
  if grep -Eq '[[:space:]]0$' "$1"; then fail 'Failed Flyway migration; administrator review required.'; fi
}
schema() {
  local jar=$1 output=$2 name
  unzip -Z1 "$jar" > "$work/entries" || fail 'Unreadable JAR.'
  LC_ALL=C sort "$work/entries" | grep -E '^BOOT-INF/classes/db/.*\.sql$' > "$work/sql-names" || fail 'No packaged migrations.'
  : > "$output"
  while IFS= read -r name; do
    [[ $name =~ ^BOOT-INF/classes/db/[A-Za-z0-9_./-]+\.sql$ ]] || fail 'Unexpected migration filename.'
    printf '%s ' "$name" >> "$output"
    timeout 15 unzip -p "$jar" "$name" | sha256sum | cut -d ' ' -f1 >> "$output" || fail 'Migration fingerprint failed.'
  done < "$work/sql-names"
}
activate() {
  ln -s -- "$1" "$CURRENT.native-new" || return 1
  mv -Tf -- "$CURRENT.native-new" "$CURRENT" || return 1
  timeout 90 systemctl restart "$SERVICE"
}
rollback() {
  local target=$1 active record previous
  active=$(readlink -f -- "$CURRENT")
  release_path "$active"
  if [[ $(basename "$active") == "$target" ]]; then health || fail 'Current release unhealthy.'; echo 'Rollback target already active and healthy.'; return; fi
  record=$STATE/$(basename "$active")
  [[ -d $record && -f $record/code-only ]] || fail 'Rollback blocked: migration/configuration release or missing record.'
  previous=$(cat "$record/previous")
  [[ $(basename "$previous") == "$target" ]] || fail 'Only the recorded previous release is allowed.'
  release_path "$previous"
  sha256sum --check --status "$record/environment.sha256" || fail 'Runtime configuration changed; rollback blocked.'
  history "$work/history.now"
  cmp -s "$record/history.before" "$work/history.now" || fail 'Flyway history changed; rollback blocked.'
  [[ $(sha256sum "$previous/app.jar" | cut -d ' ' -f1) == "$(cat "$record/previous.sha256")" ]] || fail 'Previous JAR changed.'
  activate "$previous" && health || fail 'Previous release did not become healthy; inspect systemd journal.'
  echo "Rollback healthy: $target (database was not restored)."
}
release_path() {
  [[ $1 =~ ^/opt/northtrade(-simple)?/releases/[0-9a-f]{40}$ ]] || fail 'Release outside dedicated paths.'
  protected "$1"
  [[ -f $1/app.jar && ! -L $1/app.jar && $(stat -c %u "$1/app.jar") == 0 ]] || fail 'Invalid retained JAR.'
  (( (8#$(stat -c %a "$1/app.jar") & 8#022) == 0 )) || fail 'Writable retained JAR.'
}
deploy() {
  local sha=$1 candidate=$BASE/releases/$1 previous record=$STATE/$1 hash name extra backup
  previous=$(readlink -f -- "$CURRENT")
  release_path "$previous"
  # Read as the upload user, so symlinks cannot become privileged reads. Bound each input.
  runuser -u northtrade-upload -- head -c 268435457 "$UPLOAD/$sha/app.jar" > "$work/app.jar"
  [[ $(stat -c %s "$work/app.jar") -le 268435456 ]] || fail 'JAR exceeds 256 MiB.'
  runuser -u northtrade-upload -- head -c 200 "$UPLOAD/$sha/SHA256SUMS" > "$work/SHA256SUMS"
  IFS=' ' read -r hash name extra < "$work/SHA256SUMS"
  [[ $hash =~ ^[0-9a-f]{64}$ && $name == app.jar && -z ${extra:-} ]] || fail 'Invalid JAR checksum.'
  [[ $(cat "$work/SHA256SUMS") == "$hash  app.jar" ]] || fail 'Expected one checksum entry.'
  (cd "$work" && sha256sum --check --status SHA256SUMS) || fail 'JAR checksum mismatch.'
  runuser -u northtrade-upload -- head -c 32 "$UPLOAD/$sha/RUN_ID" > "$work/RUN_ID"
  [[ $(cat "$work/RUN_ID") =~ ^[0-9]{1,20}$ ]] || fail 'Invalid CI run ID.'
  if [[ $previous == "$candidate" ]]; then
    [[ -f $record/candidate.sha256 ]] && sha256sum --check --status "$record/candidate.sha256" || fail 'Current JAR integrity failed.'
    cmp -s "$work/app.jar" "$candidate/app.jar" || fail 'Selected CI artifact differs from current JAR.'
    health || fail 'Current release unhealthy.'; echo 'Already current and healthy.'; return
  fi
  [[ ! -e $record && ! -e $candidate ]] || fail 'Release already attempted; inspect or roll back before retrying.'
  health || fail 'Current application is unhealthy; administrator review required.'
  schema "$work/app.jar" "$work/candidate.schema"
  schema "$previous/app.jar" "$work/previous.schema"
  history "$work/history.before"
  sha256sum "$ENVIRONMENT" > "$work/environment.sha256"
  backup=$(mktemp "$BACKUPS/pre-$sha-$(date -u +%Y%m%dT%H%M%SZ).XXXXXX.sql")
  timeout 120 mysqldump --no-defaults --protocol=SOCKET --socket=/run/mysqld/mysqld.sock --user=root \
    --single-transaction --no-tablespaces --set-gtid-purged=OFF northtrade_staging > "$backup" || fail 'Backup failed; activation not started.'
  [[ -s $backup ]] || fail 'Empty backup; activation not started.'
  mkdir -m 750 -- "$candidate"
  chown root:northtrade "$candidate"
  install -o root -g northtrade -m 440 "$work/app.jar" "$candidate/app.jar"
  mkdir -m 700 -- "$record"
  cp -- "$work/history.before" "$work/environment.sha256" "$work/RUN_ID" "$record/"
  sha256sum "$candidate/app.jar" > "$record/candidate.sha256"
  printf '%s\n' "$previous" > "$record/previous"
  sha256sum "$previous/app.jar" | cut -d ' ' -f1 > "$record/previous.sha256"
  if cmp -s "$work/candidate.schema" "$work/previous.schema"; then touch "$record/code-only"; fi
  if activate "$candidate" && health; then
    echo "Native backend healthy: $sha; backup retained at $backup"
  else
    echo 'Activation failed. Attempting rollback only if migration/configuration guards permit it.' >&2
    rollback "$(basename "$previous")" || echo 'Automatic recovery blocked/failed; inspect journal and database before intervention.' >&2
    return 1
  fi
}
main() {
  (( EUID == 0 )) || fail 'Installed systemd job must run as root.'
  [[ $# == 2 && $1 =~ ^(deploy|rollback)$ ]] && sha_valid "$2" || fail 'Expected deploy|rollback FULL_SHA.'
  local directory
  for directory in /opt /opt/northtrade /opt/northtrade/releases /etc /etc/northtrade "$BASE" "$BASE/releases" /var/lib "$STATE" /var/backups "$BACKUPS"; do protected "$directory"; done
  [[ $(stat -c '%u:%a' "$STATE") == 0:700 && $(stat -c '%u:%a' "$BACKUPS") == 0:700 ]] || fail 'Private state/backup modes required.'
  [[ -f $ENVIRONMENT && ! -L $ENVIRONMENT && $(stat -c %u "$ENVIRONMENT") == 0 ]] || fail 'Unsafe private environment.'
  (( (8#$(stat -c %a "$ENVIRONMENT") & 8#027) == 0 )) || fail 'Private environment permissions too broad.'
  [[ -L $CURRENT ]] || fail 'Existing current release symlink required.'
  exec 9> "$STATE/deploy.lock"
  flock -n 9 || fail 'Native deployment already running.'
  work=$(mktemp -d "$STATE/work.XXXXXXXX")
  trap 'rm -rf -- "$work"' EXIT
  "$1" "$2"
}
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi
