"""Focused sudo-format and interrupted-provisioning regressions; no live operations."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import provision_staging_access_remote as provisioning
from northtrade_protocol import USERS,INSTALL,authorized_key,sudoers
from test_staging_access import key


def listing(body,user=USERS[0]):
    return 'Matching Defaults entries for '+user+' on staging:\n    env_reset, use_pty\n\nUser '+user+' may run the following commands on staging:\n    '+body+'\n'


class SudoTests(unittest.TestCase):
    def test_both_tag_orders_and_wrapping(self):
        for user in USERS:
            for tags in ('NOPASSWD: NOSETENV:','NOSETENV: NOPASSWD:'):
                for whitespace in (' ','\n        ','\\\n        '):
                    with self.subTest(user=user,tags=tags,wrapping=repr(whitespace)):
                        provisioning.validate_sudo_listing(listing('(root) '+tags+whitespace+INSTALL+'/operate ""',user),user)

    def test_native_candidate_render_observed_on_vps(self):
        result=subprocess.run(['cvtsudoers','-f','sudoers'],input=sudoers(),text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('NOSETENV: NOPASSWD:',result.stdout)
        self.assertIn('\\\n',result.stdout)
        for user,block in zip(USERS,result.stdout.strip().split('\n\n'),strict=True):
            body=block[block.index('(root)'):]
            provisioning.validate_sudo_listing(listing(body,user),user)

    def test_additional_grants_on_same_or_following_line_are_rejected(self):
        approved='(root) NOSETENV: NOPASSWD: '+INSTALL+'/operate ""'
        for extra in (', /bin/sh','\n        /bin/sh','\n    (root) /bin/sh','\n    (ALL : ALL) ALL'):
            with self.subTest(extra=extra),self.assertRaises(RuntimeError):
                provisioning.validate_sudo_listing(listing(approved+extra),USERS[0])

    def test_execution_identity_and_runas_group_are_exact(self):
        for runas in ('ALL','root : root','root, northtrade','northtrade','#0'):
            with self.subTest(runas=runas),self.assertRaises(RuntimeError):
                provisioning.validate_sudo_listing(listing('('+runas+') NOSETENV: NOPASSWD: '+INSTALL+'/operate ""'),USERS[0])

    def test_path_and_empty_argument_restriction_are_exact(self):
        for command in (INSTALL+'/operate',INSTALL+'/operate *',INSTALL+'/operate --help',
                        INSTALL+'/operate "" /bin/sh',INSTALL+'/operate ""; /bin/sh',
                        INSTALL+'/operate-other ""','/tmp/operate ""',INSTALL+'/../northtrade/operate ""'):
            with self.subTest(command=command),self.assertRaises(RuntimeError):
                provisioning.validate_sudo_listing(listing('(root) NOSETENV: NOPASSWD: '+command),USERS[0])

    def test_required_tags_and_no_setenv(self):
        for tags in ('NOPASSWD: SETENV:','PASSWD: NOSETENV:','NOPASSWD: NOPASSWD:',
                     'NOSETENV: NOSETENV:','NOPASSWD:','NOSETENV:','NOSETENV: NOPASSWD: SETENV:'):
            with self.subTest(tags=tags),self.assertRaises(RuntimeError):
                provisioning.validate_sudo_listing(listing('(root) '+tags+' '+INSTALL+'/operate ""'),USERS[0])

    def test_missing_duplicate_wrong_identity_and_hidden_sections_rejected(self):
        valid=listing('(root) NOSETENV: NOPASSWD: '+INSTALL+'/operate ""')
        for text in ('',valid+valid,valid.replace(USERS[0],'other'),'(ALL) ALL\n'+valid):
            with self.assertRaises(RuntimeError):provisioning.validate_sudo_listing(text,USERS[0])

    def test_validation_uses_c_locale_and_lists_without_running_dispatcher(self):
        response=SimpleNamespace(returncode=0,stdout=listing('(root) NOSETENV: NOPASSWD: '+INSTALL+'/operate ""'))
        with patch.object(provisioning.subprocess,'run',return_value=response) as invoked:
            provisioning.validate_sudo(USERS[0])
        self.assertEqual(invoked.call_args.args[0],['sudo','-l','-U',USERS[0]])
        self.assertEqual(invoked.call_args.kwargs['env']['LC_ALL'],'C')

    def test_listing_failure_is_not_accepted_or_echoed(self):
        response=SimpleNamespace(returncode=1,stdout='synthetic private output')
        with patch.object(provisioning.subprocess,'run',return_value=response),self.assertRaises(RuntimeError) as error:
            provisioning.validate_sudo(USERS[0])
        self.assertNotIn('synthetic private',str(error.exception))


class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.base=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.user=USERS[0];self.root=self.base/'helpers';self.root.mkdir()
        (self.root/'gateway-shell').write_text('trusted wrapper');(self.root/'gateway-shell').chmod(0o755)
        self.home=self.base/'home';self.home.mkdir(mode=0o755)
        self.keys=self.base/'keys';self.keys.mkdir(mode=0o755)
        self.public=key();(self.keys/self.user).write_text(authorized_key(self.public));(self.keys/self.user).chmod(0o644)
        self.policy={'configuration_users':[USERS[1]],'deployment_users':list(USERS),'ci_users':[USERS[0]]}
        self.auth=self.base/'auth.json';self.auth.write_text(json.dumps(self.policy));self.auth.chmod(0o600)
        self.account=SimpleNamespace(pw_name=self.user,pw_dir=str(self.home),pw_shell=str(self.root/'gateway-shell'),pw_uid=21001,pw_gid=21001)
        self.stack.enter_context(patch.multiple(provisioning,ROOT_UID=os.geteuid(),ROOT_GID=os.getegid()))
        self.stack.enter_context(patch.object(provisioning.pwd,'getpwnam',return_value=SimpleNamespace(pw_uid=21000,pw_gid=21000)))
        self.stack.enter_context(patch('grp.getgrgid',return_value=SimpleNamespace(gr_name=self.user)))
        self.id_result='21001';self.password_status=self.user+' L date metadata'
        self.executed=self.stack.enter_context(patch.object(provisioning,'run',side_effect=lambda args:self.id_result if args[0]=='id' else self.password_status))

    def validate(self):
        provisioning.validate_retained_identity(self.user,self.account,self.home,self.public,self.root,self.auth,self.policy,self.keys)

    def test_retained_identity_resumes_without_completed_marker_or_replacement(self):
        before={p:(p.stat().st_ino,p.read_bytes()) for p in (self.auth,self.keys/self.user,self.root/'gateway-shell')}
        self.assertFalse((self.base/'access-provisioned.json').exists())
        self.validate()
        for path,metadata in before.items():self.assertEqual((path.stat().st_ino,path.read_bytes()),metadata)
        self.assertEqual([call.args[0][0] for call in self.executed.call_args_list],['id','passwd'])

    def test_local_management_identity_also_resumes_with_existing_key(self):
        self.user=USERS[1];self.account.pw_name=self.user;self.public=key(2)
        path=self.keys/self.user;path.write_text(authorized_key(self.public));path.chmod(0o644)
        self.password_status=self.user+' L date metadata'
        with patch('grp.getgrgid',return_value=SimpleNamespace(gr_name=self.user)):
            self.validate()
        self.assertEqual(path.read_text(),authorized_key(self.public))

    def test_unmanaged_account_shell_home_or_name_rejected(self):
        for field,value in (('pw_name','other'),('pw_shell','/bin/bash'),('pw_dir','/home/other')):
            original=getattr(self.account,field);setattr(self.account,field,value)
            with self.subTest(field=field),self.assertRaises(RuntimeError):self.validate()
            setattr(self.account,field,original)

    def test_root_or_application_ownership_rejected(self):
        for field in ('pw_uid','pw_gid'):
            for value in (0,21000):
                previous=getattr(self.account,field);setattr(self.account,field,value)
                with self.assertRaises(RuntimeError):self.validate()
                setattr(self.account,field,previous)

    def test_extra_group_or_unlocked_password_rejected(self):
        self.id_result='21001 27'
        with self.assertRaises(RuntimeError):self.validate()
        self.id_result='21001'
        for status in ('P','NP','unknown'):
            self.password_status=self.user+' '+status
            with self.assertRaises(RuntimeError):self.validate()

    def test_different_key_or_weaker_forced_restrictions_rejected(self):
        path=self.keys/self.user
        for text in (authorized_key(key(2)),self.public+'\n'):
            path.write_text(text)
            with self.assertRaises(RuntimeError):self.validate()
            self.assertEqual(path.read_text(),text)

    def test_changed_authorization_or_writable_files_rejected(self):
        self.auth.write_text('{}')
        with self.assertRaises(RuntimeError):self.validate()
        self.auth.write_text(json.dumps(self.policy))
        for path,mode in ((self.auth,0o600),(self.keys/self.user,0o644),(self.root/'gateway-shell',0o755)):
            path.chmod(0o666)
            with self.assertRaises(RuntimeError):self.validate()
            path.chmod(mode)

    def test_symlink_and_wrong_owner_rejected(self):
        path=self.keys/self.user;saved=self.base/'public';path.rename(saved);path.symlink_to(saved)
        with self.assertRaises(RuntimeError):self.validate()
        path.unlink();saved.rename(path)
        with patch.object(provisioning,'ROOT_UID',os.geteuid()+1),self.assertRaises(RuntimeError):self.validate()


if __name__=='__main__':unittest.main()
