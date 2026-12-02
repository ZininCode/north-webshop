#!/usr/bin/env bash
# Transfer an existing CI artifact; never build application code here.
set -euo pipefail
umask 077

fail() { printf '%s\n' "$1" >&2; exit 1; }
usage() {
  cat <<'HELP'
Usage: bash script/deploy-staging-backend.sh [options] ARTIFACT

ARTIFACT is a backend-<full-commit>.zip downloaded from CI, or an executable JAR.
  --commit SHA             Full lowercase commit SHA; inferred from a standard ZIP name if omitted
  --sha256 HASH            Independently trusted JAR digest; required for a raw JAR
  --ci-run-id ID           CI provenance recorded in release metadata (optional)
  --ssh-target USER@HOST   Default: nz@vmi3456682.contaboserver.net
  --check-only            Validate locally and print the plan; no SSH or deployment
  --non-interactive       Use sudo -n and no SSH TTY (for a future approved CD caller)
  --env-file PATH         Optional private configuration replacement (upgrade mode only)
  --ssh-key PATH          Dedicated private key outside Git (restricted mode)
  --known-hosts PATH      Independently pinned host-key file outside Git (restricted mode)
  --restricted-ssh        Use the provisioned forced-command protocol; never upload helper code
  --upgrade               Deploy a subsequent release, preserving current database/configuration
  --rollback              Restore the previous compatible successful release (no ARTIFACT argument)
  --yes                   Authorize deployment without a confirmation prompt
  --help                  Show help

Without --yes, a terminal confirmation is required before SSH. With --yes, no confirmation is asked.
Sudo prompts directly in the remote terminal. No credentials are collected by this script.
Default: FIRST deployment. --upgrade supports an existing healthy release; --rollback uses protected VPS transaction metadata.
HELP
}
commit= expected= ci_run_id=unspecified
target=nz@vmi3456682.contaboserver.net
artifact=
authorized=0
check_only=0
non_interactive=0
mode=first
restricted_ssh=0
ssh_key=
target_explicit=0
known_hosts=
operation_id=
env_file=
configuration_transaction=
configuration_completed=0
while (( $# )); do
  case $1 in
    --commit|--sha256|--ci-run-id|--ssh-target|--env-file|--ssh-key|--known-hosts|--operation-id)
      (( $# >= 2 )) || fail 'Option requires a value.'
      case $1 in
        --commit) commit=$2 ;; --sha256) expected=$2 ;; --ci-run-id) ci_run_id=$2 ;;
        --ssh-target) target=$2; target_explicit=1 ;; --env-file) env_file=$2 ;; --ssh-key) ssh_key=$2 ;; --known-hosts) known_hosts=$2 ;; --operation-id) operation_id=$2 ;;
      esac
      shift 2 ;;
    --upgrade|--rollback)
      [[ $mode == first ]] || fail 'Choose only one deployment mode.'
      mode=${1#--}; shift ;;
    --restricted-ssh) restricted_ssh=1; non_interactive=1; shift ;;
    --yes) authorized=1; shift ;;
    --check-only) check_only=1; shift ;;
    --non-interactive) non_interactive=1; shift ;;
    --help|-h) usage; exit 0 ;;
    --*) fail 'Unknown option; use --help.' ;;
    *) [[ -z $artifact ]] || fail 'Supply exactly one artifact.'; artifact=$1; shift ;;
  esac
done
if (( restricted_ssh && ! target_explicit )); then target=northtrade-config@vmi3456682.contaboserver.net; fi
if [[ -n $env_file && $restricted_ssh == 0 && $check_only == 0 ]]; then fail 'Configuration replacement requires --restricted-ssh.'; fi
if [[ -n $env_file && $mode != upgrade ]]; then fail '--env-file is supported with --upgrade; bootstrap and explicit artifact rollback preserve their original configuration rules.'; fi
if [[ $mode == rollback ]]; then
  [[ -z $artifact && -z $commit && -z $expected && $ci_run_id == unspecified ]] || fail 'Rollback selects its retained artifact/provenance on the VPS; do not supply artifact/commit/checksum/run ID.'
  commit=0000000000000000000000000000000000000000
  expected=0000000000000000000000000000000000000000000000000000000000000000
else
  [[ -n $artifact && -f $artifact ]] || fail 'Artifact file is required and must exist.'
  if [[ $(basename -- "$artifact") =~ ^backend-([0-9a-f]{40})\.zip$ ]]; then
    named_commit=${BASH_REMATCH[1]}
    [[ -z $commit || $commit == "$named_commit" ]] || fail 'ZIP filename and supplied commit disagree.'
    commit=$named_commit
  fi
  [[ $commit =~ ^[0-9a-f]{40}$ ]] || fail 'Supply a full lowercase commit SHA or a standard backend-<sha>.zip filename.'
  [[ -z $expected || $expected =~ ^[0-9a-f]{64}$ ]] || fail 'Invalid SHA-256.'
  [[ $ci_run_id == unspecified || $ci_run_id =~ ^[0-9]+$ ]] || fail 'Invalid CI run ID.'
fi
[[ $target =~ ^[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'Invalid USER@HOST SSH target.'
if (( restricted_ssh )) && [[ $mode != rollback && $ci_run_id == unspecified ]]; then fail 'Restricted deployments require the verified --ci-run-id.'; fi
if (( non_interactive && ! authorized )); then
  fail '--non-interactive requires explicit deployment authorization with --yes.'
fi
for tool in bash python3 sha256sum mktemp; do command -v "$tool" >/dev/null || fail "Required local command unavailable: $tool"; done
procedure_dir=$(cd -- "$(dirname -- "$0")" && pwd)
config_transport=()
[[ -z $operation_id || ( $restricted_ssh == 1 && $operation_id =~ ^[0-9a-f]{32}$ ) ]] || fail 'Operation ID requires restricted SSH and a valid ID.'
[[ -z $operation_id ]] || config_transport+=(--operation-id "$operation_id")
[[ -z $ssh_key ]] || config_transport+=(--ssh-key "$ssh_key")
[[ -z $known_hosts ]] || config_transport+=(--known-hosts "$known_hosts")
remote_script=$procedure_dir/deploy-staging-backend-remote.sh
bash -n "$remote_script"
[[ -f $procedure_dir/staging_backend_checks.py ]] || fail 'Missing shared preflight validator.'
workspace=$(mktemp -d /tmp/northtrade-deploy-local.XXXXXXXX)
cleanup_local() {
  local result=$?
  if [[ -n $configuration_transaction && $configuration_completed == 0 ]]; then
    python3 -B "$procedure_dir/manage_staging_config.py" --abort "$configuration_transaction" --ssh-target "$target" "${config_transport[@]}" --yes >/dev/null || echo 'Protected configuration cleanup needs operator review; applied configuration was not blindly restored.' >&2
  fi
  rm -f -- "$workspace/app.jar" "$workspace/digest"
  rmdir -- "$workspace"
  return "$result"
}
trap cleanup_local EXIT
if [[ $mode != rollback ]]; then
# Parse only the two expected ZIP entries. Never trust extractall, filenames or manifest paths.
python3 - "$artifact" "$workspace" "$expected" <<'PY'
import hashlib,re,shutil,sys,zipfile
from pathlib import Path
artifact,work=map(Path,sys.argv[1:3]); supplied=sys.argv[3]
def fail(message):
    print(message,file=sys.stderr);sys.exit(1)
def copy_checked(source,destination):
    with destination.open('xb') as out: shutil.copyfileobj(source,out)
try:
    if artifact.suffix=='.zip':
        with zipfile.ZipFile(artifact) as z:
            entries=z.infolist()
            if len(entries)!=2 or len({e.filename for e in entries})!=2: fail('Expected exactly a JAR and SHA256SUMS in the ZIP.')
            if any(not re.fullmatch(r'(?:SHA256SUMS|[A-Za-z0-9][A-Za-z0-9._-]*\.jar)',e.filename) for e in entries): fail('Unexpected archive entry.')
            if any(e.is_dir() or e.file_size>256*1024*1024 or ((e.external_attr>>16)&0o170000) not in (0,0o100000) for e in entries): fail('Unsafe archive entry.')
            if 'SHA256SUMS' not in z.namelist() or z.getinfo('SHA256SUMS').file_size>4096: fail('Invalid checksum manifest.')
            match=re.fullmatch(r'([0-9a-f]{64}) [ *]([A-Za-z0-9][A-Za-z0-9._-]*\.jar)\n?',z.read('SHA256SUMS').decode('ascii'))
            if not match or match[2] not in z.namelist(): fail('Invalid checksum manifest.')
            digest=match[1]
            if supplied and supplied!=digest: fail('Manifest disagrees with independently supplied checksum.')
            with z.open(match[2]) as source: copy_checked(source,work/'app.jar')
    elif artifact.suffix=='.jar' and supplied:
        digest=supplied
        with artifact.open('rb') as source: copy_checked(source,work/'app.jar')
    else: fail('Use a CI ZIP, or a JAR with --commit and --sha256.')
    with (work/'app.jar').open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=digest: fail('Artifact checksum mismatch.')
    with zipfile.ZipFile(work/'app.jar') as jar:
        if sum(e.file_size for e in jar.infolist())>512*1024*1024: fail('JAR expanded size exceeds the inspection limit.')
        if jar.testzip() is not None: fail('JAR archive integrity check failed.')
        attrs=dict(line.split(': ',1) for line in jar.read('META-INF/MANIFEST.MF').decode().splitlines() if ': ' in line)
        if attrs.get('Main-Class')!='org.springframework.boot.loader.launch.JarLauncher' or attrs.get('Start-Class')!='nz.webshop.WebshopApplication': fail('Not the expected executable North Trade JAR.')
        if 'BOOT-INF/classes/nz/webshop/health/HealthController.class' not in jar.namelist(): fail('Artifact lacks the required readiness endpoint.')
    (work/'digest').write_text(digest)
except (OSError,ValueError,KeyError,UnicodeError,zipfile.BadZipFile,RuntimeError):
    fail('Artifact could not be verified; no deployment attempted.')
PY
expected=$(cat "$workspace/digest")
fi
if [[ $mode == rollback ]]; then
  printf 'Target: %s\nRollback: previous successful release selected from protected VPS metadata.\n' "$target"
else
  printf 'Target: %s\nCommit: %s\nCI run: %s\nJAR SHA-256: %s\n' "$target" "$commit" "$ci_run_id" "$expected"
fi
printf 'Backend mode: %s; northtrade.service, /opt/northtrade/, northtrade_staging.\n' "$mode"
if [[ -n $env_file ]]; then
  python3 -B "$procedure_dir/manage_staging_config.py" --env-file "$env_file" --check-only
fi
if (( check_only )); then echo 'Local validation PASS. No network connection or deployment performed.'; exit 0; fi
for tool in ssh scp; do command -v "$tool" >/dev/null || fail "Required local command unavailable: $tool"; done
if (( ! authorized )); then
  [[ -t 0 && -t 1 ]] || fail 'Run in a WSL terminal for confirmation/sudo, or explicitly use noninteractive options.'
  printf 'Deploy this backend to the displayed target? [y/N]: ' > /dev/tty
  read -r answer < /dev/tty || fail 'Confirmation was not received.'
  [[ $answer == y || $answer == Y || $answer == yes || $answer == YES ]] || fail 'Deployment cancelled.'
fi
if (( ! non_interactive )); then
  [[ -t 0 && -t 1 ]] || fail 'Interactive sudo needs a WSL terminal; for future CD use --yes --non-interactive.'
fi
if [[ -n $env_file ]]; then
  # Stdin-only transfer to the fixed installed helper; never SCP private configuration.
  configuration_transaction=$(python3 -B "$procedure_dir/manage_staging_config.py" --env-file "$env_file" --prepare --ssh-target "$target" "${config_transport[@]}" --yes)
  [[ -z $configuration_transaction || $configuration_transaction =~ ^[0-9a-f]{32}$ ]] || fail 'Invalid prepared configuration transaction.'
fi
ssh_options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=3)
if (( restricted_ssh )); then
  pin_options=()
  [[ -z $ssh_key ]] || pin_options+=(--ssh-key "$ssh_key")
  [[ -z $known_hosts ]] || pin_options+=(--known-hosts "$known_hosts")
  pinned=$(python3 -B "$procedure_dir/staging_ssh.py" "${pin_options[@]}") || fail 'Dedicated SSH key/host pin validation failed.'
  mapfile -t ssh_options <<< "$pinned"
  protocol_prefix=
  [[ -z $operation_id ]] || protocol_prefix="nt-operation $operation_id "
  if [[ $mode == rollback ]]; then
    ssh -T "${ssh_options[@]}" "$target" "${protocol_prefix}nt-rollback"
  else
    size=$(stat -c %s "$workspace/app.jar")
    response=$(ssh -T "${ssh_options[@]}" "$target" "${protocol_prefix}nt-upload $commit $expected $ci_run_id $size" < "$workspace/app.jar")
    ticket=$(python3 -c 'import json,re,sys; v=json.loads(sys.argv[1]); t=v.get("ticket",""); assert v.get("status")=="uploaded" and re.fullmatch("[0-9a-f]{32}",t); print(t)' "$response") || fail 'Invalid restricted upload response.'
    command="${protocol_prefix}nt-deploy $ticket"
    [[ -z $configuration_transaction ]] || command+=" $configuration_transaction"
    ssh -T "${ssh_options[@]}" "$target" "$command"
  fi
  configuration_completed=1
  exit 0
fi
# This proves SSH authentication only; sudo will be checked by the actual invocation below.
ssh "${ssh_options[@]}" "$target" 'id -u >/dev/null'
upload=$(ssh "${ssh_options[@]}" "$target" 'umask 077; mktemp -d /tmp/northtrade-upload.XXXXXXXX')
[[ $upload =~ ^/tmp/northtrade-upload\.[A-Za-z0-9]{8}$ ]] || fail 'Unexpected remote upload path.'
if [[ $mode != rollback ]]; then scp "${ssh_options[@]}" "$workspace/app.jar" "$target:$upload/app.jar"; fi
scp "${ssh_options[@]}" "$remote_script" "$target:$upload/deploy-staging-backend-remote.sh"
scp "${ssh_options[@]}" "$procedure_dir/staging_backend_checks.py" "$target:$upload/staging_backend_checks.py"
remote_digest=$(sha256sum "$remote_script"); remote_digest=${remote_digest%% *}
ssh "${ssh_options[@]}" "$target" "printf '%s  %s\\n' '$remote_digest' '$upload/deploy-staging-backend-remote.sh' | sha256sum --check --status"
validator_digest=$(sha256sum "$procedure_dir/staging_backend_checks.py"); validator_digest=${validator_digest%% *}
ssh "${ssh_options[@]}" "$target" "printf '%s  %s\\n' '$validator_digest' '$upload/staging_backend_checks.py' | sha256sum --check --status"
scp "${ssh_options[@]}" "$procedure_dir/backend_release.py" "$target:$upload/backend_release.py"
release_digest=$(sha256sum "$procedure_dir/backend_release.py"); release_digest=${release_digest%% *}
ssh "${ssh_options[@]}" "$target" "printf '%s  %s\\n' '$release_digest' '$upload/backend_release.py' | sha256sum --check --status"
case $mode in first) operation=--approved-first-deployment ;; upgrade) operation=--approved-upgrade ;; rollback) operation=--approved-rollback ;; esac
remote_command="/usr/bin/bash '$upload/deploy-staging-backend-remote.sh' $operation '$upload' '$commit' '$expected' '$ci_run_id'"
[[ -z $configuration_transaction ]] || remote_command+=" '$configuration_transaction'"
printf 'Private upload directory retained for diagnosis: %s\n' "$upload"
if (( non_interactive )); then
  ssh -T "${ssh_options[@]}" "$target" "sudo -n $remote_command"
else
  # Password input goes directly to sudo over SSH's TTY; never pipe, capture or store it.
  ssh -t "${ssh_options[@]}" "$target" "sudo $remote_command"
fi

configuration_completed=1
