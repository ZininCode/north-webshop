"""Focused regressions for the reported listing/rollback failure; no VPS access."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import diagnose_staging_access_remote as diagnostic
from northtrade_protocol import sudoers


class DiagnosticTests(unittest.TestCase):
    def test_existing_validator_rejects_equivalent_reordered_tags(self):
        expected='    (root) NOPASSWD: NOSETENV: '+diagnostic.OPERATE+' ""'
        self.assertTrue(diagnostic.listing_summary(expected)['old_exact_validator_accepts'])
        reordered=expected.replace('NOPASSWD: NOSETENV:','NOSETENV: NOPASSWD:')
        result=diagnostic.listing_summary(reordered)
        self.assertFalse(result['old_exact_validator_accepts'])
        self.assertEqual(result['dispatcher_tag_orders'],[['NOSETENV:','NOPASSWD:']])
        self.assertTrue(result['dispatcher_empty_argument_marker_seen'])

    def test_existing_validator_rejects_wrapping_without_permission_change(self):
        listing='(root) NOPASSWD: NOSETENV:\n        '+diagnostic.OPERATE+' ""'
        result=diagnostic.listing_summary(listing)
        self.assertFalse(result['old_exact_validator_accepts'])
        self.assertTrue(result['dispatcher_empty_argument_marker_seen'])

    def test_additional_grants_are_not_hidden_or_echoed(self):
        listing='(root) NOPASSWD: NOSETENV: '+diagnostic.OPERATE+' ""\n(ALL) /private/command synthetic-sensitive-argument'
        result=diagnostic.listing_summary(listing)
        self.assertEqual(result['grant_header_count'],2)
        self.assertFalse(result['old_exact_validator_accepts'])
        self.assertNotIn('synthetic-sensitive',str(result))

    def test_native_sudoers_normalization_preserves_restrictions(self):
        result=subprocess.run(['cvtsudoers','-f','sudoers'],input=sudoers(),capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        normalized=' '.join(result.stdout.replace('\\\n',' ').split())
        self.assertIn('NOSETENV:',normalized);self.assertIn('NOPASSWD:',normalized)
        self.assertEqual(normalized.count(diagnostic.OPERATE+' ""'),2)

    def test_rollback_matches_original_bytes_and_original_absence(self):
        with tempfile.TemporaryDirectory() as work:
            base=Path(work);backup=base/'backup';backup.mkdir()
            ssh=base/'sshd';sudo=base/'sudoers'
            ssh.write_text('synthetic private setting');(backup/'sshd_config').write_bytes(ssh.read_bytes())
            result=diagnostic.rollback_state(backup,ssh,sudo)
            self.assertEqual(result,{'ssh_config':'RESTORED_BYTES_MATCH','sudoers':'RESTORED_ABSENCE_MATCH'})
            self.assertNotIn('synthetic private',str(result))
            sudo.write_text('unexpected')
            self.assertEqual(diagnostic.rollback_state(backup,ssh,sudo)['sudoers'],'UNEXPECTED_FILE')

    def test_rollback_detects_changed_or_missing_previous_sudo_file(self):
        with tempfile.TemporaryDirectory() as work:
            base=Path(work);backup=base/'backup';backup.mkdir()
            ssh=base/'sshd';sudo=base/'sudoers'
            ssh.write_text('before');(backup/'sshd_config').write_text('before')
            (backup/'sudoers').write_text('original policy')
            self.assertEqual(diagnostic.rollback_state(backup,ssh,sudo)['sudoers'],'MISMATCH_OR_MISSING')
            sudo.write_text('original policy')
            self.assertEqual(diagnostic.rollback_state(backup,ssh,sudo)['sudoers'],'RESTORED_BYTES_MATCH')


if __name__=='__main__':unittest.main()
