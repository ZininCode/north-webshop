#!/usr/bin/env bash
# Root-side first/subsequent backend deployment and guarded rollback implementation. Only the local wrapper should invoke it.
set -Eeuo pipefail
umask 077
deployment_stage=preflight
stage() { deployment_stage=$1; printf 'STAGE %s\n' "$deployment_stage"; }
report_error() {
  local result=$1 line=$2
  printf 'FAIL stage=%s exit=%s line=%s; private command output suppressed.\n' "$deployment_stage" "$result" "$line" >&2
}
service_command() {
  local action=$1 result=0 reason=systemctl_command_failed
  local options=()
  [[ -z ${2-} ]] || options=("$2")
  timeout --kill-after=5s 10s systemctl "$action" "${options[@]}" "$service" >"$work/systemctl-$action" 2>&1 || result=$?
  if (( result )); then
    case $result in 124|137) reason=timeout ;; esac
    if grep -qi 'not loaded\|not found' "$work/systemctl-$action"; then reason=unit_not_loaded_or_found;
    elif grep -qi 'access denied\|permission denied\|authentication' "$work/systemctl-$action"; then reason=permission_or_authentication_denied;
    elif grep -qi 'job.*failed' "$work/systemctl-$action"; then reason=start_job_failed; fi
    printf 'FAIL stage=%s reason=%s exit=%s; raw output retained privately.\n' "$deployment_stage" "$reason" "$result" >&2
    return "$result"
  fi
}
reset_failed_if_needed() {
  local state
  state=$(systemctl show "$service" -p ActiveState --value) || fail 'Cannot read service state before activation.'
  case $state in
    inactive) echo 'Reset failed state: skipped (service inactive).' ;;
    failed) stage systemd_reset_failed; service_command reset-failed ;;
    *) fail 'Service changed state before startup; refusing activation.' ;;
  esac
}
fail() { printf '%s\n' "$1" >&2; exit 1; }
select_java_executable() {
  local definition=$1 candidate prefix metadata
  for candidate in /usr/bin/java /usr/lib/jvm/java-21-openjdk-amd64/bin/java; do
    prefix="{ path=$candidate ; argv[]=$candidate -jar /opt/northtrade/current/app.jar ; ignore_errors=no ; "
    if [[ $definition == "$prefix"* ]]; then
      metadata=${definition#"$prefix"}
      [[ $metadata == *' }' ]] || return 1
      metadata=${metadata%' }'}
      # Exactly one ExecStart block; no wrapper, extra command, argument or ignored failure.
      [[ $metadata != *'{'* && $metadata != *'}'* && $metadata != *'argv[]='* ]] || return 1
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

validate_working_directory() {
  case $1 in
    /opt/northtrade|/opt/northtrade/current|/var/lib/northtrade) return 0 ;;
    *) return 1 ;;
  esac
}

configuration_command() {
  [[ -n ${configuration_transaction-} ]] || return 0
  timeout --kill-after=5s 70s /usr/local/libexec/northtrade/manage-config "$1" --yes --transaction "$configuration_transaction" --backend-work "$work"
}

recover_upgrade() {
  echo "Deployment failed at stage=$deployment_stage; checking previous-release recovery." >&2
  local actual
  actual=$(readlink "$current") || { echo 'Current pointer missing/changed; no recovery mutation.' >&2; return 1; }
  [[ $actual == "$release" || $actual == "$previous_release" ]] || { echo 'Unexpected current pointer; no recovery mutation.' >&2; return 1; }
  if ! timeout 45s systemctl stop "$service" >"$work/recovery-stop" 2>&1 ||
     [[ $(systemctl show "$service" -p MainPID --value) != 0 || ! $(systemctl show "$service" -p ActiveState --value) =~ ^(inactive|failed)$ ]]; then
    echo 'Recovery stop could not be confirmed; no symlink changed.' >&2; return 1
  fi
  if ! configuration_command restore-for-backend; then
    echo 'Configuration rollback blocked; candidate stopped and protected backup retained.' >&2; return 1
  fi
  local options=()
  [[ $candidate_start_attempted == 1 ]] || options=(--candidate-not-started)
  if ! timeout 30s python3 -I -B "$release_helper" rollback-check --work "$work" "${options[@]}"; then
    echo 'Rollback blocked: migration/configuration state requires manual review. Candidate stopped; current pointer retained.' >&2; return 1
  fi
  local rollback_link=$base/.rollback-$commit-$$
  ln -s "$previous_release" "$rollback_link" || return 1
  mv -Tf -- "$rollback_link" "$current" || return 1
  reset_failed_if_needed || return 1
  service_command start --no-block || return 1
  probe http://127.0.0.1:8082/api/health rollback-local 20 || return 1
  probe "https://trade.northgenetics.org/api/health?rollback=$commit&probe=$(date +%s)" rollback-public 12 || return 1
  timeout 30s python3 -I -B "$release_helper" rollback-check --work "$work" "${options[@]}" || return 1
  check_reference_origin || return 1
  printf 'Previous release restored: %s; database preserved (no restore).\n' "$previous_release" >&2
}

cleanup() {
  result=$?
  trap - EXIT INT TERM HUP ERR
  if [[ ${successful-0} != 1 && ${transaction_started-0} == 0 && -n ${configuration_transaction-} ]]; then
    configuration_command abort || echo 'Prepared configuration cleanup requires operator review.' >&2
  fi
  if [[ ${upgrade-0} == 1 ]]; then
    if [[ ${successful-0} != 1 && ${transaction_started-0} == 1 ]]; then
      if recover_upgrade; then echo 'ROLLBACK: previous backend healthy; requested deployment FAILED.' >&2;
      else echo 'RECOVERY BLOCKED/FAILED: service/release retained for review; database never restored.' >&2; fi
    fi
    if [[ -L $link && $(readlink "$link") == "$release" ]]; then unlink "$link"; fi
    [[ ${successful-0} == 1 || $result != 0 ]] || result=1
    exit "$result"
  fi
  if [[ $successful != 1 && -L $current && $(readlink "$current") == "$release" ]]; then
    printf 'Deployment failed at stage=%s exit=%s.\n' "$deployment_stage" "$result" >&2
    local property value
    for property in ActiveState SubState Result ExecMainCode ExecMainStatus; do
      value=$(timeout 5s systemctl show "$service" -p "$property" --value 2>/dev/null) || value=unavailable
      [[ $value =~ ^[A-Za-z0-9_-]+$ ]] || value=suppressed
      printf 'Startup status %s=%s\n' "$property" "$value" >&2
    done
    if [[ ${resume-0} == 1 && -n ${attempt_since-} ]]; then
      timeout --kill-after=2s 10s python3 -I -B "${inspection_helper:-$upload/inspect_staging_failure.py}" --startup-failure --since "$attempt_since" --commit "$commit" --sha256 "$expected" >&2 || echo 'Startup journal classification unavailable; raw output suppressed.' >&2
    fi
    echo 'Recovery: stopping only northtrade.service. Database will not be restored or changed by recovery.' >&2
    if timeout 45s systemctl stop "$service" >/dev/null 2>&1 &&
       [[ $(systemctl show "$service" -p MainPID --value) == 0 ]] &&
       [[ $(systemctl show "$service" -p ActiveState --value) =~ ^(inactive|failed)$ ]]; then
      unlink "$current"
      echo 'Service stopped; current symlink removed. Release, backup and database retained for review.' >&2
    else
      echo 'STOP COULD NOT BE CONFIRMED: current remains in place. Operator intervention required.' >&2
    fi
  fi
  if [[ -L $link && $(readlink "$link") == "$release" ]]; then unlink "$link"; fi
  [[ $result == 0 || $successful != 1 ]] || result=1
  exit "$result"
}

check_reference_origin() {
  local attempt
  for attempt in 1 2 3; do
    if curl --silent --fail --connect-timeout 2 --max-time 5 --output /dev/null \
      https://vmi3456682.contaboserver.net/api/health 2>/dev/null; then
      echo 'SNPVars origin reachability: PASS'
      return 0
    fi
    if (( attempt < 3 )); then sleep 2; fi
  done
  return 1
}

probe() {
  local url=$1 label=$2 count=$3 code=000 attempt
  for ((attempt=1; attempt<=count; attempt++)); do
    if code=$(curl --silent --connect-timeout 2 --max-time 5 --max-filesize 4096 --output "$work/body" --dump-header "$work/headers" --write-out '%{http_code}' "$url" 2>/dev/null) &&
       [[ $code == 200 ]] && grep -iq '^cache-control:.*no-store' "$work/headers" &&
       python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1])) == {"status":"UP"} else 1)' "$work/body" >/dev/null 2>&1 &&
       systemctl is-active --quiet "$service"; then
      printf '%s health: PASS (attempt %s)\n' "$label" "$attempt"
      return 0
    fi
    if (( attempt < count )); then sleep 2; fi
  done
  [[ $code =~ ^[0-9]{3}$ ]] || code=000
  printf 'FAIL stage=%s last_http=%s reason=readiness_contract_or_service_state_failed; body and headers suppressed.\n' "$deployment_stage" "$code" >&2
  return 1
}

backup_database() {
  backup_dir=/var/backups/northtrade
  if [[ ! -e $backup_dir && ! -L $backup_dir ]]; then install -d -o root -g root -m 0700 "$backup_dir"; fi
  [[ -d $backup_dir && ! -L $backup_dir && $(stat -c %u "$backup_dir") == 0 && $(stat -c %a "$backup_dir") == 700 ]] || fail 'Backup directory must be root-owned 0700.'
  backup=$backup_dir/${1}-$commit-$(date -u +%Y%m%dT%H%M%SZ).sql
  [[ ! -e $backup && ! -e $backup.partial ]] || fail 'Backup pathname already exists.'
  timeout --kill-after=5s 60s mysqldump --no-defaults --protocol=SOCKET --socket=/run/mysqld/mysqld.sock --user=root --single-transaction --routines --events --triggers --hex-blob --no-tablespaces --set-gtid-purged=OFF --databases northtrade_staging > "$backup.partial" 2>"$work/backup-error" || {
    python3 -B "$validator" --classify-backup-error < "$work/backup-error"
    fail 'Database backup failed; service was not started. No extra privileges will be granted automatically.'
  }
  [[ -s $backup.partial ]] || fail 'Backup was empty.'
  chmod 0600 "$backup.partial"
  mv -T "$backup.partial" "$backup"
  sha256sum "$backup" > "$backup.sha256"
  echo 'Protected pre-start staging database backup: complete (not restore-tested).'
}

install_candidate() {
  install -d -o root -g northtrade -m 0750 "$release"
  install -o root -g northtrade -m 0440 "$upload/app.jar" "$release/app.jar"
  printf '%s  app.jar\n' "$expected" > "$release/SHA256SUMS"
  printf 'commit=%s\nci_run_id=%s\njar_sha256=%s\n' "$commit" "$ci_run_id" "$expected" > "$release/DEPLOYMENT.txt"
  chown root:northtrade "$release/SHA256SUMS" "$release/DEPLOYMENT.txt"
  chmod 0440 "$release/SHA256SUMS" "$release/DEPLOYMENT.txt"
}

main() {
  [[ $EUID == 0 && ( $# == 5 || $# == 6 ) && ( $1 == --approved-first-deployment || $1 == --approved-resume || $1 == --approved-upgrade || $1 == --approved-rollback ) ]] || fail 'Explicit deployment/resume invocation and root privileges required.'
  configuration_transaction=${6-}
  [[ -z $configuration_transaction || ( $1 == --approved-upgrade && $configuration_transaction =~ ^[0-9a-f]{32}$ ) ]] || fail 'Optional configuration transaction requires upgrade mode and a valid ID.'
  resume=0
  upgrade=0
  rollback=0
  transaction_started=0
  candidate_start_attempted=0
  [[ $1 != --approved-upgrade && $1 != --approved-rollback ]] || upgrade=1
  [[ $1 != --approved-rollback ]] || rollback=1
  [[ $1 != --approved-resume ]] || resume=1
  upload=$2
  [[ $upload =~ ^/tmp/northtrade-upload\.[A-Za-z0-9]{8}$ ]] || fail 'Invalid upload directory.'
  commit=$3
  expected=$4
  ci_run_id=$5
  [[ $commit =~ ^[0-9a-f]{40}$ && $expected =~ ^[0-9a-f]{64}$ ]] || fail 'Invalid commit/checksum.'
  [[ $ci_run_id == unspecified || $ci_run_id =~ ^[0-9]+$ ]] || fail 'Invalid CI run ID.'
  [[ -n ${SUDO_USER-} && $SUDO_USER != root && $SUDO_USER != northtrade ]] || fail 'Run via sudo from the authorized deployment account.'
  export PATH=/usr/sbin:/usr/bin:/sbin:/bin
  base=/opt/northtrade
  release=$base/releases/$commit
  installed=0
  [[ ${BASH_SOURCE[0]} != /usr/local/libexec/northtrade/deploy-staging-backend-remote.sh ]] || installed=1
  inspection_helper=$upload/inspect_staging_failure.py
  [[ $installed == 0 ]] || inspection_helper=/usr/local/libexec/northtrade/inspect_staging_failure.py
  release_helper=$upload/backend_release.py
  [[ $installed == 0 ]] || release_helper=/usr/local/libexec/northtrade/backend_release.py
  current=$base/current
  service=northtrade.service
  environment=/etc/northtrade/staging.env
  for tool in systemctl systemd-run runuser flock sha256sum curl python3 mysql mysqldump timeout install stat readlink ss; do
    command -v "$tool" >/dev/null || fail "Required command unavailable: $tool"
  done
  if [[ ${NORTHTRADE_LOCK_HELD-} == 1 && $installed == 1 ]]; then
    python3 -I -B -c 'import os,stat; a=os.fstat(9); b=os.stat("/run/lock/northtrade-deploy.lock"); assert stat.S_ISREG(a.st_mode) and a.st_uid==0 and (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)' || fail 'Invalid inherited operation lock.'
  else
    exec 9>/run/lock/northtrade-deploy.lock
  fi
  flock -n 9 || fail 'Another North Trade deployment is in progress.'
  if [[ $installed == 1 ]]; then python3 -I -B /usr/local/libexec/northtrade/staging_operation.py || fail 'Durable operation reservation mismatch.';
  elif [[ -e /var/lib/northtrade-deploy/active-operation.json ]]; then fail 'Unified staging operation is reserved; legacy bootstrap/deployment cannot bypass it.'; fi
  [[ -d $upload && ! -L $upload ]] || fail 'Upload must be a real private directory.'
  upload_owner=$(id -u "$SUDO_USER")
  [[ $installed == 0 ]] || upload_owner=0
  [[ $(stat -c %u "$upload") == "$upload_owner" ]] || fail 'Unexpected upload owner.'
  [[ $(stat -c %a "$upload") == 700 ]] || fail 'Upload directory must be private (0700).'
  if (( rollback )); then
    stage rollback_selection
    selection=$(timeout 30s python3 -I -B "$release_helper" rollback-target) || fail 'Previous release rollback is unavailable or incompatible.'
    mapfile -t selected <<< "$selection"
    [[ ${#selected[@]} == 3 && ${selected[0]} =~ ^[0-9a-f]{40}$ && ${selected[1]} =~ ^[0-9a-f]{64}$ && ( ${selected[2]} == unspecified || ${selected[2]} =~ ^[0-9]+$ ) ]] || fail 'Invalid protected rollback metadata.'
    commit=${selected[0]}; expected=${selected[1]}; ci_run_id=${selected[2]}
    release=$base/releases/$commit
    printf 'Previous release selected: %s\n' "$commit"
  fi
  if (( ! resume && ! rollback )); then
    [[ -f $upload/app.jar && ! -L $upload/app.jar ]] || fail 'Uploaded JAR must be a regular file.'
    [[ $(stat -c %u "$upload/app.jar") == "$upload_owner" ]] || fail 'Unexpected uploaded JAR owner.'
    printf '%s  %s\n' "$expected" "$upload/app.jar" | sha256sum --check --status || fail 'Transferred JAR checksum mismatch.'
    echo 'Transferred JAR checksum: PASS'
  fi
  check_reference_origin || fail 'Existing SNPVars origin is not reachable; do not begin deployment.'
  id northtrade >/dev/null
  [[ $(systemctl show "$service" -p LoadState --value) == loaded ]] || fail 'Existing systemd unit is not loaded.'
  [[ $(systemctl show "$service" -p Id --value) == northtrade.service ]] || fail 'The unit is an unexpected alias.'
  boot_state=$(systemctl show "$service" -p UnitFileState --value)
  if [[ $boot_state != enabled ]]; then echo 'NOTE: northtrade.service is not enabled for reboot startup; no enablement change performed.'; fi
  [[ $(systemctl show "$service" -p NeedDaemonReload --value) == no ]] || fail 'Unit changes are not loaded; review them before deployment.'
  [[ $(systemctl show "$service" -p User --value) == northtrade ]] || fail 'Service must run as northtrade.'
  [[ $(systemctl show "$service" -p Type --value) =~ ^(simple|exec)$ ]] || fail 'Expected a direct simple/exec Java service.'
  unit_exec=$(systemctl show "$service" -p ExecStart --value)
  java_executable=$(select_java_executable "$unit_exec") || fail 'Expected one approved Java executable with exactly -jar /opt/northtrade/current/app.jar and no extra arguments.'
  unset unit_exec
  [[ -z $(systemctl show "$service" -p Environment --value) ]] || fail 'Additional unit Environment overrides need private review first.'
  [[ -z $(systemctl show "$service" -p PassEnvironment --value) ]] || fail 'Unit PassEnvironment needs review first.'
  [[ -z $(systemctl show "$service" -p UnsetEnvironment --value) ]] || fail 'Unit UnsetEnvironment needs review first.'
  working_directory=$(systemctl show "$service" -p WorkingDirectory --value)
  validate_working_directory "$working_directory" || fail 'Unexpected service working directory.'
  if [[ $working_directory == /var/lib/northtrade ]]; then
    for directory in /var /var/lib; do
      [[ -d $directory && ! -L $directory && $(stat -c %u "$directory") == 0 ]] || fail 'State ancestors must be real root-owned directories.'
      if runuser -u northtrade -- test -w "$directory"; then fail 'Service can replace its state directory.'; fi
    done
    [[ -d $working_directory && ! -L $working_directory ]] || fail 'Expected an existing real North Trade state directory.'
    state_owner=$(stat -c %u "$working_directory")
    [[ $state_owner == 0 || $state_owner == "$(id -u northtrade)" ]] || fail 'Unexpected state directory owner.'
    state_mode=$(stat -c %a "$working_directory")
    (( (8#$state_mode & 0022) == 0 )) || fail 'State directory must not be group/world writable.'
  fi
  for config_root in "$base" "$working_directory"; do
    for path in "$config_root"/application*.properties "$config_root"/application*.yml "$config_root"/application*.yaml "$config_root"/config "$config_root"/.private "$config_root"/backend/.private; do
      [[ ! -e $path && ! -L $path ]] || fail 'Unexpected external configuration location requires private review.'
    done
  done
  unit_env=$(systemctl show "$service" -p EnvironmentFiles --value)
  [[ $unit_env == '/etc/northtrade/staging.env (ignore_errors=no)' ]] || fail 'Expected the mandatory staging EnvironmentFile only.'
  unset unit_env
  if (( upgrade )); then
    [[ -L $current ]] || fail 'Upgrade requires an existing active release symlink.'
    previous_release=$(readlink -e "$current") || fail 'Current release is missing.'
    [[ $previous_release == "$base/releases/"* && ${previous_release##*/} =~ ^[0-9a-f]{40}$ ]] || fail 'Unexpected current release path.'
    [[ $previous_release != "$release" || ( -n $configuration_transaction && -n ${NORTHTRADE_OPERATION-} ) ]] || fail 'Requested commit is already current; no restart or overwrite performed.'
    [[ $(systemctl show "$service" -p ActiveState --value) == active ]] || fail 'Upgrade requires the current backend to be active; review a failed deployment first.'
  else
    case $(systemctl show "$service" -p ActiveState --value) in inactive|failed) ;; *) fail 'Service is already running or transitioning; this is a first-deployment procedure.' ;; esac
    [[ $(systemctl show "$service" -p MainPID --value) == 0 ]] || fail 'Service still has a process.'
    [[ ! -e $current && ! -L $current ]] || fail 'A current release already exists; do not overwrite it with this first-deployment procedure.'
    [[ -z $(ss -H -ltn '( sport = :8082 )') ]] || fail 'Port 8082 is already in use; no process will be stopped automatically.'
  fi
  java_resolved=$(readlink -e "$java_executable") || fail 'Approved Java executable does not resolve.'
  [[ -f $java_resolved && -x $java_resolved && $(stat -c %u "$java_resolved") == 0 ]] || fail 'Java must resolve to a root-owned executable file.'
  java_mode=$(stat -c %a "$java_resolved")
  (( (8#$java_mode & 0022) == 0 )) || fail 'Java executable must not be group/world writable.'
  java_parent=$(dirname "$java_resolved")
  while :; do
    [[ $(stat -c %u "$java_parent") == 0 ]] || fail 'Java executable ancestors must be root-owned.'
    if runuser -u northtrade -- test -w "$java_parent"; then fail 'Service can replace the Java executable or an ancestor.'; fi
    [[ $java_parent != / ]] || break
    java_parent=$(dirname "$java_parent")
  done
  runuser -u northtrade -- test -x "$java_executable" || fail 'Service cannot execute the selected Java.'
  java_version_output=$(timeout 10s "$java_executable" -version 2>&1) || fail 'Could not verify the selected Java version.'
  grep -Eq 'version "21([.\"]|$)' <<< "$java_version_output" || fail 'The actual service executable must report Java 21.'
  unset java_version_output
  [[ -f $environment && ! -L $environment && $(stat -c %u "$environment") == 0 ]] || fail 'Environment file must be an existing root-owned regular file.'
  case $(stat -c %a "$environment") in 400|440|600|640) ;; *) fail 'Environment file permissions must be 0400/0440/0600/0640.' ;; esac
  env_group=$(stat -c %G "$environment")
  [[ $env_group == root || $env_group == northtrade ]] || fail 'Environment file group must be root or northtrade.'
  if runuser -u northtrade -- test -w "$environment"; then fail 'Service user can modify its environment file.'; fi
  for directory in /etc /etc/northtrade; do
    [[ -d $directory && ! -L $directory && $(stat -c %u "$directory") == 0 ]] || fail 'Configuration ancestors must be real root-owned directories.'
    if runuser -u northtrade -- test -w "$directory"; then fail 'Service user can replace private configuration.'; fi
  done
  # Protect all release ancestors; do not chown an existing directory or touch another app.
  for directory in /opt "$base" "$base/releases"; do
    if [[ ! -e $directory && ! -L $directory ]]; then
      (( ! resume && ! upgrade )) || fail 'Resume/upgrade requires existing release ancestors.'
      install -d -o root -g northtrade -m 0750 "$directory"; fi
    [[ -d $directory && ! -L $directory && $(stat -c %u "$directory") == 0 ]] || fail 'Release ancestors must be real root-owned directories.'
    if runuser -u northtrade -- test -w "$directory"; then fail 'Service user can modify a release ancestor.'; fi
  done
  if (( ! resume && ! upgrade )); then
    [[ ! -e $release && ! -L $release ]] || fail 'Release directory already exists; retain it and review recovery separately.'
  fi
  if [[ $installed == 1 ]]; then work=$(mktemp -d /var/lib/northtrade-deploy/backend.XXXXXXXX);
  else work=$(mktemp -d /run/northtrade-deploy.XXXXXXXX); fi
  printf 'Protected deployment transaction: %s\n' "$work"
  link=$base/.current-$commit-$$
  successful=0
  trap cleanup EXIT
  trap 'report_error "$?" "$LINENO"' ERR
  trap 'exit 130' INT
  trap 'exit 143' TERM
  trap 'exit 129' HUP
  # Let systemd interpret its own EnvironmentFile syntax; do not source it or print its values.
  # This future preflight starts only a short-lived Python validation unit, never the app.
  if (( ! resume )); then
    stage runtime_configuration
    validator=$upload/staging_backend_checks.py
    [[ $installed == 0 ]] || validator=/usr/local/libexec/northtrade/staging_backend_checks.py
    [[ -f $validator && ! -L $validator && $(stat -c %u "$validator") == "$upload_owner" ]] || fail 'Shared runtime validator is missing or has an unexpected owner/type.'
    config_check=$(cat "$validator")
    runtime_result=0
    timeout --kill-after=5s 20s systemd-run --quiet --wait --pipe --collect --expand-environment=no --property=RuntimeMaxSec=15s --property=TimeoutStopSec=5s --property="EnvironmentFile=$environment" --property=User=northtrade /usr/bin/python3 -I -c "$config_check" --runtime >"$work/config-check-output" 2>&1 || runtime_result=$?
    unset config_check
    python3 -B "$validator" --redact-runtime-report < "$work/config-check-output" || fail 'Native runtime probe failed to produce a safe diagnostic report.'
    (( runtime_result == 0 )) || fail 'Staging runtime validation failed; variable/rule diagnostics above contain no values.'
    echo 'Staging target/configuration preflight: PASS (values suppressed).'
  fi
  # Require passwordless LOCAL ROOT SOCKET authentication; never use staging.env as a shell script.
  stage database_preflight
  mysql_options=(--no-defaults --protocol=SOCKET --socket=/run/mysqld/mysqld.sock --user=root --connect-timeout=5)
  schema_exists=$(timeout 10s mysql "${mysql_options[@]}" --batch --skip-column-names --execute="SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='northtrade_staging';" 2>"$work/mysql-error") || fail 'Root socket database inspection unavailable; stop and agree a protected backup-access method.'
  [[ $schema_exists == 1 ]] || fail 'Dedicated staging database does not exist.'
  database_version=$(timeout 10s mysql "${mysql_options[@]}" --batch --skip-column-names --execute='SELECT VERSION();' 2>"$work/mysql-error") || fail 'Could not verify MySQL version.'
  python3 -c 'import re,sys; v=sys.argv[1]; m=re.match(r"(\d+)\.(\d+)\.(\d+)",v); sys.exit(0 if m and "mariadb" not in v.lower() and tuple(map(int,m.groups())) >= (8,0,16) else 1)' "$database_version" || fail 'MySQL 8.0.16+ is required; MariaDB is not accepted.'
  unset database_version
  table_count=$(timeout 10s mysql "${mysql_options[@]}" --batch --skip-column-names --execute="SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='northtrade_staging';" 2>"$work/mysql-error") || fail 'Could not inspect staging schema.'
  if (( ! upgrade )); then
    [[ $table_count == 0 ]] || fail 'Staging database is not empty. Migration state/data must be reviewed before a first deployment.'
  fi
  if (( upgrade )); then
    stage release_installation
    if [[ -e $release || -L $release ]]; then
      timeout 30s python3 -I -B "$release_helper" verify-release --candidate "$release" --sha256 "$expected" || fail 'Existing immutable release cannot be reused.'
    else
      (( ! rollback )) || fail 'Previous release must already exist.'
      install_candidate
    fi
    stage upgrade_migration_preflight
    timeout 30s python3 -I -B "$release_helper" prepare --work "$work" --previous "$previous_release" --candidate "$release" --sha256 "$expected" --ci-run-id "$ci_run_id" || fail 'Migration compatibility preflight failed; running backend unchanged.'
    probe http://127.0.0.1:8082/api/health current-local 3 || fail 'Existing backend is not ready; upgrade not started.'
    transaction_started=1
    stage stop_previous_backend
    timeout 45s systemctl stop "$service" >"$work/stop-output" 2>&1 || fail 'Could not stop the previous North Trade backend.'
    [[ $(systemctl show "$service" -p MainPID --value) == 0 && -z $(ss -H -ltn '( sport = :8082 )') ]] || fail 'Previous backend stop/port release not confirmed.'
    stage database_backup
    backup_database pre-upgrade
  elif (( resume )); then
    stage retained_release_and_backup
    timeout --kill-after=5s 60s python3 -I -B "${inspection_helper:-$upload/inspect_staging_failure.py}" --verify-resume --commit "$commit" --sha256 "$expected" --ci-run-id "$ci_run_id" || fail 'Retained release/backup verification failed; nothing activated.'
  else
    stage database_backup
    backup_database pre-first
    stage release_installation
    install_candidate
  fi
  stage release_verification
  (cd "$release" && sha256sum --check --status SHA256SUMS) || fail 'Installed JAR checksum mismatch.'
  [[ $(stat -c %U:%G:%a "$release/app.jar") == root:northtrade:440 ]] || fail 'Unexpected JAR ownership/permissions.'
  runuser -u northtrade -- test -r "$release/app.jar" || fail 'Service cannot read the JAR.'
  if runuser -u northtrade -- test -w "$release/app.jar"; then fail 'Service can modify the JAR.'; fi
  if runuser -u northtrade -- test -w "$release"; then fail 'Service can replace release files.'; fi
  if (( upgrade )); then
    stage configuration_activation
    configuration_command activate || fail 'Atomic configuration activation failed; no candidate started.'
    stage before_activation_state
    timeout 30s python3 -I -B "$release_helper" rollback-check --work "$work" --candidate-not-started || fail 'Migration/configuration state changed before activation; no candidate started.'
  fi
  stage atomic_activation
  attempt_since=$(date +%s)
  ln -s "$release" "$link"
  mv -Tf -- "$link" "$current"
  [[ $(readlink "$current") == "$release" ]] || fail 'Atomic activation failed.'
  reset_failed_if_needed
  stage systemd_start
  configuration_command mark-started || fail 'Could not record coordinated configuration startup.'
  candidate_start_attempted=1
  service_command start --no-block
  stage local_health
  probe http://127.0.0.1:8082/api/health local 20 || fail 'Local readiness did not pass within bounded retries.'
  stage public_health
  probe "https://trade.northgenetics.org/api/health?deployment=$commit&probe=$(date +%s)" public 12 || fail 'Public readiness did not pass within bounded retries.'
  stage flyway_verification
  if (( ! upgrade )); then
    # First deployments can include later versioned migrations too; validate against the JAR.
    timeout 30s python3 -I -B "$release_helper" check-migrations --candidate "$release" || fail 'Target Flyway verification failed.'
  fi
  stage final_verification
  [[ $(readlink "$current") == "$release" ]] || fail 'Active symlink changed unexpectedly.'
  (cd "$release" && sha256sum --check --status SHA256SUMS)
  check_reference_origin || fail 'SNPVars origin reachability check failed after deployment.'
  if (( upgrade )); then
    configuration_command commit || fail 'Coordinated configuration verification/commit failed.'
    timeout 30s python3 -I -B "$release_helper" finish --work "$work" || fail 'Target migration/state verification failed.'
  fi
  successful=1
  printf 'SUCCESS: commit=%s ci_run_id=%s service=%s jar=%s\n' "$commit" "$ci_run_id" "$service" "$release/app.jar"
  systemctl show "$service" -p ActiveState -p SubState -p MainPID
  if [[ -n $configuration_transaction ]]; then echo 'Explicitly approved staging environment replaced; no frontend/AWS/other-service changes.';
  else echo 'No frontend deployment, credentials, AWS settings or other application services were changed.'; fi
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  main "$@"
fi
