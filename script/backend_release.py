"""Private backend transaction state and Flyway compatibility checks. No application rebuilds."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
import zlib

BASE=Path('/opt/northtrade')
ENVIRONMENT=Path('/etc/northtrade/staging.env')
MYSQL=['mysql','--no-defaults','--protocol=SOCKET','--socket=/run/mysqld/mysqld.sock',
       '--user=root','--connect-timeout=5','--batch','--raw','--skip-column-names','--database=northtrade_staging']


class ReleaseError(Exception): pass


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def atomic_json(path,value):
    fd,name=tempfile.mkstemp(prefix='.release-state-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            os.fchmod(stream.fileno(),0o600);json.dump(value,stream,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
        directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
    finally:
        if os.path.exists(name):os.unlink(name)


def read_private(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o600:
        raise ReleaseError('transaction state must be a root-owned 0600 regular file')
    return json.loads(path.read_text())


def release_metadata(path):
    if path.parent!=BASE/'releases' or not re.fullmatch('[0-9a-f]{40}',path.name):
        raise ReleaseError('release is outside the approved versioned directory')
    import pwd
    group=pwd.getpwnam('northtrade').pw_gid
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))!=(0,group,0o750):
        raise ReleaseError('release must be root:northtrade 0750')
    for name in ('app.jar','SHA256SUMS','DEPLOYMENT.txt'):
        info=(path/name).lstat()
        if not stat.S_ISREG(info.st_mode) or (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))!=(0,group,0o440):
            raise ReleaseError('release file ownership/type/permissions invalid')
    actual=digest(path/'app.jar')
    if (path/'SHA256SUMS').read_text()!=actual+'  app.jar\n': raise ReleaseError('retained JAR checksum mismatch')
    text=(path/'DEPLOYMENT.txt').read_text()
    match=re.fullmatch(r'commit=([0-9a-f]{40})\nci_run_id=([0-9]+|unspecified)\njar_sha256=([0-9a-f]{64})\n',text)
    if not match or match[1]!=path.name or match[3]!=actual: raise ReleaseError('retained release metadata mismatch')
    return {'commit':path.name,'jar_sha256':actual,'ci_run_id':match[2]}


def history():
    statement="SELECT JSON_OBJECT('rank',installed_rank,'version',version,'script',script,'type',type,'checksum',checksum,'success',success) FROM flyway_schema_history ORDER BY installed_rank;"
    try: result=subprocess.run(MYSQL,input=statement,capture_output=True,text=True,timeout=15)
    except (OSError,subprocess.TimeoutExpired):raise ReleaseError('Flyway history inspection unavailable/timed out') from None
    if result.returncode:raise ReleaseError('Flyway history inspection failed; database output suppressed')
    rows=[json.loads(line) for line in result.stdout.splitlines()]
    if not rows or any(r['success']!=1 or r['type']!='SQL' for r in rows):
        raise ReleaseError('empty, failed or unreviewed Flyway history; no automatic repair')
    return rows


def flyway_checksum(data):
    # Flyway 11.7.2 ChecksumCalculator: UTF-8 CRC32, omit CR/LF, remove initial BOM.
    text=data.decode('utf-8-sig');crc=0
    for line in re.split(r'\r\n|\r|\n',text):crc=zlib.crc32(line.encode('utf-8'),crc)
    return crc if crc<2**31 else crc-2**32


def migrations(jar,include_samples=True):
    versioned,repeatable={},{}
    with zipfile.ZipFile(jar) as archive:
        for name in archive.namelist():
            if not name.startswith(('BOOT-INF/classes/db/migration/','BOOT-INF/classes/db/local/')) or not name.endswith('.sql'):continue
            if not include_samples and name.startswith('BOOT-INF/classes/db/local/'):continue
            filename=Path(name).name
            if '${' in archive.read(name).decode():raise ReleaseError('migration placeholders require explicit compatibility review')
            version=re.fullmatch(r'V([0-9]+(?:[._][0-9]+)*)__.+\.sql',filename)
            if version:
                key=version[1].replace('_','.')
                if key in versioned:raise ReleaseError('duplicate packaged migration version')
                versioned[key]={'script':filename,'checksum':flyway_checksum(archive.read(name))}
            elif re.fullmatch(r'R__.+\.sql',filename):
                if filename in repeatable:raise ReleaseError('duplicate packaged repeatable migration')
                repeatable[filename]=flyway_checksum(archive.read(name))
            else:raise ReleaseError('unreviewed packaged SQL migration naming')
    if not versioned:raise ReleaseError('JAR lacks versioned Flyway migrations')
    return versioned,repeatable


def migration_plan(jar,rows,after=False,include_samples=True):
    versions,repeats=migrations(jar,include_samples);applied={};latest={}
    for row in rows:
        if row['success']!=1:raise ReleaseError('failed migration history; rollback blocked')
        if row['version'] is not None:
            key=str(row['version'])
            if key in applied:raise ReleaseError('duplicate applied migration version')
            if key not in versions or any(row[field]!=versions[key][field] for field in ('script','checksum')):
                raise ReleaseError('applied versioned migrations differ from target JAR; no deployment/rollback')
            applied[key]=row
        else:
            if row['script'] not in repeats:raise ReleaseError('target JAR is missing an applied repeatable migration')
            latest[row['script']]=row
    pending=set(versions)!=set(applied) or any(row['checksum']!=repeats[name] for name,row in latest.items())
    pending=pending or bool(set(repeats)-set(latest))
    if after:
        if set(versions)!=set(applied) or set(repeats)!=set(latest) or any(row['checksum']!=repeats[name] for name,row in latest.items()):
            raise ReleaseError('target migrations not fully/successfully applied')
    return pending


def sample_enabled():
    # Reuse the non-evaluating parser. Only this boolean leaves this function; values stay private.
    import importlib.util
    spec=importlib.util.spec_from_file_location('release_checks',Path(__file__).with_name('staging_backend_checks.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    settings=module.parse_environment_file(ENVIRONMENT.read_text())
    return 'classpath:db/local' in settings.get('SPRING_FLYWAY_LOCATIONS','classpath:db/migration').split(',')


def prepare(work,previous,candidate,expected,ci_run_id):
    old=release_metadata(previous)
    if digest(candidate/'app.jar')!=expected:raise ReleaseError('candidate JAR differs from the verified artifact')
    before=history();include_samples=sample_enabled()
    migration_plan(previous/'app.jar',before,after=True,include_samples=include_samples)
    pending=migration_plan(candidate/'app.jar',before,include_samples=include_samples)
    value={'previous':old,'candidate':{'commit':candidate.name,'jar_sha256':expected,'ci_run_id':ci_run_id},
           'before_history':before,'environment_sha256':digest(ENVIRONMENT),'migrations_pending':pending}
    atomic_json(work/'transaction.json',value)
    print('Migration preflight: PASS; '+('pending migrations: rollback blocked after candidate startup.' if pending else 'no pending migrations.'))
    return value


def rollback_allowed(record,rows,environment_sha,candidate_started=True):
    if candidate_started and record['migrations_pending']:raise ReleaseError('rollback blocked: candidate startup could execute pending migrations')
    if rows!=record['before_history']:raise ReleaseError('rollback blocked: Flyway history changed')
    if environment_sha!=record['environment_sha256']:raise ReleaseError('rollback blocked: runtime configuration changed')


def finish(work):
    record=read_private(work/'transaction.json');rows=history()
    current=BASE/'releases'/record['candidate']['commit']
    if (BASE/'current').resolve(strict=True)!=current or release_metadata(current)['jar_sha256']!=record['candidate']['jar_sha256']:
        raise ReleaseError('active release changed during verification')
    migration_plan(current/'app.jar',rows,after=True,include_samples=sample_enabled())
    if digest(ENVIRONMENT)!=record['environment_sha256']:raise ReleaseError('runtime configuration changed during deployment')
    record['after_history']=rows
    # The protected last-successful record is updated only after all health/reference checks.
    atomic_json(work/'verified.json',record)
    atomic_json(BASE/'last-backend-deployment.json',record)
    print('Versioned/repeatable Flyway migration verification: PASS')


def rollback_target():
    record=read_private(BASE/'last-backend-deployment.json')
    current=BASE/'releases'/record['candidate']['commit']
    if (BASE/'current').resolve(strict=True)!=current or release_metadata(current)['jar_sha256']!=record['candidate']['jar_sha256']:
        raise ReleaseError('last successful deployment does not match the current release')
    rollback_allowed(record,history(),digest(ENVIRONMENT))
    previous=release_metadata(BASE/'releases'/record['previous']['commit'])
    if previous!=record['previous']:raise ReleaseError('previous release metadata changed')
    return previous


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','finish','rollback-check','rollback-target','verify-release','check-migrations'))
    parser.add_argument('--work',type=Path);parser.add_argument('--previous',type=Path);parser.add_argument('--candidate',type=Path)
    parser.add_argument('--sha256');parser.add_argument('--ci-run-id');parser.add_argument('--candidate-not-started',action='store_true')
    args=parser.parse_args()
    if os.geteuid()!=0:raise ReleaseError('root privileges required')
    if args.action=='rollback-target':
        target=rollback_target();print(target['commit']);print(target['jar_sha256']);print(target['ci_run_id'])
    elif args.action=='check-migrations':
        migration_plan(args.candidate/'app.jar',history(),after=True,include_samples=sample_enabled())
        print('Target Flyway versioned/repeatable migrations: PASS')
    elif args.action=='verify-release':
        record=release_metadata(args.candidate)
        if record['jar_sha256']!=args.sha256:raise ReleaseError('existing immutable release has different bytes')
    elif args.action=='prepare':prepare(args.work,args.previous,args.candidate,args.sha256,args.ci_run_id)
    elif args.action=='finish':finish(args.work)
    else:
        record=read_private(args.work/'transaction.json')
        rollback_allowed(record,history(),digest(ENVIRONMENT),not args.candidate_not_started)
        if release_metadata(BASE/'releases'/record['previous']['commit'])!=record['previous']:raise ReleaseError('previous release metadata changed')
        print('Rollback compatibility gate: PASS')


if __name__=='__main__':
    try:main()
    except ReleaseError as error:print('FAIL release_state: '+str(error),file=sys.stderr);sys.exit(1)
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile):
        print('FAIL release_state: protected metadata/history/IO invalid or unavailable; private details suppressed',file=sys.stderr);sys.exit(1)
