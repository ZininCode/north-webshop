"""Synthetic unified deployment/lease tests. No VPS, AWS, builds or actual credentials."""
from contextlib import ExitStack,redirect_stdout,redirect_stderr
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import backend_release
import deploy_staging as unified
import staging_operation as operations
import northtrade_protocol as protocol
from test_ci_artifacts import archives
BLOBS=archives()


def manifest(commit='a'*40,run=42):
    blobs=BLOBS
    import zipfile
    result={'repository':'ZininCode/north-webshop','workflow':'.github/workflows/ci.yml','commit':commit,'ci_run_id':run,'run_attempt':1,'artifacts':{}}
    for kind,data in blobs.items():
        with zipfile.ZipFile(io.BytesIO(data)) as archive:digest=archive.read('SHA256SUMS').decode().split()[0]
        result['artifacts'][kind]={'file':kind+'-'+commit+'.zip','archive_sha256':hashlib.sha256(data).hexdigest(),'payload_sha256':digest}
    return result


class OperationTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.base=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.store=self.base/'state';self.store.mkdir(mode=0o700)
        self.application=self.base/'app';self.application.mkdir();(self.application/'current').symlink_to('releases/'+('a'*40))
        (self.application/'releases'/('a'*40)).mkdir(parents=True)
        self.stack.enter_context(patch.multiple(operations,BASE=self.store,LOCK=self.base/'lock',ROOT_UID=os.geteuid()))
        self.stack.enter_context(patch.object(backend_release,'BASE',self.application))
        def read(path):operations.private(path);return json.loads(path.read_text())
        self.stack.enter_context(patch.object(operations,'read_private',side_effect=read))
        self.actor=protocol.LOCAL_USER;self.previous=manifest();self.candidate=manifest('b'*40,43)
        self.operation=operations.Operations(self.actor)

    def begin(self,mode='deploy'):
        return self.operation.begin(mode,{'candidate':self.candidate,'baseline':self.previous} if mode=='deploy' else {})

    def retain(self):
        data=BLOBS['frontend']
        for which in ('previous','candidate'):self.operation.store(which,len(data),io.BytesIO(data))

    def test_second_actor_and_same_actor_cannot_begin_while_reserved(self):
        self.begin()
        for actor in protocol.USERS:
            with self.assertRaises(operations.OperationError):operations.Operations(actor).begin('config',{})

    def test_other_identity_or_missing_token_cannot_use_reservation(self):
        state=self.begin()
        with self.assertRaises(operations.OperationError):operations.guard(protocol.CI_USER,state['id'])
        with self.assertRaises(operations.OperationError):operations.guard(self.actor,'')
        operations.guard(self.actor,state['id'])

    def test_backend_and_frontend_require_retained_baseline_and_candidate(self):
        self.begin()
        with self.assertRaises((OSError,operations.OperationError)):self.operation.phase('backend-running')
        self.retain();self.operation.phase('backend-running');self.operation.phase('backend-done')
        self.operation.phase('frontend-running');self.operation.phase('frontend-done');self.operation.finish()
        self.assertFalse((self.store/'active-operation.json').exists())
        current=json.loads((self.store/'frontend-current.json').read_text())
        self.assertEqual(current['commit'],'b'*40)
        self.assertTrue(self.operation.archive(operations.release_record(self.previous)).exists())

    def test_frontend_cannot_run_before_backend(self):
        self.begin();self.retain()
        with self.assertRaises(operations.OperationError):self.operation.phase('frontend-running')

    def test_interruption_survives_new_manager_and_requires_explicit_acknowledgment(self):
        state=self.begin();self.retain();self.operation.phase('backend-running')
        recovered=operations.Operations(self.actor,state['id'])
        self.assertEqual(recovered.read()['phase'],'backend-running')
        with self.assertRaises(operations.OperationError):recovered.finish(abandon=True)
        recovered.finish(abandon=True,acknowledge=True)
        self.assertEqual(json.loads((self.store/'operations'/(state['id']+'.json')).read_text())['phase'],'abandoned')
        self.assertTrue(recovered.archive(operations.release_record(self.previous)).exists())

    def test_failed_backend_never_enables_frontend_or_silent_unlock(self):
        self.begin();self.retain();self.operation.phase('backend-running');self.operation.phase('backend-failed')
        with self.assertRaises(operations.OperationError):self.operation.phase('frontend-running')
        with self.assertRaises(operations.OperationError):self.operation.finish()
        self.assertTrue((self.store/'active-operation.json').exists())

    def test_frontend_failure_can_retry_without_backend_replay(self):
        self.begin();self.retain();self.operation.phase('backend-running');self.operation.phase('backend-done')
        self.operation.phase('frontend-running');self.operation.phase('frontend-failed');self.operation.phase('frontend-running')
        self.assertEqual(self.operation.read()['phase'],'frontend-running')

    def test_bad_frontend_checksum_is_not_retained(self):
        self.begin()
        with self.assertRaises(operations.OperationError):self.operation.store('candidate',3,io.BytesIO(b'bad'))
        self.assertEqual(list((self.store/'frontend').iterdir()),[])

    def test_corrupt_previous_frontend_blocks_backend(self):
        self.begin();self.retain()
        path=self.operation.archive(operations.release_record(self.previous));path.write_bytes(b'changed')
        with self.assertRaises(operations.OperationError):self.operation.phase('backend-running')

    def test_no_completion_before_verification(self):
        self.begin()
        with self.assertRaises(operations.OperationError):self.operation.finish()

    def test_configuration_only_state_has_no_release_artifacts(self):
        self.begin('config');self.operation.phase('config-running');self.operation.phase('config-done');self.operation.finish()
        self.assertFalse((self.store/'frontend-current.json').exists())
        self.assertFalse((self.store/'last-operation.json').exists())

    def test_rollback_uses_previous_complete_pair(self):
        self.begin();self.retain();self.operation.phase('backend-running');self.operation.phase('backend-done');self.operation.phase('frontend-running');self.operation.phase('frontend-done');self.operation.finish()
        state=operations.Operations(self.actor).begin('rollback',{})
        self.assertEqual(state['candidate']['commit'],self.previous['commit'])

    def test_partial_rollback_uses_recorded_pair_and_still_requires_backend_first(self):
        self.begin();self.retain();self.operation.phase('backend-running');self.operation.phase('backend-done')
        self.operation.phase('frontend-running');self.operation.phase('frontend-failed')
        state=self.operation.recover_rollback()
        self.assertEqual(state['candidate']['commit'],self.previous['commit'])
        self.assertEqual(state['recovered_from']['commit'],self.candidate['commit'])
        with self.assertRaises(operations.OperationError):self.operation.phase('frontend-running')
        self.operation.phase('backend-running');self.operation.phase('backend-done');self.operation.phase('frontend-running')

    def test_ambiguous_backend_cannot_request_partial_rollback(self):
        self.begin();self.retain();self.operation.phase('backend-running')
        with self.assertRaises(operations.OperationError):self.operation.recover_rollback()

    def test_noop_does_not_discard_previous_real_release_pair(self):
        first=self.begin();self.retain();self.operation.phase('backend-running');self.operation.phase('backend-done');self.operation.phase('frontend-running');self.operation.phase('frontend-done');self.operation.finish()
        (self.application/'current').unlink();(self.application/'releases'/('b'*40)).mkdir();(self.application/'current').symlink_to('releases/'+('b'*40))
        second=operations.Operations(self.actor);second.begin('deploy',{'candidate':manifest('b'*40,44)})
        second.phase('backend-running');second.phase('backend-done');second.phase('frontend-running');second.phase('frontend-done');second.finish()
        last=json.loads((self.store/'last-operation.json').read_text())
        self.assertEqual(last['id'],first['id'])
        self.assertEqual(operations.Operations(self.actor).begin('rollback',{})['candidate']['commit'],'a'*40)

    def test_flock_blocks_other_process_description_without_erasing_state(self):
        self.begin()
        with operations.locked():
            with self.assertRaises(operations.OperationError):
                with operations.locked():pass
        self.assertTrue((self.store/'active-operation.json').exists())

    def test_shared_flock_is_inherited_but_cannot_be_reacquired_independently(self):
        import subprocess,sys
        try:saved=os.dup(9)
        except OSError:saved=None
        try:
            with operations.locked() as fd:
                os.dup2(fd,9)
                code='import os,fcntl,sys; fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB); other=os.open(sys.argv[1],os.O_RDWR); blocked=False\ntry: fcntl.flock(other,fcntl.LOCK_EX|fcntl.LOCK_NB)\nexcept BlockingIOError: blocked=True\nassert blocked'
                result=subprocess.run([sys.executable,'-c',code,str(self.base/'lock')],pass_fds=(9,),capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                if fd!=9:os.close(9)
        finally:
            if saved is not None:os.dup2(saved,9);os.close(saved)

    def test_root_config_payload_framing_keeps_secrets_out_of_operation_record(self):
        import privileged_deployment as dispatcher
        import staging_config
        state=self.begin('config')
        data=b'0'*64+b'\nsynthetic-private-environment'
        frame=json.dumps({'command':'nt-operation '+state['id']+' nt-config apply'}).encode()+b'\n'+data
        response=SimpleNamespace(returncode=0,stdout=b'{"transaction":null,"status":"unchanged"}',stderr=b'')
        output=SimpleNamespace(buffer=io.BytesIO());errors=SimpleNamespace(buffer=io.BytesIO())
        with patch.object(dispatcher,'trusted'),patch.object(dispatcher,'authorize'),patch.object(staging_config,'authorize'),patch.dict(os.environ,SUDO_USER=self.actor),patch.object(dispatcher.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(frame))),patch.object(dispatcher.sys,'stdout',output),patch.object(dispatcher.sys,'stderr',errors),patch.object(dispatcher.subprocess,'run',return_value=response) as invoked:
            self.assertEqual(dispatcher.execute(),0)
        self.assertEqual(invoked.call_args.kwargs['input'],data)
        self.assertEqual(self.operation.read()['phase'],'config-done')
        self.assertNotIn('synthetic-private',json.dumps(self.operation.read()))
        self.assertEqual(json.loads(output.buffer.getvalue())['status'],'unchanged')

    def test_root_finish_refuses_backend_drift_before_unlocking(self):
        import privileged_deployment as dispatcher
        state=self.begin();self.retain();self.operation.phase('backend-running');self.operation.phase('backend-done');self.operation.phase('frontend-running');self.operation.phase('frontend-done')
        frame=json.dumps({'command':'nt-operation '+state['id']+' nt-pipeline finish'}).encode()+b'\n'
        with patch.object(dispatcher,'trusted'),patch.object(dispatcher,'authorize'),patch.dict(os.environ,SUDO_USER=self.actor),patch.object(dispatcher.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(frame))),patch.object(dispatcher,'verify_active',return_value=False),self.assertRaises(protocol.Denied):
            dispatcher.execute()
        self.assertTrue((self.store/'active-operation.json').exists())
        self.assertEqual(self.operation.read()['phase'],'frontend-done')

    def test_protocol_preserves_ci_configuration_denial_inside_context(self):
        for command in ('nt-config apply','nt-deploy '+'a'*32+' '+'b'*32,'nt-pipeline begin config'):
            with self.assertRaises(protocol.Denied):protocol.parse('nt-operation '+'a'*32+' '+command,protocol.CI_USER)
        parsed=protocol.parse('nt-operation '+'a'*32+' nt-pipeline put candidate 100',protocol.CI_USER)
        self.assertEqual(parsed['operation_id'],'a'*32)
        with self.assertRaises(protocol.Denied):protocol.parse('nt-operation '+'a'*32+' nt-operation '+'b'*32+' nt-status',self.actor)


class UnifiedTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.base=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.manifest=manifest('b'*40,43);self.events=[]
        for kind,data in BLOBS.items():(self.base/self.manifest['artifacts'][kind]['file']).write_bytes(data)
        self.state={'id':'c'*32,'owner':protocol.LOCAL_USER,'mode':'deploy','phase':'prepared','candidate':self.manifest,'previous':manifest()}
        self.client=SimpleNamespace(operation=None,call=self.call,require=lambda:self.state,stage=lambda value:self.events.append(('stage',value)))
        self.stack.enter_context(patch.object(unified,'Client',return_value=self.client))
        self.stack.enter_context(patch.object(unified,'note',side_effect=lambda state,stage:self.events.append(('note',stage))))
        self.stack.enter_context(patch.object(unified,'invoke',side_effect=lambda args,stage:self.events.append(('invoke',stage,args))))
        self.stack.enter_context(patch.object(unified.configuration,'private_input',return_value=b'synthetic-private'))
        self.stack.enter_context(redirect_stdout(io.StringIO()));self.stack.enter_context(redirect_stderr(io.StringIO()))

    def args(self,**changes):
        values=dict(yes=True,ci_run_id=None,env_file=None,config_only=False,resume=None,recover_rollback=None,abandon=None,rollback=False,acknowledge_stopped=False,
                    ssh_target=protocol.LOCAL_USER+'@vmi3456682.contaboserver.net',ssh_key=None,known_hosts=None)
        return SimpleNamespace(**dict(values,**changes))

    def call(self,command,data=None,output=None):
        self.events.append(('ssh',command))
        if command=='nt-pipeline version':return {'protocol':1,'frontend':manifest()}
        if command=='nt-pipeline inspect':return {'active':None}
        if command.startswith('nt-pipeline begin'):return self.state
        return {}

    def test_first_baseline_reuses_candidate_and_verifies_public_bytes(self):
        head=json.dumps({'Metadata':{'commit':self.manifest['commit'],'ci-run-id':str(self.manifest['ci_run_id'])}})
        with patch.object(unified.frontend,'aws',return_value=head),patch.object(unified.frontend,'verify_public') as verified,patch.object(unified,'bundle',side_effect=AssertionError('redundant download')):
            record,path=unified.baseline(object(),self.manifest,self.base,{'frontend':None})
        self.assertEqual(record,self.manifest);self.assertEqual(path.name,self.manifest['artifacts']['frontend']['file']);verified.assert_called_once()

    def test_baseline_drift_and_missing_metadata_stop_before_backend(self):
        for head in ({'Metadata':{}},{'Metadata':{'commit':'a'*40,'ci-run-id':'42'}}):
            with patch.object(unified.frontend,'aws',return_value=json.dumps(head)),self.assertRaises(unified.PipelineError):
                unified.baseline(object(),self.manifest,self.base,{'frontend':self.manifest})

    def test_config_only_never_resolves_artifacts_or_accesses_aws(self):
        with patch.object(unified.resolver,'token',side_effect=AssertionError('GitHub used')),patch.object(unified,'bundle',side_effect=AssertionError('download used')),patch.object(unified.frontend,'aws',side_effect=AssertionError('AWS used')):
            unified.run(self.args(config_only=True,env_file=Path('/private/staging.env')))
        calls=[e[2] for e in self.events if e[0]=='invoke']
        self.assertEqual(len(calls),1);self.assertIn('--config-only',calls[0]);self.assertIn('--operation-id',calls[0])

    def deploy(self,**args):
        with patch.object(unified.resolver,'token',return_value='synthetic-token'),patch.object(unified,'bundle',return_value=(self.manifest,self.base)) as resolver,patch.object(unified,'baseline',return_value=(None,None)):
            unified.run(self.args(**args))
        return resolver

    def test_latest_or_explicit_run_selection_and_backend_before_frontend(self):
        for run in (None,43):
            self.events.clear();resolved=self.deploy(ci_run_id=run)
            self.assertEqual(resolved.call_args.args[1],run)
            stages=[e[1] for e in self.events if e[0]=='invoke']
            self.assertEqual(stages,['read-only frontend/AWS preflight','backend deployment/configuration/health','frontend publication/invalidation/verification'])
            backend=next(e[2] for e in self.events if e[:2]==('invoke','backend deployment/configuration/health'))
            self.assertIn('--restricted-ssh',backend);self.assertNotIn('--env-file',backend)

    def test_combined_configuration_is_passed_only_to_backend(self):
        self.deploy(env_file=Path('/private/staging.env'))
        calls=[e[2] for e in self.events if e[0]=='invoke']
        self.assertIn('--env-file',calls[1]);self.assertNotIn('--env-file',calls[0]);self.assertNotIn('--env-file',calls[2])

    def test_backend_failure_does_not_publish_frontend_or_finish(self):
        def fail(args,stage):
            self.events.append(('invoke',stage,args))
            if stage.startswith('backend deployment'):raise unified.PipelineError('synthetic backend failure')
        with patch.object(unified,'invoke',side_effect=fail),self.assertRaises(unified.PipelineError):self.deploy()
        self.assertFalse(any(e[:2]==('invoke','frontend publication/invalidation/verification') for e in self.events))
        self.assertNotIn(('ssh','nt-pipeline finish'),self.events)

    def test_frontend_failure_retains_reservation_and_no_automatic_backend_rollback(self):
        self.state['phase']='frontend-running'
        def fail(args,stage):
            self.events.append(('invoke',stage,args))
            if stage.startswith('frontend publication'):raise unified.PipelineError('synthetic frontend failure')
        with patch.object(unified,'invoke',side_effect=fail),self.assertRaises(unified.PipelineError):self.deploy()
        self.assertIn(('stage','frontend-failed'),self.events)
        self.assertNotIn(('ssh','nt-pipeline finish'),self.events)
        self.assertFalse(any('--rollback' in e[2] for e in self.events if e[0]=='invoke'))

    def test_ci_cannot_supply_environment_file(self):
        with self.assertRaises(unified.PipelineError):unified.run(self.args(env_file=Path('/private/staging.env'),ssh_target=protocol.CI_USER+'@vmi3456682.contaboserver.net'))
        self.assertEqual(self.events,[])

    def test_explicit_authorization_and_invalid_combinations_fail_before_ssh(self):
        for values in ({'yes':False},{'config_only':True},{'config_only':True,'env_file':Path('/private/env'),'ci_run_id':43},{'resume':'a'*32,'env_file':Path('/private/env')}):
            with self.assertRaises(unified.PipelineError):unified.run(self.args(**values))
        self.assertEqual(self.events,[])

    def test_resume_ambiguous_backend_never_replays_artifacts_or_config(self):
        self.state['phase']='backend-running'
        with patch.object(unified.resolver,'token',side_effect=AssertionError('GitHub')),self.assertRaises(unified.PipelineError):unified.run(self.args(resume='c'*32))
        self.assertFalse(any(e[0]=='invoke' for e in self.events))


if __name__=='__main__':unittest.main()
