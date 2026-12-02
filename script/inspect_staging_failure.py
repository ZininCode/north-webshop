"""Root-side read-only failed-deployment inspection. Never prints private tool output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


def run(command, timeout=15):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def protected(path, mode, group=0, directory=False):
    try:
        info = path.lstat()
        return (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)) and (
            info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, group, mode)
    except OSError:
        return False


def journal_signals(text):
    patterns = {
        'spring_started': r'Started WebshopApplication',
        'web_server_started': r'Tomcat started on port',
        'application_start_failed': r'APPLICATION FAILED TO START|Application run failed',
        'flyway_migration_success': r'Successfully applied .* migration|Schema .* is up to date',
        'flyway_failure': r'Flyway.*Exception|Migration .* failed|Validate failed',
        'database_authentication_failure': r'Access denied for user',
        'jar_access_failure': r'Unable to access jarfile',
        'systemd_exec_failure': r'Failed at step EXEC|status=203/EXEC',
        'systemd_start_failure': r'Failed to start|start request repeated too quickly',
        'schema_validation_failure': r'Schema-validation:|SchemaManagementException',
        'unresolved_configuration': r'Could not resolve placeholder|ConfigurationPropertiesBindException',
        'database_connection_failure': r'Communications link failure|Unable to obtain connection',
        'permission_failure': r'Permission denied',
    }
    counts = dict.fromkeys(patterns, 0)
    entries = 0
    for line in text.splitlines():
        try:
            message = json.loads(line).get('MESSAGE', '')
        except (ValueError, AttributeError):
            continue
        if not isinstance(message, str):
            continue
        entries += 1
        for name, pattern in patterns.items():
            counts[name] += bool(re.search(pattern, message, re.I))
    return {'entries': entries, **counts}


def resume_state_error(release, backup_dir, commit, expected, ci_run_id, group):
    """Return only fixed reason codes; never return contents of retained files."""
    if not protected(release, 0o750, group, directory=True):
        return 'release_directory_permissions'
    if {p.name for p in release.iterdir()} != {'app.jar', 'SHA256SUMS', 'DEPLOYMENT.txt'}:
        return 'unexpected_release_files'
    for name in ('app.jar', 'SHA256SUMS', 'DEPLOYMENT.txt'):
        if not protected(release/name, 0o440, group):
            return 'release_file_permissions'
    if digest(release/'app.jar') != expected:
        return 'jar_checksum_mismatch'
    manifest, metadata = release/'SHA256SUMS', release/'DEPLOYMENT.txt'
    if manifest.stat().st_size > 4096 or metadata.stat().st_size > 4096:
        return 'release_metadata_size'
    if manifest.read_text() != expected+'  app.jar\n':
        return 'jar_manifest_mismatch'
    if metadata.read_text() != f'commit={commit}\nci_run_id={ci_run_id}\njar_sha256={expected}\n':
        return 'release_commit_or_CI_metadata_mismatch'
    if not protected(backup_dir, 0o700, directory=True):
        return 'backup_directory_permissions'
    backups = sorted(backup_dir.glob('pre-first-'+commit+'-*.sql'))
    if len(backups) != 1:
        return 'expected_one_retained_backup'
    backup = backups[0]
    if not re.fullmatch('pre-first-'+commit+r'-[0-9]{8}T[0-9]{6}Z.sql',backup.name):
        return 'unexpected_backup_name'
    manifest = Path(str(backup)+'.sha256')
    if not protected(backup,0o600) or not protected(manifest,0o600):
        return 'backup_file_permissions'
    if manifest.stat().st_size > 4096 or manifest.read_text() != digest(backup)+'  '+str(backup)+'\n':
        return 'backup_checksum_mismatch'
    with backup.open('rb') as stream:
        if not stream.read(128).startswith(b'-- MySQL dump'):
            return 'backup_header_missing'
        stream.seek(max(0,backup.stat().st_size-1024))
        if b'-- Dump completed on ' not in stream.read(1024):
            return 'backup_completion_marker_missing'
    return None


def inspect(commit, upload, expected):
    def emit(name, value):
        print(name + ': ' + json.dumps(value, sort_keys=True), flush=True)

    emit('inspection', 'READ ONLY; no service, configuration or database changes')
    emit('commit', commit)
    properties = ('LoadState', 'ActiveState', 'SubState', 'Result', 'MainPID', 'ExecMainCode',
                  'ExecMainStatus', 'ExecMainStartTimestampMonotonic', 'ExecMainExitTimestampMonotonic')
    result = run(['systemctl', 'show', 'northtrade.service', *['--property='+p for p in properties]])
    metadata = {}
    if result and result.returncode == 0:
        for line in result.stdout.splitlines():
            key, _, value = line.partition('=')
            if key in properties and re.fullmatch(r'[A-Za-z0-9_-]*', value):
                metadata[key] = value
    emit('systemd', metadata or 'inspection_unavailable')
    result = run(['journalctl', '--unit=northtrade.service', '--no-pager', '--lines=2000', '--output=json'])
    emit('journal_last_2000', journal_signals(result.stdout) if result and result.returncode == 0 else 'inspection_unavailable')
    emit('historical_stage_limit', 'Previous reset-failed/start stderr was discarded; absent journal records cannot reconstruct that error.')
    current = Path('/opt/northtrade/current')
    release = Path('/opt/northtrade/releases') / commit
    emit('current', 'expected_release' if current.is_symlink() and os.readlink(current) == str(release)
         else 'absent' if not current.exists() and not current.is_symlink() else 'unexpected_path_or_target')
    import pwd
    group = pwd.getpwnam('northtrade').pw_gid
    release_safe = protected(release, 0o750, group, directory=True)
    emit('release_directory_protected', release_safe)
    jar = release / 'app.jar'
    jar_safe = release_safe and protected(jar, 0o440, group)
    emit('jar_protected', jar_safe)
    emit('jar_matches_expected_CI_sha256', digest(jar) == expected if jar_safe else False)
    if release_safe:
        emit('release_expected_files_only', {p.name for p in release.iterdir()} == {'app.jar', 'SHA256SUMS', 'DEPLOYMENT.txt'})
        for name in ('SHA256SUMS', 'DEPLOYMENT.txt'):
            path = release / name
            valid = protected(path, 0o440, group) and path.stat().st_size < 4096
            text = path.read_text() if valid else ''
            if name == 'SHA256SUMS':
                valid = valid and text == expected + '  app.jar\n'
            else:
                valid = valid and bool(re.fullmatch('commit='+commit+r'\nci_run_id=(?:[0-9]+|unspecified)\njar_sha256='+expected+r'\n', text))
            emit(name+'_valid', valid)
    for access in ('-r', '-w'):
        result = run(['runuser', '-u', 'northtrade', '--', 'test', access, str(jar)])
        emit('service_jar_'+('readable' if access == '-r' else 'writable'), bool(result and result.returncode == 0))
    if upload:
        directory = Path(upload)
        info = directory.lstat()
        owner = pwd.getpwnam(os.environ.get('SUDO_USER', 'root')).pw_uid
        upload_safe = stat.S_ISDIR(info.st_mode) and info.st_uid == owner and stat.S_IMODE(info.st_mode) == 0o700
        path = directory / 'app.jar'
        emit('retained_upload_private', upload_safe)
        emit('retained_upload_jar_matches', upload_safe and path.is_file() and not path.is_symlink() and digest(path) == expected)
    backup_dir = Path('/var/backups/northtrade')
    backup_safe = protected(backup_dir, 0o700, directory=True)
    emit('backup_directory_protected', backup_safe)
    backups = sorted(backup_dir.glob('pre-first-'+commit+'-*.sql')) if backup_safe else []
    emit('backup_count', len(backups))
    for backup in backups:
        manifest = Path(str(backup)+'.sha256')
        safe = protected(backup, 0o600) and protected(manifest, 0o600) and manifest.stat().st_size < 4096
        valid = safe and manifest.read_text() == digest(backup)+'  '+str(backup)+'\n'
        # Inspect only format/completion markers. SQL/data are never emitted or transferred.
        header = completion = False
        if safe:
            with backup.open('rb') as stream:
                header = stream.read(128).startswith(b'-- MySQL dump')
                stream.seek(max(0, backup.stat().st_size-1024))
                completion = b'-- Dump completed on ' in stream.read(1024)
        emit('backup', {'path': str(backup), 'protected': safe, 'checksum_valid': valid,
                        'mysql_dump_header': header, 'completion_marker': completion, 'restore_tested': False})
    mysql = ['mysql', '--no-defaults', '--protocol=SOCKET', '--socket=/run/mysqld/mysqld.sock',
             '--user=root', '--connect-timeout=5', '--batch', '--raw', '--skip-column-names']
    result = run(mysql + ['--execute=SELECT TABLE_NAME FROM information_schema.tables WHERE table_schema=\'northtrade_staging\';'])
    if not result or result.returncode:
        emit('database', 'root_metadata_query_unavailable; raw error suppressed')
    else:
        tables = result.stdout.splitlines()
        emit('staging_table_count', len(tables))
        emit('database_empty', not tables)
        if 'flyway_schema_history' in tables:
            result = run(mysql + ['--database=northtrade_staging', '--execute=SELECT installed_rank,version,checksum,success FROM flyway_schema_history ORDER BY installed_rank;'])
            rows = []
            if result and result.returncode == 0:
                for line in result.stdout.splitlines():
                    # No descriptions, installed_by, SQL, errors or data are exposed.
                    fields = line.split('\t')
                    if len(fields) == 4 and all(re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)*|NULL', f) for f in fields):
                        rows.append(dict(zip(('rank', 'version', 'checksum', 'success'), fields)))
                emit('flyway_history', rows)
                emit('flyway_V1_V2_success', {'1', '2'} <= {r['version'] for r in rows if r['version']!='NULL'} and all(r['success'] == '1' for r in rows))
                emit('flyway_compatibility_limit', 'History success alone does not establish same-JAR checksum compatibility; review before retry.')
            else:
                emit('flyway_history', 'metadata_query_failed; raw error suppressed')
        else:
            emit('flyway_history_present', False)
    for label, url in [('local', 'http://127.0.0.1:8082/api/health'), ('public', 'https://trade.northgenetics.org/api/health'),
                       ('SNPVars_origin', 'https://vmi3456682.contaboserver.net/api/health')]:
        result = run(['curl', '--silent', '--connect-timeout', '2', '--max-time', '5', '--output', '/dev/null', '--write-out', '%{http_code}', url], timeout=7)
        emit(label+'_HTTP_now', result.stdout if result and re.fullmatch('[0-9]{3}', result.stdout) else 'probe_unavailable')
    emit('retry', 'BLOCKED pending protected-state review; existing first-deploy guards intentionally reject retained release or nonempty database.')
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--commit', required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--upload')
    parser.add_argument('--verify-resume',action='store_true')
    parser.add_argument('--startup-failure',action='store_true')
    parser.add_argument('--since')
    parser.add_argument('--ci-run-id')
    args = parser.parse_args()
    if os.geteuid() != 0 or not re.fullmatch('[0-9a-f]{40}', args.commit) or not re.fullmatch('[0-9a-f]{64}', args.sha256):
        return 2
    if args.upload and not re.fullmatch(r'/tmp/northtrade-upload\.[A-Za-z0-9]{8}', args.upload):
        return 2
    if args.startup_failure:
        if not args.since or not re.fullmatch('[0-9]{1,12}',args.since):
            return 2
        result = run(['journalctl','--unit=northtrade.service','--no-pager','--lines=300',
                      '--since=@'+args.since,'--output=json'],timeout=7)
        print('Startup journal categories: '+json.dumps(journal_signals(result.stdout)) if result and result.returncode == 0 else 'Startup journal classification unavailable; raw output suppressed.')
        return 0
    if args.verify_resume:
        if not args.ci_run_id or not re.fullmatch(r'[0-9]+|unspecified',args.ci_run_id):
            return 2
        import pwd
        error = resume_state_error(Path('/opt/northtrade/releases')/args.commit,
            Path('/var/backups/northtrade'), args.commit,args.sha256,args.ci_run_id,
            pwd.getpwnam('northtrade').pw_gid)
        print('FAIL resume_state: '+error if error else 'Retained release and original protected backup: PASS (reused unchanged; not restore-tested).')
        return int(error is not None)
    return inspect(args.commit, args.upload, args.sha256)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, UnicodeError):
        print('FAIL inspection_unavailable; private details suppressed')
        sys.exit(1)
