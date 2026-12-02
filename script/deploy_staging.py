"""Unified framework-independent staging orchestration. Exact CI artifacts; no builds."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

import resolve_staging_artifacts as resolver
import deploy_staging_frontend as frontend
import manage_staging_config as configuration
from staging_pipeline_client import Client,PipelineError
from backend_release import atomic_json

ROOT=Path(__file__).resolve().parents[1]
JOURNALS=ROOT/'artifacts'/'operations'


def bundle(api,run_id):
    manifest=resolver.resolve(api,run_id,None)
    directory=Path('artifacts')/f'ci-{manifest["ci_run_id"]}-attempt-{manifest["run_attempt"]}'
    return manifest,directory.absolute()


def checked_file(directory,manifest,kind):
    path=directory/manifest['artifacts'][kind]['file']
    if path.is_symlink() or not path.is_file():raise PipelineError('verified artifact missing or unsafe')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    if digest!=manifest['artifacts'][kind]['archive_sha256']:raise PipelineError('cached verified artifact changed')
    return path


def invoke(args,stage):
    result=subprocess.run(args)
    if result.returncode:raise PipelineError(stage+' failed (exit '+str(result.returncode)+'); see component stage above')


def transport(args):
    result=['--ssh-target',args.ssh_target]
    if args.ssh_key:result+=['--ssh-key',args.ssh_key]
    if args.known_hosts:result+=['--known-hosts',args.known_hosts]
    return result


def note(state,stage):
    print('OPERATION '+state['id']+' stage='+stage,flush=True)
    try:
        JOURNALS.mkdir(parents=True,exist_ok=True)
        # Root's durable record is authoritative. Never journal private input/paths/output.
        atomic_json(JOURNALS/(state['id']+'.json'),{'id':state['id'],'owner':state['owner'],'mode':state['mode'],
            'stage':stage,'commit':(state.get('candidate') or {}).get('commit')})
    except OSError:print('WARNING local journal unavailable; use --status for authoritative VPS operation state',file=sys.stderr)


def fetch_frontend(client,state,which,directory):
    record=state[which];path=directory/record['artifacts']['frontend']['file']
    client.call('nt-pipeline get '+which,output=path)
    return checked_file(directory,record,'frontend')


def publish(client,state,path,args):
    note(state,'frontend-publication')
    try:
        invoke(['bash',str(ROOT/'script/deploy-staging-frontend.sh'),str(path),'--commit',state['candidate']['commit'],
            '--sha256',state['candidate']['artifacts']['frontend']['payload_sha256'],'--ci-run-id',str(state['candidate']['ci_run_id']),
            '--operation-id',state['id'],'--yes',*transport(args)],'frontend publication/invalidation/verification')
    except BaseException:
        # A returned failure means this publisher stopped. A killed parent/worker stays ambiguous.
        try:
            if client.require()['phase']=='frontend-running':client.stage('frontend-failed')
        except Exception:pass
        raise
    client.call('nt-pipeline finish');note(state,'completed')
    print('SUCCESS backend/frontend staging release verified; reservation released.',flush=True)


def baseline(api,candidate,directory,version):
    head=json.loads(frontend.aws('s3api','head-object','--bucket',frontend.BUCKET,'--key','index.html','--output','json'))
    metadata=head.get('Metadata',{});run=metadata.get('ci-run-id','');commit=metadata.get('commit','')
    if not re.fullmatch('[0-9]+',run) or not re.fullmatch('[0-9a-f]{40}',commit):raise PipelineError('existing frontend lacks CI metadata; establish a reviewed baseline before backend deployment')
    previous=version.get('frontend')
    if previous:
        if (previous['commit'],str(previous['ci_run_id']))!=(commit,run):raise PipelineError('S3 frontend differs from retained current release; review partial/out-of-band changes')
        return None,None
    if (candidate['commit'],str(candidate['ci_run_id']))==(commit,run):record,location=candidate,directory
    else:record,location=bundle(api,int(run))
    if record['commit']!=commit:raise PipelineError('baseline CI commit differs from current frontend metadata')
    artifact=checked_file(location,record,'frontend')
    with tempfile.TemporaryDirectory(prefix='northtrade-baseline-') as temporary:
        static=Path(temporary)/'static';static.mkdir()
        _,files=frontend.prepare_artifact(artifact,static,record['artifacts']['frontend']['payload_sha256'])
        frontend.verify_public(static,files)
    return record,artifact


def run(args):
    if not args.yes:raise PipelineError('explicit --yes required; no deployment performed')
    if args.config_only and not args.env_file:raise PipelineError('--config-only requires --env-file')
    recovery=bool(args.resume or args.recover_rollback or args.abandon)
    if sum(bool(value) for value in (args.resume,args.recover_rollback,args.abandon,args.rollback,args.config_only))>1:raise PipelineError('choose one normal/configuration/recovery/rollback mode')
    if (recovery or args.rollback) and (args.env_file or args.ci_run_id):raise PipelineError('recovery/rollback use retained state, not new artifacts/configuration')
    if args.config_only and args.ci_run_id:raise PipelineError('configuration-only mode does not select CI artifacts')
    if args.ci_run_id is not None and args.ci_run_id<=0:raise PipelineError('CI run ID must be positive')
    if args.env_file:
        if args.ssh_target.split('@')[0]!='northtrade-config':raise PipelineError('CI identity cannot replace configuration')
        configuration.private_input(args.env_file)  # Existing external-file policy; never copy/log it.
    client=Client(args.ssh_target,args.ssh_key,args.known_hosts)
    version=client.call('nt-pipeline version')
    if version.get('protocol')!=1:raise PipelineError('installed root helpers need the reviewed phase 5 helper-only update')
    state=None
    try:
        if recovery:
            identifier=args.resume or args.recover_rollback or args.abandon
            client.operation=identifier;state=client.require()
            if args.abandon:
                client.call('nt-pipeline '+('abandon-stopped' if args.acknowledge_stopped else 'abandon'))
                note(state,'abandoned-no-rollback');print('Reservation released only; application/configuration/database/S3 were NOT rolled back.');return
            if state['phase']=='frontend-running':
                if not args.acknowledge_stopped:raise PipelineError('frontend outcome is ambiguous; confirm prior publisher and AWS operations stopped, then use --acknowledge-stopped')
                client.stage('frontend-failed');state=client.require()
            if args.recover_rollback:
                state=client.call('nt-pipeline recover-rollback')
            elif state['phase'] not in ('backend-done','frontend-failed','frontend-done'):
                raise PipelineError('cannot safely replay ambiguous/failed backend or configuration; inspect retained state and existing guarded recovery before abandonment')
            if state['phase']=='frontend-done':client.call('nt-pipeline finish');note(state,'completed');return
        elif args.config_only:
            state=client.call('nt-pipeline begin config',data=b'{}');client.operation=state['id'];note(state,'configuration')
            invoke(['bash',str(ROOT/'script/manage-staging-config.sh'),'--env-file',str(args.env_file),'--config-only','--operation-id',state['id'],'--yes',*transport(args)],'configuration update')
            client.call('nt-pipeline finish');note(state,'completed');print('SUCCESS configuration-only; no GitHub/artifacts/AWS used.');return
        elif args.rollback:
            state=client.call('nt-pipeline begin rollback',data=b'{}');client.operation=state['id']
        else:
            if client.call('nt-pipeline inspect').get('id'):raise PipelineError('unfinished staging operation exists; inspect/recover it before downloading another release')
            api=resolver.GitHub(resolver.token());manifest,directory=bundle(api,args.ci_run_id)
            front=checked_file(directory,manifest,'frontend');back=checked_file(directory,manifest,'backend')
            prior,prior_file=baseline(api,manifest,directory,version)
            state=client.call('nt-pipeline begin deploy',data=json.dumps({'candidate':manifest,'baseline':prior}).encode());client.operation=state['id'];note(state,'retaining-frontends')
            retention=[('candidate',front)]
            if prior_file and prior['artifacts']['frontend']['archive_sha256']!=manifest['artifacts']['frontend']['archive_sha256']:retention.append(('previous',prior_file))
            for which,path in retention:
                with path.open('rb') as stream:
                    # No credentials: exact static ZIP bytes only; bounded at root receiver.
                    client.call('nt-pipeline put '+which+' '+str(path.stat().st_size),data=stream.read())
            invoke(['bash',str(ROOT/'script/deploy-staging-frontend.sh'),str(front),'--ci-run-id',str(manifest['ci_run_id']),'--preflight-only','--yes'],'read-only frontend/AWS preflight')
            note(state,'backend')
            command=['bash',str(ROOT/'script/deploy-staging-backend.sh'),'--restricted-ssh','--upgrade','--operation-id',state['id'],
                     '--ci-run-id',str(manifest['ci_run_id']),'--yes',*transport(args)]
            if args.env_file:command+=['--env-file',str(args.env_file)]
            invoke(command+[str(back)],'backend deployment/configuration/health')
            publish(client,state,front,args);return
        # Retained-artifact rollback/resume: no GitHub download, no rebuild.
        with tempfile.TemporaryDirectory(prefix='northtrade-recovery-') as temporary:
            front=fetch_frontend(client,state,'candidate',Path(temporary))
            invoke(['bash',str(ROOT/'script/deploy-staging-frontend.sh'),str(front),'--commit',state['candidate']['commit'],
                    '--ci-run-id',str(state['candidate']['ci_run_id']),'--preflight-only','--yes'],'rollback frontend/AWS preflight')
            if args.rollback or args.recover_rollback:
                note(state,'guarded-backend-rollback')
                invoke(['bash',str(ROOT/'script/deploy-staging-backend.sh'),'--restricted-ssh','--rollback','--operation-id',state['id'],'--yes',*transport(args)],'guarded backend rollback')
            publish(client,state,front,args)
    except BaseException:
        if state:
            note(state,'failed-or-interrupted')
            print('PARTIAL/INTERRUPTED operation='+state['id']+'. VPS operation record/artifacts retained; reservation may still be active—inspect status before retry. No database restore or blind rollback.',file=sys.stderr)
            print('Inspect: bash script/deploy-staging.sh --status. Frontend recovery: --resume '+state['id']+' --yes. Compatible partial rollback: --recover-rollback '+state['id']+' --yes. Ambiguous backend/configuration requires review; --abandon releases only the reservation.',file=sys.stderr)
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yes',action='store_true');parser.add_argument('--ci-run-id',type=int);parser.add_argument('--env-file',type=Path);parser.add_argument('--config-only',action='store_true')
    parser.add_argument('--rollback',action='store_true');parser.add_argument('--resume');parser.add_argument('--recover-rollback');parser.add_argument('--abandon');parser.add_argument('--acknowledge-stopped',action='store_true');parser.add_argument('--status',action='store_true')
    parser.add_argument('--ssh-target',default='northtrade-config@vmi3456682.contaboserver.net');parser.add_argument('--ssh-key');parser.add_argument('--known-hosts')
    args=parser.parse_args()
    if args.status:print(json.dumps(Client(args.ssh_target,args.ssh_key,args.known_hosts).call('nt-pipeline inspect'),indent=2));return
    run(args)


if __name__=='__main__':
    def interrupted(*_):raise PipelineError('interrupted; durable operation retained, no automatic unlock')
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGHUP,interrupted)
    try:main()
    except (PipelineError,resolver.ArtifactError,frontend.DeploymentError,configuration.ConfigError) as error:print('FAIL unified deployment: '+str(error),file=sys.stderr);sys.exit(1)
    except (Exception,KeyboardInterrupt):print('FAIL unified deployment: interrupted/tool/state failure; private details suppressed; inspect durable operation state',file=sys.stderr);sys.exit(1)
