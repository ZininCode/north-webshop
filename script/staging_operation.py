"""Root-owned durable cooperative staging reservation; caller holds the shared VPS flock."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
import uuid
import sys
sys.path.insert(0,str(Path(__file__).absolute().parent))
from backend_release import atomic_json,read_private

BASE=Path('/var/lib/northtrade-deploy')
LOCK=Path('/run/lock/northtrade-deploy.lock')
ROOT_UID=0


class OperationError(Exception):pass


def private(path,directory=False):
    info=path.lstat()
    if info.st_uid!=ROOT_UID or stat.S_IMODE(info.st_mode)!=(0o700 if directory else 0o600) or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise OperationError('unsafe protected operation state')


@contextmanager
def locked():
    fd=os.open(LOCK,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=ROOT_UID or stat.S_IMODE(info.st_mode)!=0o600:raise OperationError('unsafe shared lock')
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield fd
    except BlockingIOError:raise OperationError('another North Trade operation is executing') from None
    finally:os.close(fd)


def guard(actor=None,identifier=None):
    actor=actor or os.environ.get('SUDO_USER','');identifier=identifier or os.environ.get('NORTHTRADE_OPERATION','')
    path=BASE/'active-operation.json'
    if not path.exists():
        if identifier:raise OperationError('operation reservation is no longer active')
        return
    private(BASE,True);private(path);active=read_private(path)
    if (active['owner'],active['id'])!=(actor,identifier):raise OperationError('durable staging reservation is active; use status/recovery, never bypass it')


def release_record(value):
    if not isinstance(value,dict) or value.get('repository')!='ZininCode/north-webshop' or value.get('workflow')!='.github/workflows/ci.yml':raise OperationError('untrusted artifact manifest')
    if not re.fullmatch('[0-9a-f]{40}',str(value.get('commit',''))) or not isinstance(value.get('ci_run_id'),int) or value['ci_run_id']<=0:raise OperationError('invalid release provenance')
    result={'commit':value['commit'],'ci_run_id':value['ci_run_id'],'artifacts':{}}
    for kind in ('backend','frontend'):
        record=value['artifacts'][kind]
        if record['file']!=kind+'-'+value['commit']+'.zip':raise OperationError('invalid artifact filename')
        for field in ('archive_sha256','payload_sha256'):
            if not re.fullmatch('[0-9a-f]{64}',record[field]):raise OperationError('invalid artifact digest')
        result['artifacts'][kind]={field:record[field] for field in ('file','archive_sha256','payload_sha256')}
    return result


def same_release(left,right):
    return bool(left and right and left['commit']==right['commit'] and all(left['artifacts'][kind]['payload_sha256']==right['artifacts'][kind]['payload_sha256'] for kind in ('backend','frontend')))


class Operations:
    def __init__(self,actor,identifier=None):self.actor=actor;self.identifier=identifier

    def read(self):
        guard(self.actor,self.identifier);path=BASE/'operations'/(self.identifier+'.json');private(path)
        record=read_private(path)
        if record['owner']!=self.actor:raise OperationError('operation belongs to another identity')
        return record

    def write(self,record):
        record['updated']=time.time();atomic_json(BASE/'operations'/(record['id']+'.json'),record)

    def begin(self,mode,payload):
        if mode not in ('deploy','config','rollback'):raise OperationError('invalid operation mode')
        private(BASE,True)
        if (BASE/'active-operation.json').exists():raise OperationError('unfinished staging operation exists; inspect/recover it before another deployment')
        for name in ('operations','frontend'):
            path=BASE/name
            try:path.mkdir(mode=0o700)
            except FileExistsError:pass
            private(path,True)
        current=BASE/'frontend-current.json'
        previous=read_private(current) if current.exists() else None
        candidate=release_record(payload['candidate']) if payload.get('candidate') else None
        baseline=release_record(payload['baseline']) if payload.get('baseline') else None
        if mode=='deploy' and not candidate:raise OperationError('candidate manifest required')
        if mode=='rollback':
            previous_record=read_private(BASE/'last-operation.json')
            if previous_record['mode']!='deploy' or previous_record['phase']!='completed' or not same_release(previous_record['candidate'],previous) or not previous_record['previous']:
                raise OperationError('no matching previous complete frontend/backend deployment for rollback')
            candidate=previous_record['previous']
        if mode=='deploy' and (previous or baseline):
            from backend_release import BASE as application
            if (application/'current').resolve(strict=True).name!=(previous or baseline)['commit']:raise OperationError('current backend/frontend baseline differ; review partial deployment before starting another')
        if mode=='config' and (candidate or baseline):raise OperationError('configuration-only operation cannot include release artifacts')
        record={'id':uuid.uuid4().hex,'owner':self.actor,'mode':mode,'phase':'prepared','candidate':candidate,'previous':previous or baseline,'created':time.time()}
        self.identifier=record['id'];self.write(record)
        atomic_json(BASE/'active-operation.json',{'id':record['id'],'owner':self.actor})
        return record

    def phase(self,phase):
        record=self.read()
        allowed={'frontend-running':('backend-done','frontend-failed'),
                 'frontend-done':('frontend-running',), 'backend-running':('prepared',),
                 'backend-done':('backend-running',), 'backend-failed':('backend-running',),
                 'frontend-failed':('frontend-running',), 'config-running':('prepared',),
                 'config-done':('config-running',),'config-failed':('config-running',)}
        if phase not in allowed or record['phase'] not in allowed[phase]:raise OperationError('invalid operation phase transition')
        if record['mode']=='config' and not phase.startswith('config-'):raise OperationError('configuration-only operation cannot deploy artifacts')
        if record['mode']!='config' and phase.startswith('config-'):raise OperationError('configuration-only phase requires configuration mode')
        if phase in ('backend-running','frontend-running'):
            if not record['previous']:raise OperationError('verified previous frontend baseline required before application changes')
            self.archive(record['previous'])
            self.archive(record['candidate'])
        record['phase']=phase;self.write(record);return record

    def archive(self,release):
        path=BASE/'frontend'/(release['artifacts']['frontend']['archive_sha256']+'.zip');private(path)
        with path.open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=release['artifacts']['frontend']['archive_sha256']:raise OperationError('retained frontend digest mismatch')
        return path

    def store(self,which,size,stream):
        record=self.read()
        if record['phase']!='prepared' or which not in ('candidate','previous') or not record[which]:raise OperationError('frontend retention not allowed at this phase')
        release=record[which];expected=release['artifacts']['frontend'];parent=BASE/'frontend'
        fd,name=tempfile.mkstemp(prefix='.upload-',dir=parent)
        try:
            value=hashlib.sha256();remaining=size
            with os.fdopen(fd,'wb') as output:
                os.fchmod(output.fileno(),0o600)
                while remaining:
                    block=stream.read(min(1024*1024,remaining))
                    if not block:raise OperationError('incomplete frontend archive')
                    output.write(block);value.update(block);remaining-=len(block)
                output.flush();os.fsync(output.fileno())
            if stream.read(1) or value.hexdigest()!=expected['archive_sha256']:raise OperationError('frontend transfer checksum mismatch')
            from deploy_staging_frontend import prepare_artifact
            with tempfile.TemporaryDirectory(prefix='northtrade-frontend-check-') as temporary:
                prepare_artifact(Path(name),Path(temporary),expected['payload_sha256'])
            os.replace(name,parent/(expected['archive_sha256']+'.zip'))
            directory_fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(directory_fd)
            finally:os.close(directory_fd)
        finally:Path(name).unlink(missing_ok=True)
        return {'status':'retained'}

    def recover_rollback(self):
        record=self.read()
        if record['phase'] not in ('backend-done','frontend-failed'):raise OperationError('partial rollback requires a completed backend and stopped frontend publisher')
        record['recovered_from']=record['candidate'];record['candidate']=record['previous'];record['previous']=record['recovered_from']
        record['mode']='recovery-rollback';record['phase']='prepared';self.write(record);return record

    def finish(self,abandon=False,acknowledge=False):
        record=self.read()
        if abandon:
            if record['phase'] in ('frontend-running','backend-running','config-running') and not acknowledge:raise OperationError('ambiguous interrupted operation: confirm prior local/AWS workers stopped before releasing reservation')
            record['phase']='abandoned'
        else:
            if record['phase'] not in ('frontend-done','config-done'):raise OperationError('operation is not verified complete')
            if record['candidate']:
                self.archive(record['candidate']);atomic_json(BASE/'frontend-current.json',record['candidate'])
            record['phase']='completed'
        self.write(record)
        if not abandon and record['mode']!='config' and not same_release(record['candidate'],record['previous']):atomic_json(BASE/'last-operation.json',record)
        (BASE/'active-operation.json').unlink()
        fd=os.open(BASE,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return record


if __name__=='__main__':
    try:guard()
    except (Exception,KeyboardInterrupt):
        print('FAIL: durable staging reservation blocks this operation; inspect operation state before recovery',file=__import__('sys').stderr);raise SystemExit(1)
