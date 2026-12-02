"""Root-owned fixed-path operation dispatcher. Uploaded data is never privileged code."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import secrets
import subprocess
import sys
import tempfile
import time
import uuid

INSTALL=Path('/usr/local/libexec/northtrade')
sys.path.insert(0,str(INSTALL))
from northtrade_protocol import Denied,parse,USERS,CI_USER
from backend_release import atomic_json,read_private

STORE=Path('/var/lib/northtrade-deploy/tickets')
FILES=('operate','gateway','gateway-shell','manage-config','privileged_deployment.py','ssh_gateway.py','northtrade_protocol.py',
       'staging_operation.py','deploy_staging_frontend.py','staging_config.py','staging_backend_checks.py','backend_release.py','inspect_staging_failure.py',
       'deploy-staging-backend-remote.sh','deploy-staging-backend.sh')


def trusted():
    if Path(__file__).absolute()!=INSTALL/'privileged_deployment.py' or os.geteuid()!=0:raise Denied('installed privileged dispatcher required')
    for directory in (INSTALL,*INSTALL.parents):
        info=directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022:raise Denied('unsafe helper directory')
    for name in FILES:
        info=(INSTALL/name).lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022:raise Denied('untrusted helper')


def authorize(actor):
    from staging_config import AUTH,private_file,protected_directory
    protected_directory(AUTH.parent);private_file(AUTH)
    policy=json.loads(AUTH.read_text())
    if actor not in USERS or actor not in policy.get('deployment_users',[]):raise Denied('deployment caller not authorized')


def ticket(identifier,actor):
    if not re.fullmatch('[0-9a-f]{32}',identifier):raise Denied('invalid ticket')
    record=read_private(STORE/(identifier+'.json'))
    if record['owner']!=actor or record['expires']<time.time() or record['status']!='uploaded':raise Denied('ticket expired/consumed or belongs to another identity')
    directory=Path(record['directory']);info=directory.lstat()
    if not re.fullmatch(r'/tmp/northtrade-upload\.[A-Za-z0-9]{8}',str(directory)) or not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700:raise Denied('invalid protected artifact directory')
    return directory,record


def new_upload():
    for _ in range(10):
        path=Path('/tmp/northtrade-upload.'+secrets.token_hex(4))
        try:path.mkdir(mode=0o700);return path
        except FileExistsError:continue
    raise Denied('cannot allocate private upload')


def upload(request,actor,stream):
    directory=new_upload()
    # The backend engine's existing path format uses eight characters.
    if not re.fullmatch(r'/tmp/northtrade-upload\.[A-Za-z0-9]{8}',str(directory)):raise Denied('unexpected upload directory')
    complete=False
    try:
        value=hashlib.sha256();remaining=request['size']
        with (directory/'app.jar').open('xb') as output:
            os.chmod(directory/'app.jar',0o600)
            while remaining:
                block=stream.read(min(1024*1024,remaining))
                if not block:raise Denied('incomplete artifact')
                output.write(block);value.update(block);remaining-=len(block)
            output.flush();os.fsync(output.fileno())
        if stream.read(1) or value.hexdigest()!=request['sha256']:raise Denied('artifact size/checksum mismatch')
        result=subprocess.run(['/bin/bash',str(INSTALL/'deploy-staging-backend.sh'),'--check-only','--commit',request['commit'],
            '--sha256',request['sha256'],'--ci-run-id',request['ci_run_id'],str(directory/'app.jar')],capture_output=True,timeout=60)
        if result.returncode:raise Denied('artifact failed executable JAR validation')
        identifier=uuid.uuid4().hex
        record=dict(request,owner=actor,directory=str(directory),expires=time.time()+3600,status='uploaded')
        atomic_json(STORE/(identifier+'.json'),record);complete=True
        return {'ticket':identifier,'status':'uploaded'}
    finally:
        if not complete:
            (directory/'app.jar').unlink(missing_ok=True);directory.rmdir()


def verify_active(commit,digest):
    if Path('/opt/northtrade/current').resolve().name!=commit:return False
    from backend_release import release_metadata,migration_plan,history,sample_enabled
    current=Path('/opt/northtrade/current').resolve(strict=True)
    if release_metadata(current)['jar_sha256']!=digest:raise Denied('active JAR differs from candidate')
    migration_plan(current/'app.jar',history(),after=True,include_samples=sample_enabled())
    for url in ('http://127.0.0.1:8082/api/health','https://trade.northgenetics.org/api/health'):
        okay=False
        for _ in range(3):
            result=subprocess.run(['curl','--silent','--fail','--connect-timeout','2','--max-time','5','--max-filesize','4096',url],capture_output=True,timeout=7)
            try:okay=result.returncode==0 and json.loads(result.stdout)=={'status':'UP'}
            except ValueError:okay=False
            if okay:break
        if not okay:raise Denied('already-current backend readiness failed')
    print('Backend already current: JAR, migrations and local/public readiness verified; restart skipped.',file=sys.stderr,flush=True)
    return True


def deploy(identifier,actor,configuration=None):
    if configuration and actor==CI_USER:raise Denied('CI cannot apply configuration')
    directory,record=ticket(identifier,actor)
    # Consume atomically before mutation. Two sessions cannot deploy the same ticket.
    import fcntl
    with (STORE/(identifier+'.json')).open('r') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        directory,record=ticket(identifier,actor)
        record['status']='consumed';atomic_json(STORE/(identifier+'.json'),record)
        if os.environ.get('NORTHTRADE_OPERATION'):
            import staging_operation
            target=staging_operation.Operations(actor,os.environ['NORTHTRADE_OPERATION']).read()['candidate']
            if record['commit']!=target['commit'] or record['sha256']!=target['artifacts']['backend']['payload_sha256'] or str(record['ci_run_id'])!=str(target['ci_run_id']):raise Denied('backend artifact differs from reserved CI release')
            if not configuration and verify_active(record['commit'],record['sha256']):return 0
        operation='--approved-upgrade' if Path('/opt/northtrade/current').is_symlink() else '--approved-first-deployment'
        args=['/bin/bash',str(INSTALL/'deploy-staging-backend-remote.sh'),operation,str(directory),record['commit'],record['sha256'],record['ci_run_id']]
        if configuration:args.append(configuration)
        return subprocess.run(args,pass_fds=(9,)).returncode


def execute():
    trusted();actor=os.environ.get('SUDO_USER','');authorize(actor)
    line=sys.stdin.buffer.readline(4097)
    if len(line)>4096 or not line.endswith(b'\n'):raise Denied('invalid request header')
    header=json.loads(line)
    if set(header)!={'command'}:raise Denied('invalid request fields')
    request=parse(header['command'],actor);action=request['action']
    import staging_operation as operations
    identifier=request.get('operation_id');operation=operations.Operations(actor,identifier)
    if identifier:os.environ['NORTHTRADE_OPERATION']=identifier
    else:os.environ.pop('NORTHTRADE_OPERATION',None)
    if action=='pipeline':
        command=request['pipeline_action']
        if command=='version':
            path=operations.BASE/'frontend-current.json'
            print(json.dumps({'protocol':1,'frontend':read_private(path) if path.exists() else None}));return 0
        if command=='inspect':
            path=operations.BASE/'active-operation.json'
            if not path.exists():print(json.dumps({'active':None}));return 0
            pointer=read_private(path);record=read_private(operations.BASE/'operations'/(pointer['id']+'.json'))
            print(json.dumps(record));return 0
        if command=='begin':
            data=sys.stdin.buffer.read(65537)
            if len(data)>65536:raise Denied('operation metadata too large')
            record=operation.begin(request['mode'],json.loads(data));print(json.dumps(record));return 0
        if not identifier:raise Denied('operation context required')
        record=operation.read()
        if command=='recover-rollback':print(json.dumps(operation.recover_rollback()))
        elif command=='put':print(json.dumps(operation.store(request['which'],request['size'],sys.stdin.buffer)))
        elif command=='get':
            with operation.archive(record[request['which']]).open('rb') as stream:__import__('shutil').copyfileobj(stream,sys.stdout.buffer)
        elif command=='stage':print(json.dumps(operation.phase(request['phase'])))
        else:
            if command=='finish' and record.get('candidate'):
                if not verify_active(record['candidate']['commit'],record['candidate']['artifacts']['backend']['payload_sha256']):raise Denied('backend release changed before pipeline completion')
            print(json.dumps(operation.finish(command!='finish',command=='abandon-stopped')))
        return 0
    if action not in ('status','capabilities'):operations.guard(actor,identifier)

    if action=='upload':print(json.dumps(upload(request,actor,sys.stdin.buffer)));return 0
    if action=='deploy':
        if identifier:operation.phase('backend-running')
        code=deploy(request['ticket'],actor,request.get('configuration_transaction'))
        if identifier:operation.phase('backend-done' if code==0 else 'backend-failed')
        return code
    if action=='rollback':
        directory=str(new_upload())
        if identifier:
            from backend_release import rollback_target
            candidate=operation.read()['candidate'];operation.phase('backend-running')
            if verify_active(candidate['commit'],candidate['artifacts']['backend']['payload_sha256']):
                operation.phase('backend-done');return 0
            selected=rollback_target()
            if selected['commit']!=candidate['commit'] or selected['jar_sha256']!=candidate['artifacts']['backend']['payload_sha256']:raise Denied('backend/frontend rollback targets differ')
        code=subprocess.run(['/bin/bash',str(INSTALL/'deploy-staging-backend-remote.sh'),'--approved-rollback',directory,'0'*40,'0'*64,'unspecified'],pass_fds=(9,)).returncode
        if identifier:operation.phase('backend-done' if code==0 else 'backend-failed')
        return code
    if action=='config':
        # Recheck the separate configuration policy even though the SSH parser rejects CI.
        from staging_config import authorize as authorize_config
        authorize_config(actor)
        args=[str(INSTALL/'manage-config'),request['config_action'],'--yes']
        if request.get('transaction'):args+=['--transaction',request['transaction']]
        if request.get('previous_oauth_valid'):args+=['--previous-oauth-valid']
        data=sys.stdin.buffer.read(65602) if request['config_action'] in ('apply','prepare') else b''
        track=identifier and request['config_action']=='apply'
        if track:operation.phase('config-running')
        result=subprocess.run(args,input=data,pass_fds=(9,),capture_output=True)
        if result.returncode==0 and identifier and request['config_action']=='prepare':
            reply=json.loads(result.stdout)
            if reply.get('transaction'):
                state=operation.read();state['configuration_transaction']=reply['transaction'];operation.write(state)
        sys.stdout.buffer.write(result.stdout);sys.stderr.buffer.write(result.stderr)
        if track:operation.phase('config-done' if result.returncode==0 else 'config-failed')
        return result.returncode
    if action=='capabilities':
        print(json.dumps({'identity':actor,'artifact_deployment':True,'configuration_management':actor!=CI_USER,'shell':False}));return 0
    result=subprocess.run(['systemctl','show','northtrade.service','-p','ActiveState','-p','SubState','-p','UnitFileState'],capture_output=True,text=True,timeout=10)
    if result.returncode:raise Denied('status unavailable')
    values={}
    for line in result.stdout.splitlines():
        key,_,value=line.partition('=')
        if key in ('ActiveState','SubState','UnitFileState') and re.fullmatch('[a-z-]+',value):values[key]=value
    print(json.dumps(values));return 0


def main():
    import staging_operation
    with staging_operation.locked() as fd:
        os.dup2(fd,9);os.environ['NORTHTRADE_LOCK_HELD']='1'
        try:return execute()
        finally:
            if fd!=9:os.close(9)


if __name__=='__main__':
    try:sys.exit(main())
    except Denied as error:print('DENIED: '+str(error),file=sys.stderr);sys.exit(126)
    except __import__('staging_operation').OperationError as error:print('FAIL operation: '+str(error),file=sys.stderr);sys.exit(1)
    except (Exception,KeyboardInterrupt):print('FAIL: approved operation unavailable; private details suppressed',file=sys.stderr);sys.exit(1)
