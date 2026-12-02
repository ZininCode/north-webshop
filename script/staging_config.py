"""Fixed-path privileged staging configuration transactions. stdout contains only safe JSON."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time
import uuid

ROOT_UID=0
ROOT_GID=0
INSTALL=Path('/usr/local/libexec/northtrade')
ENVIRONMENT=Path('/etc/northtrade/staging.env')
AUTH=Path('/etc/northtrade/deployment-auth.json')
STORE=Path('/var/backups/northtrade/configurations')
DEPLOY_LOCK=Path('/run/lock/northtrade-deploy.lock')
SERVICE='northtrade.service'
LOCATIONS='classpath:db/migration,classpath:db/local'
MAX_BYTES=65536
ALLOWED=set(('SPRING_PROFILES_ACTIVE SERVER_ADDRESS WEBSHOP_PORT WEBSHOP_FRONTEND_URL WEBSHOP_SECURE_COOKIE '
 'WEBSHOP_DB_URL WEBSHOP_DB_USERNAME WEBSHOP_DB_PASSWORD WEBSHOP_GOOGLE_CLIENT_ID WEBSHOP_GOOGLE_CLIENT_SECRET '
 'WEBSHOP_GOOGLE_REDIRECT_URI SERVER_FORWARD_HEADERS_STRATEGY SPRING_FLYWAY_LOCATIONS JAVA_HOME '
 'SERVER_PORT SERVER_SERVLET_SESSION_COOKIE_SECURE SERVER_SERVLET_SESSION_COOKIE_HTTP_ONLY '
 'SERVER_SERVLET_SESSION_COOKIE_SAME_SITE SPRING_JPA_HIBERNATE_DDL_AUTO SPRING_FLYWAY_ENABLED '
 'SPRING_DATASOURCE_URL SPRING_DATASOURCE_USERNAME SPRING_DATASOURCE_PASSWORD').split())


class ConfigError(Exception): pass


def sha(data): return hashlib.sha256(data).hexdigest()


def validate_bytes(data,checks):
    if len(data)>MAX_BYTES: raise ConfigError('environment exceeds 64 KiB')
    try: settings=checks.parse_environment_file(data.decode('utf-8'))
    except (ValueError,UnicodeError): raise ConfigError('invalid EnvironmentFile syntax; values suppressed') from None
    unknown=set(settings)-ALLOWED
    if unknown: raise ConfigError('unapproved environment variable(s): '+','.join(sorted(unknown))+'; values suppressed')
    failures=checks.runtime_failures(settings)
    if failures: raise ConfigError('; '.join(failures))  # Existing validator emits names/rules only.
    if settings.get('SPRING_PROFILES_ACTIVE')!='google': raise ConfigError('SPRING_PROFILES_ACTIVE must remain google')
    if settings.get('SPRING_FLYWAY_LOCATIONS')!=LOCATIONS: raise ConfigError('SPRING_FLYWAY_LOCATIONS must preserve schema and synthetic migrations')
    return settings


def private_file(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=ROOT_UID or info.st_gid!=ROOT_GID or stat.S_IMODE(info.st_mode)!=0o600:
        raise ConfigError('expected root-owned 0600 regular file')
    return info


def protected_directory(path,mode=None):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=ROOT_UID or stat.S_IMODE(info.st_mode)&0o022:
        raise ConfigError('unsafe protected directory')
    if mode is not None and stat.S_IMODE(info.st_mode)!=mode: raise ConfigError('private directory must be 0700')


def trusted_modules():
    if Path(__file__).absolute()!=INSTALL/'staging_config.py': raise ConfigError('privileged helper must be administratively installed at the fixed root-owned path')
    for path in [INSTALL,*INSTALL.parents]: protected_directory(path)
    result=[]
    for name in ('staging_config','staging_backend_checks','backend_release'):
        path=INSTALL/(name+'.py');info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=ROOT_UID or stat.S_IMODE(info.st_mode)&0o022:
            raise ConfigError('privileged helper/dependency is not trusted root-owned code')
        if name!='staging_config':
            spec=importlib.util.spec_from_file_location('trusted_'+name,path)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);result.append(module)
    return result


def authorize(caller):
    protected_directory(AUTH.parent);private_file(AUTH)
    policy=json.loads(AUTH.read_text())
    allowed=policy.get('configuration_users',[]);ci=policy.get('ci_users',[])
    if not isinstance(allowed,list) or not isinstance(ci,list) or not all(isinstance(v,str) and re.fullmatch('[a-z_][a-z0-9_-]*',v) for v in allowed+ci):
        raise ConfigError('invalid root-owned authorization policy')
    if caller not in allowed or caller in ci: raise ConfigError('caller is not authorized for configuration management (CI denied)')


def bounded(command,timeout=20):
    try: result=subprocess.run(command,capture_output=True,text=True,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired): raise ConfigError('service/tool operation unavailable or timed out') from None
    if result.returncode: raise ConfigError('service/tool operation failed; private output suppressed')
    return result.stdout.strip()


def service_property(name): return bounded(['systemctl','show',SERVICE,'--property='+name,'--value'])


@contextmanager
def operation_locks(shared_backend=False):
    descriptors=[]
    try:
        if shared_backend:
            # Root backend Bash opens fd 9 after sudo. Its child inherits the SAME locked open
            # file description. SSH/sudo callers cannot manufacture this root-only descriptor.
            info=os.fstat(9);expected=DEPLOY_LOCK.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=ROOT_UID or (info.st_ino,info.st_dev)!=(expected.st_ino,expected.st_dev):
                raise ConfigError('combined update requires the inherited backend lock')
            fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
            # Do NOT unlock inherited fd 9; that would release the parent backend transaction.
        else:
            fd=os.open(DEPLOY_LOCK,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600);descriptors.append(fd)
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=ROOT_UID: raise ConfigError('unsafe deployment lock')
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fd=os.open(ENVIRONMENT.parent/'.staging-env.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600);descriptors.append(fd)
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=ROOT_UID or stat.S_IMODE(info.st_mode)!=0o600:raise ConfigError('unsafe configuration lock')
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    except BlockingIOError:
        raise ConfigError('another deployment/configuration operation holds the lock') from None
    finally:
        for fd in descriptors:os.close(fd)


class Manager:
    def __init__(self,checks,releases,caller):
        self.checks=checks;self.releases=releases;self.caller=caller

    def transaction(self,identifier):
        if not re.fullmatch('[0-9a-f]{32}',identifier):raise ConfigError('invalid configuration transaction ID')
        directory=STORE/identifier
        if not directory.exists():raise ConfigError('configuration transaction/backup does not exist')
        protected_directory(STORE,0o700);protected_directory(directory,0o700)
        private_file(directory/'state.json');state=json.loads((directory/'state.json').read_text())
        if state['owner']!=self.caller:raise ConfigError('configuration transaction belongs to a different operator')
        return directory,state

    def save(self,directory,state): self.releases.atomic_json(directory/'state.json',state)

    def current_release(self):
        path=(self.releases.BASE/'current').resolve(strict=True)
        self.releases.release_metadata(path)
        return path

    def native_validate(self,data):
        # Only the private systemd validation process sees values. Never source EnvironmentFile.
        fd,name=tempfile.mkstemp(prefix='.staging.env.',dir=ENVIRONMENT.parent)
        try:
            with os.fdopen(fd,'wb') as stream:
                os.fchown(stream.fileno(),ROOT_UID,ROOT_GID);os.fchmod(stream.fileno(),0o600)
                stream.write(data);stream.flush();os.fsync(stream.fileno())
            report=self.checks.native_probe(True,Path(name))
            if report is None:raise ConfigError('native environment probe unavailable; values suppressed')
            if report['problems']:raise ConfigError('; '.join(report['problems']))
            missing=[name for name,present in report['presence'].items() if not present]
            if missing:raise ConfigError('native required credential missing: '+','.join(missing)+'; values suppressed')
            database=report['database']
            if not database:raise ConfigError('native application MySQL check unavailable')
            failed=[name for name in self.checks.DATABASE_FLAGS if not database[name]]
            if failed:raise ConfigError('native application MySQL check failed: '+','.join(failed)+'; category='+database['error']+'; values suppressed')
        finally: Path(name).unlink(missing_ok=True)

    def read_environment(self):
        self.checks.protected_environment_info()
        return ENVIRONMENT.read_bytes()

    def atomic_environment(self,data):
        fd,name=tempfile.mkstemp(prefix='.staging.env.',dir=ENVIRONMENT.parent)
        try:
            with os.fdopen(fd,'wb') as stream:
                os.fchown(stream.fileno(),ROOT_UID,ROOT_GID);os.fchmod(stream.fileno(),0o600)
                stream.write(data);stream.flush();os.fsync(stream.fileno())
            os.replace(name,ENVIRONMENT)
            parent=os.open(ENVIRONMENT.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(parent)
            finally:os.close(parent)
        finally:Path(name).unlink(missing_ok=True)

    def prepare(self,data):
        validate_bytes(data,self.checks)
        if service_property('User')!='northtrade' or service_property('EnvironmentFiles')!='/etc/northtrade/staging.env (ignore_errors=no)':
            raise ConfigError('unexpected North Trade service user/environment-file reference')
        for name in ('Environment','PassEnvironment','UnsetEnvironment'):
            if service_property(name):raise ConfigError('unexpected unit environment override: '+name)
        if service_property('ActiveState')!='active':raise ConfigError('configuration update requires the current backend to be active')
        original=self.read_environment();validate_bytes(original,self.checks)
        self.native_validate(data)
        source_info=ENVIRONMENT.lstat()
        if original==data and source_info.st_gid==ROOT_GID and stat.S_IMODE(source_info.st_mode)==0o600:return {'transaction':None,'status':'unchanged'}
        baseline=self.current_release();before=self.releases.history()
        self.releases.migration_plan(baseline/'app.jar',before,after=True,include_samples=True)
        # Only North Trade's existing private backup tree is used.
        protected_directory(STORE.parent,0o700)
        if not STORE.exists():STORE.mkdir(mode=0o700)
        protected_directory(STORE,0o700)
        identifier=uuid.uuid4().hex;directory=STORE/identifier;directory.mkdir(mode=0o700)
        try:
            for name,contents in [('previous.env',original),('candidate.env',data)]:
                fd=os.open(directory/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,'wb') as stream:
                    os.fchown(stream.fileno(),ROOT_UID,ROOT_GID);stream.write(contents);stream.flush();os.fsync(stream.fileno())
            state={'owner':self.caller,'status':'prepared','baseline_release':str(baseline),'target_release':str(baseline),
                'before_sha256':sha(original),'after_sha256':sha(data),'before_history':before,
                'created_unix':int(time.time()),'started':False,'migrations_pending':False}
            self.save(directory,state)
        except BaseException:
            (directory/'candidate.env').unlink(missing_ok=True);raise
        return {'transaction':identifier,'status':'prepared'}

    def backend_context(self,work,state,identifier):
        if work is None:return None
        if not re.fullmatch(r'(?:/run/northtrade-deploy|/var/lib/northtrade-deploy/backend)\.[A-Za-z0-9]{8}',str(work)):raise ConfigError('invalid backend transaction directory')
        protected_directory(work,0o700)
        record=self.releases.read_private(work/'transaction.json')
        if record['previous']['commit']!=Path(state['baseline_release']).name or record['before_history']!=state['before_history']:
            raise ConfigError('backend/configuration transactions do not share the same baseline')
        if record.get('configuration_transaction') not in (None,identifier):raise ConfigError('backend configuration transaction mismatch')
        return record

    def activate(self,identifier,work=None):
        try:self._activate(identifier,work)
        except BaseException:
            try:
                directory,state=self.transaction(identifier);self.cleanup_candidate(directory)
                if state['status']=='prepared':state['status']='aborted';self.save(directory,state)
            except BaseException:
                raise ConfigError('configuration activation failed; protected temporary cleanup needs review; transaction='+identifier) from None
            raise

    def _activate(self,identifier,work=None):
        directory,state=self.transaction(identifier)
        if state['status']!='prepared':raise ConfigError('configuration transaction is not prepared')
        if self.current_release()!=Path(state['baseline_release']) or self.releases.history()!=state['before_history']:
            raise ConfigError('release/migration state changed since configuration preparation')
        if sha(self.read_environment())!=state['before_sha256']:raise ConfigError('configuration changed concurrently; replacement refused')
        private_file(directory/'candidate.env');candidate=(directory/'candidate.env').read_bytes()
        if sha(candidate)!=state['after_sha256']:raise ConfigError('staged configuration checksum mismatch')
        record=self.backend_context(work,state,identifier)
        if record is not None:
            if record['environment_sha256']!=state['before_sha256'] or record.get('configuration_transaction') not in (None,identifier):raise ConfigError('backend configuration baseline mismatch')
            target=self.releases.BASE/'releases'/record['candidate']['commit'];self.releases.release_metadata(target)
            state['migrations_pending']=bool(record['migrations_pending']);state['target_release']=str(target)
        if service_property('MainPID')!='0' or service_property('ActiveState') not in ('inactive','failed'):raise ConfigError('backend must be stopped before atomic configuration replacement')
        state['status']='activating';self.save(directory,state)
        self.atomic_environment(candidate)
        state['status']='applied';self.save(directory,state)
        (directory/'candidate.env').unlink(missing_ok=True)
        if record is not None:
            record.update(environment_sha256=state['after_sha256'],previous_environment_sha256=state['before_sha256'],configuration_transaction=identifier)
            self.releases.atomic_json(work/'transaction.json',record)

    def mark_started(self,identifier,work=None):
        directory,state=self.transaction(identifier)
        if state['status']!='applied':raise ConfigError('configuration is not ready for backend startup')
        if work:self.backend_context(work,state,identifier)
        state['started']=True;self.save(directory,state)

    def cleanup_candidate(self,directory): (directory/'candidate.env').unlink(missing_ok=True)

    def abort(self,identifier):
        directory,state=self.transaction(identifier)
        if state['status'] not in ('prepared','aborted','rolled_back'):
            raise ConfigError('applied configuration cannot be aborted blindly; guarded rollback required')
        self.cleanup_candidate(directory);state['status']='aborted';self.save(directory,state)

    def restore(self,identifier,work=None,previous_oauth_valid=False,validate_only=False,validate_credentials=True):
        directory,state=self.transaction(identifier)
        if state['status'] in ('prepared','aborted'):
            if not validate_only:self.abort(identifier)
            return
        if state['status']=='rolled_back':return
        current=self.read_environment()
        if sha(current) not in (state['before_sha256'],state['after_sha256']):raise ConfigError('configuration rollback blocked: concurrent configuration change')
        if self.releases.history()!=state['before_history'] or (state['started'] and state['migrations_pending']):
            raise ConfigError('configuration rollback blocked: migrations changed or could have started')
        if str(self.current_release()) not in (state['baseline_release'],state['target_release']):raise ConfigError('configuration rollback blocked: active release changed')
        private_file(directory/'previous.env');previous=(directory/'previous.env').read_bytes()
        if sha(previous)!=state['before_sha256']:raise ConfigError('configuration backup checksum mismatch')
        before=validate_bytes(previous,self.checks);after=validate_bytes(current,self.checks)
        if not previous_oauth_valid and any(before[name]!=after[name] for name in ('WEBSHOP_GOOGLE_CLIENT_ID','WEBSHOP_GOOGLE_CLIENT_SECRET')):
            raise ConfigError('configuration rollback blocked: previous Google credential validity requires explicit operator verification')
        record=self.backend_context(work,state,identifier)
        if validate_credentials:self.native_validate(previous)  # Old DB credentials must still connect.
        if validate_only:return
        if service_property('MainPID')!='0':raise ConfigError('stop North Trade before restoring configuration')
        self.atomic_environment(previous)
        if record is not None:
            record['environment_sha256']=state['before_sha256'];self.releases.atomic_json(work/'transaction.json',record)
        self.cleanup_candidate(directory);state['status']='rolled_back';self.save(directory,state)

    def commit(self,identifier,work=None):
        directory,state=self.transaction(identifier)
        if state['status']!='applied' or sha(self.read_environment())!=state['after_sha256']:raise ConfigError('configuration commit state mismatch')
        if str(self.current_release())!=state['target_release']:raise ConfigError('configuration commit release mismatch')
        if work:self.backend_context(work,state,identifier)
        rows=self.releases.history()
        if not state['migrations_pending'] and rows!=state['before_history']:raise ConfigError('unexpected migration change during configuration update')
        self.releases.migration_plan(self.current_release()/'app.jar',rows,after=True,include_samples=True)
        self.cleanup_candidate(directory);state['status']='committed';self.save(directory,state)

    def health(self):
        for label,url in [('local','http://127.0.0.1:8082/api/health'),('public','https://trade.northgenetics.org/api/health')]:
            for attempt in range(20):
                result=self.checks.run(['curl','--silent','--fail','--connect-timeout','2','--max-time','5','--max-filesize','4096','--dump-header','-',url],timeout=7)
                try:
                    if result and result.returncode==0:
                        parts=re.split(r'\r?\n\r?\n',result.stdout)
                        headers,body=parts[-2],parts[-1]
                        if re.search(r'^cache-control:.*no-store',headers,re.I|re.M) and json.loads(body)=={'status':'UP'} and service_property('ActiveState')=='active':break
                except (ValueError,TypeError,IndexError):pass
                if attempt==19:raise ConfigError(label+' readiness verification failed after bounded retries; response suppressed')
                time.sleep(2)

    def apply_only(self,data):
        result=self.prepare(data);identifier=result['transaction']
        if not identifier:return result
        directory,_=self.transaction(identifier)
        try:
            bounded(['systemctl','stop',SERVICE],timeout=50)
            self.activate(identifier);self.mark_started(identifier)
            bounded(['systemctl','start','--no-block',SERVICE])
            self.health();self.commit(identifier)
            return {'transaction':identifier,'status':'committed'}
        except BaseException as original:
            try:
                bounded(['systemctl','stop',SERVICE],timeout=50)
                self.restore(identifier)
                bounded(['systemctl','start','--no-block',SERVICE]);self.health()
            except BaseException as recovery:
                reason=str(recovery) if isinstance(recovery,ConfigError) else 'private recovery/IO check failed'
                raise ConfigError('configuration update failed; transaction='+identifier+'; rollback blocked/failed: '+reason+'; North Trade stopped or unverified, backup retained') from None
            raise ConfigError('configuration update failed; transaction='+identifier+'; previous configuration restored and healthy (requested update failed)') from original
        finally:self.cleanup_candidate(directory)

    def rollback_only(self,identifier,previous_oauth_valid=False):
        directory,state=self.transaction(identifier)
        if state['status'] in ('prepared','aborted','rolled_back'):
            if state['status']!='rolled_back':self.abort(identifier)
            return {'transaction':identifier,'status':'rolled_back'}
        self.restore(identifier,previous_oauth_valid=previous_oauth_valid,validate_only=True)
        bounded(['systemctl','stop',SERVICE],timeout=50)
        self.restore(identifier,previous_oauth_valid=previous_oauth_valid,validate_credentials=False)
        bounded(['systemctl','start','--no-block',SERVICE]);self.health()
        return {'transaction':identifier,'status':'rolled_back'}

    def cleanup_stale_prepared(self):
        if not STORE.exists():return
        protected_directory(STORE,0o700)
        for directory in STORE.iterdir():
            if not re.fullmatch('[0-9a-f]{32}',directory.name):continue
            protected_directory(directory,0o700)
            if not (directory/'state.json').exists():
                if time.time()-directory.stat().st_mtime>3600:self.cleanup_candidate(directory)
                continue
            private_file(directory/'state.json');state=json.loads((directory/'state.json').read_text())
            if state['owner']!=self.caller:continue
            if state['status']=='prepared' and time.time()-state['created_unix']>3600:self.abort(directory.name)
            elif state['status'] in ('activating','applied','aborted','rolled_back','committed'):self.cleanup_candidate(directory)



def read_payload():
    payload=sys.stdin.buffer.read(MAX_BYTES+66)
    if len(payload)>MAX_BYTES+65 or len(payload)<65 or payload[64:65]!=b'\n':raise ConfigError('invalid/oversized private configuration transfer')
    expected=payload[:64].decode('ascii');data=payload[65:]
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ConfigError('configuration transfer checksum mismatch')
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('apply','prepare','activate','mark-started','restore-for-backend','commit','abort','rollback','cleanup'))
    parser.add_argument('--yes',action='store_true');parser.add_argument('--transaction');parser.add_argument('--backend-work',type=Path)
    parser.add_argument('--previous-oauth-valid',action='store_true')
    args=parser.parse_args()
    if not args.yes or os.geteuid()!=0:raise ConfigError('explicit --yes and privileged installed helper required')
    os.umask(0o077)
    checks,releases=trusted_modules();caller=os.environ.get('SUDO_USER','');authorize(caller)
    if args.action not in ('apply','prepare','cleanup') and (not args.transaction or not re.fullmatch('[0-9a-f]{32}',args.transaction)):raise ConfigError('configuration transaction ID required')
    if args.action in ('activate','mark-started','restore-for-backend','commit') and args.backend_work is None:raise ConfigError('combined operation requires backend transaction context')
    manager=Manager(checks,releases,caller)
    with operation_locks(args.backend_work is not None or os.environ.get('NORTHTRADE_LOCK_HELD')=='1'):
        module_info=(INSTALL/'staging_operation.py').lstat()
        if not stat.S_ISREG(module_info.st_mode) or module_info.st_uid!=ROOT_UID or module_info.st_mode&0o022:raise ConfigError('untrusted operation module')
        sys.path.insert(0,str(INSTALL))
        from staging_operation import guard
        guard()
        manager.cleanup_stale_prepared()
        if args.action=='cleanup':result={'transaction':None,'status':'cleaned'}
        elif args.action=='apply':result=manager.apply_only(read_payload())
        elif args.action=='prepare':result=manager.prepare(read_payload())
        elif args.action=='rollback':result=manager.rollback_only(args.transaction,args.previous_oauth_valid)
        else:
            if args.action=='activate':manager.activate(args.transaction,args.backend_work)
            elif args.action=='mark-started':manager.mark_started(args.transaction,args.backend_work)
            elif args.action=='restore-for-backend':manager.restore(args.transaction,args.backend_work)
            elif args.action=='commit':manager.commit(args.transaction,args.backend_work)
            else:manager.abort(args.transaction)
            result={'transaction':args.transaction,'status':args.action}
    print(json.dumps(result))


if __name__=='__main__':
    def interrupted(*_):raise ConfigError('configuration operation interrupted; protected state retained for review')
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGHUP,interrupted)
    try:main()
    except (Exception,KeyboardInterrupt) as error:
        message=str(error) if isinstance(error,ConfigError) or type(error).__name__=='ReleaseError' else 'protected IO/lock/state operation failed; private details suppressed'
        print('FAIL configuration: '+message,file=sys.stderr);sys.exit(1)
