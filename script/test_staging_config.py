"""Synthetic local configuration transactions. No VPS, real credentials or service operations."""
from contextlib import ExitStack,redirect_stdout,redirect_stderr
import copy
import fcntl
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'script'))
import staging_config as config
import manage_staging_config as client
import staging_backend_checks as checks
import backend_release as releases


def environment(password='synthetic-db',google='synthetic-google-secret'):
    text=(ROOT/'script/staging.env.example').read_text()
    return text.replace('WEBSHOP_DB_PASSWORD=""','WEBSHOP_DB_PASSWORD="'+password+'"').replace('WEBSHOP_GOOGLE_CLIENT_ID=""','WEBSHOP_GOOGLE_CLIENT_ID="synthetic-id"').replace('WEBSHOP_GOOGLE_CLIENT_SECRET=""','WEBSHOP_GOOGLE_CLIENT_SECRET="'+google+'"').encode()


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.temporary=self.stack.enter_context(tempfile.TemporaryDirectory(prefix='northtrade-config-test-'))
        self.stack.enter_context(patch.object(client.staging_ssh,'options',return_value=[]))
        self.base=Path(self.temporary);self.etc=self.base/'etc';self.etc.mkdir(mode=0o700)
        self.env=self.etc/'staging.env';self.env.write_bytes(environment());self.env.chmod(0o600)
        self.backups=self.base/'backups';self.backups.mkdir(mode=0o700)
        self.store=self.backups/'configurations'
        self.lock=self.base/'deploy.lock'
        self.current=self.base/'releases'/('a'*40);self.current.mkdir(parents=True)
        self.history=[{'rank':1,'version':'1','checksum':123,'success':1,'type':'SQL','script':'V1__fixture.sql'}]
        self.active=self.current;self.service_state='active';self.calls=[]
        self.stack.enter_context(patch.multiple(config,ROOT_UID=os.geteuid(),ROOT_GID=os.getegid(),ENVIRONMENT=self.env,STORE=self.store,DEPLOY_LOCK=self.lock))
        self.stack.enter_context(patch.object(checks,'protected_environment_info',return_value=self.env.lstat()))
        self.stack.enter_context(patch.object(config,'service_property',side_effect=self.property))
        self.stack.enter_context(patch.object(config,'bounded',side_effect=self.command))
        self.release=SimpleNamespace(BASE=self.base,atomic_json=releases.atomic_json,read_private=lambda path:json.loads(path.read_text()),
            release_metadata=lambda path: {'commit':path.name,'jar_sha256':'1'*64,'ci_run_id':'1'},history=lambda:copy.deepcopy(self.history),migration_plan=lambda *_args,**_kwargs:False)
        self.manager=config.Manager(checks,self.release,'local-config')
        self.stack.enter_context(patch.object(self.manager,'current_release',side_effect=lambda:self.active))
        self.native=self.stack.enter_context(patch.object(self.manager,'native_validate'))
        self.health=self.stack.enter_context(patch.object(self.manager,'health'))

    def property(self,name):
        return {'User':'northtrade','EnvironmentFiles':'/etc/northtrade/staging.env (ignore_errors=no)',
                'Environment':'','PassEnvironment':'','UnsetEnvironment':'','ActiveState':self.service_state,
                'MainPID':'0' if self.service_state=='inactive' else '123'}[name]

    def command(self,args,**kwargs):
        self.calls.append(args)
        if args[:2]==['systemctl','stop']:self.service_state='inactive'
        if args[:2]==['systemctl','start']:self.service_state='active'
        return ''

    def prepare(self,data=None):return self.manager.prepare(data or environment(password='new-synthetic-db'))['transaction']

    def test_complete_template_has_empty_credentials_and_is_not_deployable(self):
        template=(ROOT/'script/staging.env.example').read_bytes()
        settings=checks.parse_environment_file(template.decode())
        self.assertEqual(settings['SPRING_PROFILES_ACTIVE'],'google')
        for name in checks.PRIVATE_KEYS:self.assertEqual(settings[name],'')
        with self.assertRaises(config.ConfigError):config.validate_bytes(template,checks)

    def test_profile_seed_isolation_and_loader_injection_are_rejected(self):
        for old,new in [('SPRING_PROFILES_ACTIVE=google','SPRING_PROFILES_ACTIVE=local,google'),
                        ('classpath:db/migration,classpath:db/local','classpath:db/migration'),
                        ('northtrade_staging?','other_schema?')]:
            with self.subTest(new=new),self.assertRaises(config.ConfigError):config.validate_bytes(environment().replace(old.encode(),new.encode()),checks)
        with self.assertRaises(config.ConfigError):config.validate_bytes(environment()+b'LD_PRELOAD=/tmp/unsafe\n',checks)

    def test_config_only_replaces_atomically_and_restarts_once(self):
        original=self.env.read_bytes();candidate=environment(password='new-synthetic-db')
        result=self.manager.apply_only(candidate);directory=self.store/result['transaction']
        self.assertEqual(result['status'],'committed');self.assertEqual(self.env.read_bytes(),candidate)
        self.assertEqual((directory/'previous.env').read_bytes(),original)
        self.assertEqual(self.env.stat().st_mode&0o777,0o600)
        self.assertEqual(self.env.stat().st_uid,os.geteuid())
        self.assertEqual((directory/'previous.env').stat().st_mode&0o777,0o600)
        self.assertFalse((directory/'candidate.env').exists())
        self.assertEqual(sum(call[:2]==['systemctl','start'] for call in self.calls),1)
        self.assertEqual(sum(call[:2]==['systemctl','stop'] for call in self.calls),1)
        self.assertTrue(all(call[-1]=='northtrade.service' for call in self.calls))

    def test_identical_config_is_noop(self):
        self.assertEqual(self.manager.apply_only(self.env.read_bytes()),{'transaction':None,'status':'unchanged'})
        self.assertEqual(self.calls,[]);self.assertFalse(self.store.exists())

    def test_native_candidate_rejection_leaves_config_and_service_untouched(self):
        original=self.env.read_bytes();self.native.side_effect=config.ConfigError('synthetic credential failure')
        with self.assertRaises(config.ConfigError):self.manager.apply_only(environment(password='bad-synthetic'))
        self.assertEqual(self.env.read_bytes(),original);self.assertEqual(self.calls,[])

    def test_abort_removes_prepared_secret_and_preserves_backup(self):
        identifier=self.prepare();self.manager.abort(identifier)
        self.assertFalse((self.store/identifier/'candidate.env').exists())
        self.assertTrue((self.store/identifier/'previous.env').is_file())
        self.assertEqual(self.calls,[])

    def test_expired_prepared_cleanup_never_removes_backups(self):
        identifier=self.prepare();directory,state=self.manager.transaction(identifier)
        state['created_unix']=0;self.manager.save(directory,state)
        self.manager.cleanup_stale_prepared()
        self.assertFalse((directory/'candidate.env').exists());self.assertTrue((directory/'previous.env').exists())
        self.assertEqual(self.env.read_bytes(),environment())

    def test_concurrent_config_and_symlink_candidate_are_rejected(self):
        identifier=self.prepare();self.env.write_bytes(environment(password='concurrent-synthetic'));self.service_state='inactive'
        with self.assertRaisesRegex(config.ConfigError,'concurrently'):self.manager.activate(identifier)
        self.assertFalse(self.env.read_bytes()==environment(password='new-synthetic-db'))
        self.manager.abort(identifier)
        self.env.write_bytes(environment());self.service_state='active';identifier=self.prepare()
        candidate=self.store/identifier/'candidate.env';candidate.unlink();candidate.symlink_to(self.env);self.service_state='inactive'
        with self.assertRaisesRegex(config.ConfigError,'regular file'):self.manager.activate(identifier)
        self.manager.abort(identifier);self.assertFalse(candidate.exists())

    def test_failed_health_restores_old_config_when_credentials_still_valid(self):
        original=self.env.read_bytes();self.health.side_effect=[config.ConfigError('synthetic unhealthy'),None]
        with self.assertRaisesRegex(config.ConfigError,'restored and healthy'):self.manager.apply_only(environment(password='new-synthetic-db'))
        self.assertEqual(self.env.read_bytes(),original)
        self.assertFalse(list(self.store.glob('*/candidate.env')))
        self.assertEqual(self.service_state,'active')

    def test_revoked_old_database_credentials_block_rollback(self):
        identifier=self.prepare();self.service_state='inactive';self.manager.activate(identifier);self.manager.mark_started(identifier)
        candidate=self.env.read_bytes();self.native.side_effect=config.ConfigError('old database credential invalid')
        with self.assertRaises(config.ConfigError):self.manager.restore(identifier)
        self.assertEqual(self.env.read_bytes(),candidate)

    def test_google_rotation_requires_explicit_old_credential_verification(self):
        identifier=self.prepare(environment(google='new-synthetic-google'));self.service_state='inactive'
        self.manager.activate(identifier);self.manager.mark_started(identifier)
        with self.assertRaisesRegex(config.ConfigError,'Google credential validity'):self.manager.restore(identifier)
        self.manager.restore(identifier,previous_oauth_valid=True)
        self.assertEqual(self.env.read_bytes(),environment())

    def test_migration_change_or_possible_pending_migration_blocks_rollback(self):
        for pending in (False,True):
            self.service_state='active';self.env.write_bytes(environment());identifier=self.prepare()
            self.service_state='inactive';self.manager.activate(identifier);self.manager.mark_started(identifier)
            directory,state=self.manager.transaction(identifier)
            if pending:state['migrations_pending']=True;self.manager.save(directory,state)
            else:self.history.append({'synthetic':'changed'})
            with self.assertRaisesRegex(config.ConfigError,'migrations changed'):self.manager.restore(identifier)
            self.assertNotEqual(self.env.read_bytes(),environment())
            self.history=self.history[:1]

    def test_invalid_manual_rollback_does_not_stop_service(self):
        with self.assertRaises(config.ConfigError):self.manager.rollback_only('f'*32)
        self.assertEqual(self.calls,[])

    def test_combined_prepare_activate_do_not_start_backend_and_bind_rollback_state(self):
        identifier=self.prepare();work=self.base/'backend-work';work.mkdir(mode=0o700)
        target=self.base/'releases'/('b'*40);target.mkdir()
        record={'previous':{'commit':self.current.name},'candidate':{'commit':target.name},'before_history':copy.deepcopy(self.history),
                'environment_sha256':config.sha(environment()),'migrations_pending':False}
        releases.atomic_json(work/'transaction.json',record)
        def context(_work,state,_identifier):return json.loads((work/'transaction.json').read_text())
        with patch.object(self.manager,'backend_context',side_effect=context):
            self.service_state='inactive';self.manager.activate(identifier,work);self.active=target
            self.manager.mark_started(identifier,work);self.service_state='active';self.manager.commit(identifier,work)
            self.assertEqual(self.calls,[])  # Parent backend owns the only stop/start.
            applied=json.loads((work/'transaction.json').read_text())
            self.assertEqual(applied['configuration_transaction'],identifier)
            self.assertEqual(applied['environment_sha256'],config.sha(self.env.read_bytes()))
            self.service_state='inactive';self.manager.restore(identifier,work)
            restored=json.loads((work/'transaction.json').read_text())
            self.assertEqual(restored['environment_sha256'],config.sha(environment()))

    def test_authorization_excludes_ci_even_if_misconfigured_as_configuration_user(self):
        policy=self.etc/'deployment-auth.json';policy.write_text(json.dumps({'configuration_users':['local-config','northtrade-ci'],'ci_users':['northtrade-ci']}));policy.chmod(0o600)
        with patch.object(config,'AUTH',policy):
            config.authorize('local-config')
            for actor in ('northtrade-ci','unapproved'):
                with self.assertRaisesRegex(config.ConfigError,'not authorized'):config.authorize(actor)

    def test_no_env_file_does_not_read_or_transfer_configuration(self):
        with patch.object(client,'private_input',side_effect=AssertionError('unexpected read')),patch.object(client,'remote',side_effect=AssertionError('unexpected SSH')):
            self.assertIsNone(client.prepare_optional())

    def test_local_private_file_permissions_and_repository_location(self):
        self.assertEqual(client.private_input(self.env),environment())
        self.env.chmod(0o644)
        with self.assertRaises(config.ConfigError):client.private_input(self.env)
        with self.assertRaises(config.ConfigError):client.private_input(ROOT/'script/staging.env.example')

    def test_stdin_transfer_targets_fixed_helper_and_never_uses_pty_or_scp(self):
        data=environment();identifier='1'*32
        response=SimpleNamespace(returncode=0,stdout=json.dumps({'transaction':identifier,'status':'prepared'}).encode(),stderr=b'')
        with patch.object(client.subprocess,'run',return_value=response) as ssh:
            self.assertEqual(client.remote('local-config@host','prepare',data)['transaction'],identifier)
        args=ssh.call_args.args[0];self.assertIn('-T',args);self.assertNotIn('-t',args)
        self.assertIn('nt-config prepare',args[-1])
        self.assertFalse(any('synthetic-db' in str(arg) for arg in args))
        self.assertEqual(ssh.call_args.kwargs['input'],config.sha(data).encode()+b'\n'+data)

    def test_native_temporary_secret_is_removed_even_when_validation_fails(self):
        with patch.object(checks,'native_probe',return_value=None):
            with self.assertRaises(config.ConfigError):config.Manager.native_validate(self.manager,environment())
        self.assertFalse(list(self.etc.glob('.staging.env.*')))

    def test_native_probe_accepts_stricter_root_0600_candidate_for_legacy_0640_source(self):
        settings=checks.parse_environment_file(environment().decode());report=checks.native_payload(settings,False)
        original=SimpleNamespace(st_gid=999,st_mode=0o100640)
        candidate=SimpleNamespace(st_uid=0,st_gid=0,st_mode=0o100600)
        with patch.object(checks,'protected_environment_info',return_value=original),patch.object(Path,'lstat',return_value=candidate),patch.object(checks,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(report))):
            self.assertIsNotNone(checks.native_probe(False,Path('/etc/northtrade/.staging.env.test1234')))
            candidate.st_mode=0o100644
            self.assertIsNone(checks.native_probe(False,Path('/etc/northtrade/.staging.env.test1234')))

    def test_private_transfer_checksum_and_limit(self):
        data=environment();packet=config.sha(data).encode()+b'\n'+data
        with patch.object(config.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(packet))):
            self.assertEqual(config.read_payload(),data)
        for broken in (b'0'*64+b'\n'+data,packet+b'x'*config.MAX_BYTES):
            with patch.object(config.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(broken))),self.assertRaises(config.ConfigError):config.read_payload()

    def test_ssh_failure_does_not_echo_secret_bearing_output(self):
        response=SimpleNamespace(returncode=1,stdout=b'private synthetic stdout',stderr=b'private synthetic secret echo')
        with patch.object(client.subprocess,'run',return_value=response),self.assertRaises(config.ConfigError) as error:
            client.remote('local-config@host','prepare',environment())
        self.assertNotIn('private synthetic',str(error.exception))

    def test_combined_backend_transport_and_failure_cleanup(self):
        from test_staging_deployment import DeploymentTests
        fixture=DeploymentTests();fixture.setUp()
        try:
            commands=fixture.directory/'bin';log=fixture.directory/'combined-log'
            script='#!/bin/sh\nprintf "%s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\ncase "$*" in *"nt-config prepare"*) echo \'{"transaction":"11111111111111111111111111111111","status":"prepared"}\' ;; *"nt-config abort"*) echo \'{"transaction":"11111111111111111111111111111111","status":"abort"}\' ;; *nt-upload*) echo \'{"ticket":"22222222222222222222222222222222","status":"uploaded"}\' ;; *nt-deploy*) exit "$NORTHTRADE_DEPLOY_EXIT" ;; esac\nexit 0\n'
            (commands/'ssh').write_text(script)
            (commands/'scp').write_text('#!/bin/sh\nprintf "scp %s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\nexit 0\n')
            key=self.base/'test-key';pin=self.base/'test-pin'
            for path in (key,pin):path.write_text('synthetic test only');path.chmod(0o600)
            for exit_code in (0,1):
                log.write_text('')
                result=subprocess.run(['bash',str(ROOT/'script/deploy-staging-backend.sh'),'--upgrade','--restricted-ssh','--ssh-key',str(key),'--known-hosts',str(pin),'--ci-run-id','46494995206','--env-file',str(self.env),'--yes','--non-interactive',str(fixture.artifact)],env=dict(fixture.env,NORTHTRADE_TRANSPORT_LOG=str(log),NORTHTRADE_DEPLOY_EXIT=str(exit_code)),capture_output=True,text=True)
                self.assertEqual(result.returncode,exit_code,result.stderr)
                text=log.read_text()
                self.assertIn('nt-config prepare',text)
                self.assertIn('nt-deploy',text)
                self.assertIn('11111111111111111111111111111111',text)
                self.assertEqual('nt-config abort' in text,exit_code!=0)
                self.assertNotIn('synthetic-db',text+result.stdout+result.stderr)
                self.assertFalse(any('staging.env' in line for line in text.splitlines() if line.startswith('scp ')))
        finally:fixture.tearDown()

    def test_source_privileged_helper_cannot_run_as_installed_code(self):
        with self.assertRaisesRegex(config.ConfigError,'administratively installed'):config.trusted_modules()

    def test_inherited_backend_lock_remains_held_after_config_child_context(self):
        fd=os.open(self.lock,os.O_RDWR|os.O_CREAT,0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:saved=os.dup(9)
        except OSError:saved=None
        os.dup2(fd,9)
        try:
            with config.operation_locks(shared_backend=True):pass
            another=os.open(self.lock,os.O_RDWR)
            try:
                with self.assertRaises(BlockingIOError):fcntl.flock(another,fcntl.LOCK_EX|fcntl.LOCK_NB)
            finally:os.close(another)
        finally:
            if saved is not None:os.dup2(saved,9);os.close(saved)
            else:os.close(9)
            os.close(fd)


if __name__=='__main__':unittest.main()
