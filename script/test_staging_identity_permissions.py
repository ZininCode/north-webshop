"""Focused identity-parent permission regressions; temporary directories only."""
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import staging_identity_permissions as permissions


class IdentityPermissionTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.base=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.parent=self.base/'identities'
        self.stack.enter_context(patch.multiple(permissions,ROOT_UID=os.geteuid(),ROOT_GID=os.getegid()))

    def homes(self):
        self.parent.mkdir(mode=0o700)
        for name in permissions.USERS:
            path=self.parent/name;path.mkdir();path.chmod(0o755)

    def test_provisioning_under_umask_077_explicitly_sets_0711(self):
        previous=os.umask(0o077)
        try:
            permissions.ensure_identity_parent(self.parent)
            for name in permissions.USERS:
                path=self.parent/name;path.mkdir(mode=0o755);path.chmod(0o755)
            permissions.ensure_identity_parent(self.parent,existing_only=True)
        finally:os.umask(previous)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o711)
        self.assertEqual((self.parent.stat().st_uid,self.parent.stat().st_gid),(os.geteuid(),os.getegid()))
        for child in self.parent.iterdir():self.assertEqual(child.stat().st_mode&0o777,0o755)

    def test_existing_repair_changes_only_parent_mode_and_is_idempotent(self):
        self.homes()
        before={p:(p.stat().st_mode,p.stat().st_ctime_ns,p.stat().st_ino) for p in self.parent.iterdir()}
        permissions.ensure_identity_parent(self.parent,existing_only=True)
        permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o711)
        for child,metadata in before.items():self.assertEqual((child.stat().st_mode,child.stat().st_ctime_ns,child.stat().st_ino),metadata)

    def test_unrelated_parent_contents_stop_before_mode_change(self):
        self.homes();(self.parent/'unexpected').write_text('synthetic')
        with self.assertRaises(RuntimeError):permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)

    def test_nonempty_home_stops_without_reading_or_printing_file_values(self):
        self.homes();(self.parent/'northtrade-ci'/'private').write_text('synthetic-sensitive')
        with self.assertRaises(RuntimeError) as error:permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertNotIn('synthetic-sensitive',str(error.exception))
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)

    def test_parent_symlink_is_not_followed(self):
        target=self.base/'elsewhere';target.mkdir(mode=0o700);self.parent.symlink_to(target)
        with self.assertRaises(OSError):permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertEqual(target.stat().st_mode&0o777,0o700)

    def test_child_symlink_is_not_followed(self):
        self.homes();child=self.parent/'northtrade-ci';child.rmdir();target=self.base/'elsewhere';target.mkdir(mode=0o700);child.symlink_to(target)
        with self.assertRaises(OSError):permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)
        self.assertEqual(target.stat().st_mode&0o777,0o700)

    def test_wrong_ownership_and_writable_child_are_rejected(self):
        self.homes()
        with patch.object(permissions,'ROOT_UID',os.geteuid()+1),self.assertRaises(RuntimeError):permissions.ensure_identity_parent(self.parent,existing_only=True)
        (self.parent/'northtrade-ci').chmod(0o777)
        with self.assertRaises(RuntimeError):permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)

    def test_missing_expected_home_is_not_recreated_by_repair(self):
        self.parent.mkdir(mode=0o700)
        with self.assertRaises(RuntimeError):permissions.ensure_identity_parent(self.parent,existing_only=True)
        self.assertEqual(list(self.parent.iterdir()),[])
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)


if __name__=='__main__':unittest.main()
