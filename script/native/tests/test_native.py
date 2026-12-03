"""Disposable local tests; never connect to SSH, AWS, systemd or MySQL."""
import hashlib
import io
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import tarfile
import tempfile
import unittest
import zipfile

SOURCE = Path(__file__).resolve().parents[1]
OLD = 'a' * 40
NEW = 'b' * 40
OTHER = 'c' * 40


class NativeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='northtrade-native-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for name in ('runuser', 'chown', 'install', 'sleep', 'mysql', 'mysqldump',
                     'systemctl', 'curl', 'aws', 'gh', 'ssh', 'sftp', 'sudo'):
            (self.bin / name).symlink_to(SOURCE / 'tests/commands.py')
        self.env = dict(os.environ, NATIVE_TEST_ROOT=str(self.root),
                        PATH=str(self.bin) + ':' + os.environ['PATH'])
        self.base = self.root / 'base'
        self.legacy = self.root / 'legacy'
        self.state = self.root / 'state'
        self.upload = self.root / 'upload'
        self.backups = self.root / 'backups'
        for path in (self.base / 'releases', self.legacy / 'releases', self.state,
                     self.upload / NEW, self.backups):
            path.mkdir(parents=True, mode=0o700)
        self.private = self.root / 'staging.env'
        self.private.write_text('SYNTHETIC_PRIVATE_VALUE=do-not-log\n')
        self.private.chmod(0o600)
        self.old = self.legacy / 'releases' / OLD
        self.old.mkdir()
        self.jar(self.old / 'app.jar')
        (self.root / 'current').symlink_to(self.old)
        (self.root / 'running').write_text(OLD)
        (self.root / 'database-history').write_text('1\t1\tV1__init.sql\t123\t1\n')
        self.jar(self.upload / NEW / 'app.jar')
        self.checksum(self.upload / NEW / 'app.jar')
        (self.upload / NEW / 'RUN_ID').write_text('123\n')
        # Render only fixed paths/UID and privileged ownership in a DISPOSABLE COPY.
        # The production helper has no environment-variable path/root-check bypass.
        text = (SOURCE / 'release.sh').read_text()
        replacements = {
            '/opt/northtrade-simple': str(self.base),
            '/opt/northtrade/current': str(self.root / 'current'),
            '/etc/northtrade/staging.env': str(self.private),
            '/var/lib/northtrade-simple-upload/inbox': str(self.upload),
            '/var/lib/northtrade-simple': str(self.state),
            '/var/backups/northtrade-simple': str(self.backups),
            '(( EUID == 0 ))': 'true',
            'export PATH=/usr/sbin:/usr/bin:/sbin:/bin': 'export PATH=' + shlex.quote(self.env['PATH']),
            '$(stat -c %u "$1") == 0': '$(stat -c %u "$1") == ' + str(os.getuid()),
            '$(stat -c %u "$1/app.jar") == 0': '$(stat -c %u "$1/app.jar") == ' + str(os.getuid()),
            '$(stat -c %u "$ENVIRONMENT") == 0': '$(stat -c %u "$ENVIRONMENT") == ' + str(os.getuid()),
            '== 0:700': '== ' + str(os.getuid()) + ':700',
            'for directory in /opt /opt/northtrade /opt/northtrade/releases /etc /etc/northtrade': 'for directory in',
            '/var/lib "$STATE" /var/backups': '"$STATE"',
            '[[ $1 =~ ^/opt/northtrade(-simple)?/releases/[0-9a-f]{40}$ ]]':
                '[[ $1 =~ ^' + str(self.root) + '/(base|legacy)/releases/[0-9a-f]{40}$ ]]',
        }
        for old, new in replacements.items():
            self.assertIn(old, text)
            text = text.replace(old, new)
        self.release = self.root / 'release.sh'
        self.release.write_text(text)
        subprocess.run(['bash', '-n', str(self.release)], check=True)

    def jar(self, path, sql='CREATE TABLE synthetic(id INT);'):
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('BOOT-INF/classes/db/migration/V1__init.sql', sql)
            archive.writestr('BOOT-INF/classes/placeholder.txt', 'synthetic app')

    def checksum(self, path):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (path.parent / 'SHA256SUMS').write_text(f'{digest}  {path.name}\n')

    def call(self, script, *args, success=True):
        result = subprocess.run(['bash', str(script), *map(str, args)], env=self.env,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        self.assertNotIn('do-not-log', result.stdout + result.stderr)
        return result

    def log(self):
        path = self.root / 'commands.log'
        return path.read_text() if path.exists() else ''

    def pair(self):
        pair = self.root / 'pair'
        (pair / 'backend').mkdir(parents=True)
        (pair / 'frontend').mkdir()
        shutil.copy(self.upload / NEW / 'app.jar', pair / 'backend/app.jar')
        self.checksum(pair / 'backend/app.jar')
        (pair / 'COMMIT').write_text(NEW + '\n')
        (pair / 'RUN_ID').write_text('123\n')
        self.archive(pair / 'frontend/frontend.tar.gz')
        return pair

    def archive(self, path, member='assets/main-AbCd1234.js', link=False):
        with tarfile.open(path, 'w:gz') as archive:
            for name, body in [('index.html', b'<html>synthetic</html>'), (member, b'asset')]:
                entry = tarfile.TarInfo(name)
                if link and name == member:
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = '/etc/shadow'
                    archive.addfile(entry)
                else:
                    entry.size = len(body)
                    archive.addfile(entry, io.BytesIO(body))
        self.checksum(path)
        (self.root / 'frontend-public.html').write_bytes(b'<html>synthetic</html>')

    def test_deploy_and_explicit_previous_rollback(self):
        self.call(self.release, 'deploy', NEW)
        self.assertEqual((self.root / 'current').resolve(), self.base / 'releases' / NEW)
        self.assertTrue(list(self.backups.glob('*.sql')))
        self.call(self.release, 'rollback', OLD)
        self.assertEqual((self.root / 'current').resolve(), self.old)
        self.assertEqual(self.private.read_text(), 'SYNTHETIC_PRIVATE_VALUE=do-not-log\n')

    def test_failed_code_release_recovers_previous_but_reports_failure(self):
        (self.root / 'unhealthy').write_text(NEW)
        self.call(self.release, 'deploy', NEW, success=False)
        self.assertEqual((self.root / 'current').resolve(), self.old)

    def test_changed_migration_blocks_automatic_and_manual_rollback(self):
        self.jar(self.upload / NEW / 'app.jar', 'ALTER TABLE synthetic ADD value INT;')
        self.checksum(self.upload / NEW / 'app.jar')
        (self.root / 'unhealthy').write_text(NEW)
        self.call(self.release, 'deploy', NEW, success=False)
        self.assertEqual((self.root / 'current').resolve(), self.base / 'releases' / NEW)
        self.call(self.release, 'rollback', OLD, success=False)
        self.assertNotIn('mysql --no-defaults --execute=DROP', self.log())

    def test_config_and_history_changes_block_rollback(self):
        self.call(self.release, 'deploy', NEW)
        self.private.write_text('SYNTHETIC_PRIVATE_VALUE=changed\n')
        self.call(self.release, 'rollback', OLD, success=False)
        self.private.write_text('SYNTHETIC_PRIVATE_VALUE=do-not-log\n')
        (self.root / 'database-history').write_text('changed history\n')
        self.call(self.release, 'rollback', OLD, success=False)
        self.assertEqual((self.root / 'current').resolve(), self.base / 'releases' / NEW)

    def test_wrong_rollback_target_and_tampered_previous_are_rejected(self):
        self.call(self.release, 'deploy', NEW)
        self.call(self.release, 'rollback', OTHER, success=False)
        self.old.joinpath('app.jar').write_bytes(b'tampered')
        self.call(self.release, 'rollback', OLD, success=False)

    def test_bad_checksum_backup_and_history_fail_before_activation(self):
        for failure in ('checksum', 'backup-error', 'history-error'):
            with self.subTest(failure=failure):
                marker = self.root / failure
                marker.touch()
                if failure == 'checksum':
                    (self.upload / NEW / 'app.jar').write_bytes(b'corrupt')
                self.call(self.release, 'deploy', NEW, success=False)
                self.assertEqual((self.root / 'current').resolve(), self.old)
                self.assertNotIn('systemctl restart', self.log())
                marker.unlink()
                self.jar(self.upload / NEW / 'app.jar')
                self.checksum(self.upload / NEW / 'app.jar')

    def test_noop_preserves_record_and_checks_integrity(self):
        self.call(self.release, 'deploy', NEW)
        record = (self.state / NEW / 'previous').read_bytes()
        self.call(self.release, 'deploy', NEW)
        self.assertEqual((self.state / NEW / 'previous').read_bytes(), record)
        (self.upload / NEW / 'app.jar').write_bytes(b'different CI rebuild')
        self.checksum(self.upload / NEW / 'app.jar')
        self.call(self.release, 'deploy', NEW, success=False)
        shutil.copy(self.base / 'releases' / NEW / 'app.jar', self.upload / NEW / 'app.jar')
        self.checksum(self.upload / NEW / 'app.jar')
        (self.base / 'releases' / NEW / 'app.jar').chmod(0o600)
        (self.base / 'releases' / NEW / 'app.jar').write_bytes(b'tampered')
        self.call(self.release, 'deploy', NEW, success=False)

    def test_unsafe_inputs_permissions_and_lock_are_rejected(self):
        for sha in ('../outside', NEW + ';id'):
            self.call(self.release, 'deploy', sha, success=False)
        self.private.chmod(0o644)
        self.call(self.release, 'deploy', NEW, success=False)
        self.private.chmod(0o600)
        import fcntl
        with (self.state / 'deploy.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.call(self.release, 'deploy', NEW, success=False)
        self.assertNotIn('systemctl restart', self.log())

    def test_frontend_checks_and_publication_order(self):
        pair = self.pair()
        self.call(SOURCE / 'frontend.sh', '--check', pair)
        self.assertNotIn('aws ', self.log())
        self.call(SOURCE / 'frontend.sh', pair)
        calls = self.log()
        self.assertLess(calls.index('s3://northtrade-staging-frontend/assets/'),
                        calls.index('s3://northtrade-staging-frontend/index.html'))
        self.assertIn('--cache-control public,max-age=31536000,immutable', calls)
        self.assertIn('--cache-control no-cache', calls)
        self.assertNotIn('--delete', calls)
        self.assertIn('cloudfront wait invalidation-completed', calls)

    def test_frontend_rejects_traversal_links_and_corruption_before_aws(self):
        pair = self.pair()
        for member, link in [('../escape', False), ('assets/link', True)]:
            self.archive(pair / 'frontend/frontend.tar.gz', member, link)
            self.call(SOURCE / 'frontend.sh', pair, success=False)
        (pair / 'frontend/frontend.tar.gz').write_bytes(b'corrupt')
        self.call(SOURCE / 'frontend.sh', pair, success=False)
        self.assertNotIn('aws ', self.log())
        self.assertFalse((self.root / 'escape').exists())

    def test_frontend_aws_failure_and_public_mismatch_fail(self):
        pair = self.pair()
        marker = self.root / 'aws-error'
        marker.touch()
        self.call(SOURCE / 'frontend.sh', pair, success=False)
        marker.unlink()
        (self.root / 'frontend-public.html').write_bytes(b'old frontend')
        self.call(SOURCE / 'frontend.sh', pair, success=False)

    def test_driver_preflight_and_transport_failure(self):
        pair = self.pair()
        (self.root / 'transport-error').touch()
        self.call(SOURCE / 'deploy.sh', 'deploy', pair, success=False)
        self.assertNotIn('ssh -T', self.log())
        (self.root / 'transport-error').unlink()
        self.call(SOURCE / 'deploy.sh', 'deploy', pair)
        self.assertIn('ssh -T northtrade-native-control deploy ' + NEW, self.log())
        self.call(SOURCE / 'deploy.sh', 'rollback', pair)
        self.assertIn('ssh -T northtrade-native-control rollback ' + NEW, self.log())

    def test_driver_rejects_bad_frontend_before_transport(self):
        pair = self.pair()
        (pair / 'frontend/frontend.tar.gz').write_bytes(b'corrupt')
        self.call(SOURCE / 'deploy.sh', 'deploy', pair, success=False)
        self.assertNotIn('sftp ', self.log())
        self.assertNotIn('ssh ', self.log())

    def test_artifacts_require_successful_trusted_run_and_valid_checksums(self):
        pair = self.pair()
        shutil.copytree(pair, self.root / 'download')
        metadata = self.root / 'run-metadata'
        good = f'completed\tsuccess\tmain\t.github/workflows/ci.yml\tpush\tZininCode/north-webshop\t{NEW}\n'
        for i, bad in enumerate((good.replace('success', 'failure'), good.replace('main', 'feature/docker'),
                                 good.replace('push', 'pull_request'), good.replace('ci.yml', 'other.yml'),
                                 good.replace('ZininCode/north-webshop', 'other/fork'))):
            metadata.write_text(bad)
            self.call(SOURCE / 'artifacts.sh', '123', self.root / f'bad-{i}', success=False)
        metadata.write_text(good)
        self.call(SOURCE / 'artifacts.sh', '123', self.root / 'new-store/downloaded')
        self.assertEqual((self.root / 'new-store/downloaded/COMMIT').read_text().strip(), NEW)
        (self.root / 'download/backend/SHA256SUMS').write_text('0' * 64 + '  ../../outside\n')
        self.call(SOURCE / 'artifacts.sh', '123', self.root / 'bad-manifest', success=False)

    def test_history_change_during_failed_start_blocks_recovery(self):
        (self.root / 'unhealthy').write_text(NEW)
        (self.root / 'change-history').touch()
        result = self.call(self.release, 'deploy', NEW, success=False)
        self.assertIn('Flyway history changed', result.stderr)
        self.assertEqual((self.root / 'current').resolve(), self.base / 'releases' / NEW)

    def test_upload_symlink_cannot_bypass_checksum_or_activate(self):
        jar = self.upload / NEW / 'app.jar'
        jar.unlink()
        jar.symlink_to(self.private)
        self.call(self.release, 'deploy', NEW, success=False)
        self.assertEqual((self.root / 'current').resolve(), self.old)
        self.assertNotIn('systemctl restart', self.log())

    def test_state_and_previous_release_write_permissions_are_enforced(self):
        self.state.chmod(0o777)
        self.call(self.release, 'deploy', NEW, success=False)
        self.state.chmod(0o700)
        (self.old / 'app.jar').chmod(0o666)
        self.call(self.release, 'deploy', NEW, success=False)
        self.assertNotIn('systemctl restart', self.log())

    def test_bad_frontend_health_fails_publication(self):
        pair = self.pair()
        (self.root / 'unhealthy').write_text(OLD)
        self.call(SOURCE / 'frontend.sh', pair, success=False)
        self.assertIn('cloudfront wait invalidation-completed', self.log())

    def test_control_rejects_commands_without_contacting_privileged_service(self):
        script = self.root / 'control.sh'
        script.write_text((SOURCE / 'control.sh').read_text().replace(
            'export PATH=/usr/sbin:/usr/bin:/sbin:/bin', 'export PATH=' + shlex.quote(self.env['PATH'])))
        for command in ('id', 'deploy ../outside', 'deploy ' + NEW + ' extra', 'deploy ' + NEW + ';id',
                        'echo forbidden-command'):
            self.env['SSH_ORIGINAL_COMMAND'] = command
            self.call(script, success=False)
        self.assertNotIn('sudo ', self.log())
        self.env['SSH_ORIGINAL_COMMAND'] = 'deploy ' + NEW
        self.call(script)
        self.assertIn('sudo -n /usr/bin/systemctl start northtrade-release@' + NEW + '.service', self.log())


if __name__ == '__main__':
    unittest.main()
