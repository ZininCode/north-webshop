"""Focused directory-mode regressions; temporary directories only, no VPS operations."""
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import provision_staging_access_remote as provisioning


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.base=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.parent=self.base/'libexec';self.root=self.parent/'northtrade'
        self.stack.enter_context(patch.multiple(provisioning,ROOT_UID=os.geteuid(),ROOT_GID=os.getegid(),INSTALL=str(self.root)))

    def test_helper_only_preserves_existing_directory_without_chmod(self):
        self.parent.mkdir();self.parent.chmod(0o755)
        before=self.parent.stat()
        with patch.object(provisioning.os,'fchmod',side_effect=AssertionError('unexpected chmod')):
            provisioning.prepare_helper_directory(self.parent,helpers_only=True)
        after=self.parent.stat()
        self.assertEqual((before.st_mode,before.st_ctime_ns),(after.st_mode,after.st_ctime_ns))

    def test_helper_only_rejects_incorrect_permissions_without_repair(self):
        self.parent.mkdir(mode=0o700)
        with self.assertRaises(RuntimeError):provisioning.prepare_helper_directory(self.parent,helpers_only=True)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)

    def test_explicit_0755_under_umask_077(self):
        old=os.umask(0o077)
        try:
            provisioning.ensure_helper_directory(self.parent)
            provisioning.ensure_helper_directory(self.root)
        finally:os.umask(old)
        for path in (self.parent,self.root):
            info=path.lstat()
            self.assertEqual(info.st_mode&0o777,0o755)
            self.assertEqual((info.st_uid,info.st_gid),(os.geteuid(),os.getegid()))

    def test_existing_confirmed_0700_directories_become_0755(self):
        self.parent.mkdir(mode=0o700);self.root.mkdir(mode=0o700)
        for path in (self.parent,self.root):provisioning.ensure_helper_directory(path)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o755)
        self.assertEqual(self.root.stat().st_mode&0o777,0o755)

    def test_unrelated_contents_block_expanding_shared_parent(self):
        self.parent.mkdir(mode=0o700);self.root.mkdir(mode=0o700)
        private=self.parent/'unrelated';private.write_text('synthetic');private.chmod(0o600)
        with self.assertRaisesRegex(RuntimeError,'unrelated entries'):provisioning.ensure_helper_directory(self.parent)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o700)
        self.assertEqual(private.stat().st_mode&0o777,0o600)

    def test_already_public_shared_parent_preserves_unrelated_contents(self):
        self.parent.mkdir();self.parent.chmod(0o755)
        private=self.parent/'unrelated';private.write_text('synthetic');private.chmod(0o600)
        provisioning.ensure_helper_directory(self.parent)
        self.assertEqual(private.stat().st_mode&0o777,0o600)
        self.assertEqual(private.read_text(),'synthetic')

    def test_symlink_not_followed(self):
        target=self.base/'elsewhere';target.mkdir(mode=0o700);self.parent.symlink_to(target)
        with self.assertRaises(OSError):provisioning.ensure_helper_directory(self.parent)
        self.assertEqual(target.stat().st_mode&0o777,0o700)

    def test_wrong_owner_and_writable_directories_rejected(self):
        self.parent.mkdir(mode=0o700)
        with patch.object(provisioning,'ROOT_UID',os.geteuid()+1),self.assertRaises(RuntimeError):provisioning.ensure_helper_directory(self.parent)
        self.parent.chmod(0o777)
        with self.assertRaises(RuntimeError):provisioning.ensure_helper_directory(self.parent)
        self.assertEqual(self.parent.stat().st_mode&0o777,0o777)


if __name__=='__main__':unittest.main()
