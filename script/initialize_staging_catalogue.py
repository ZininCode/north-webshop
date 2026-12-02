"""Root-side, opt-in Flyway catalogue initialization. Never executes seed SQL on real tables."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

import staging_backend_checks as checks

LOCATIONS = 'classpath:db/migration,classpath:db/local'
SERVICE = 'northtrade.service'
SEED = 'R__synthetic_catalogue.sql'
ENVIRONMENT = Path('/etc/northtrade/staging.env')
MYSQL = ['mysql','--no-defaults','--protocol=SOCKET','--socket=/run/mysqld/mysqld.sock',
         '--user=root','--connect-timeout=5','--batch','--raw','--skip-column-names','--database=northtrade_staging']
stage = 'preflight'


class InitializationError(Exception):
    pass


def command(arguments, *, data=None, timeout=20):
    try:
        result = subprocess.run(arguments,input=data,capture_output=True,text=True,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired):
        raise InitializationError('tool unavailable or timed out: '+Path(arguments[0]).name) from None
    if result.returncode:
        if Path(arguments[0]).name == 'mysql':
            reason = checks.mysql_error_category(result.stderr)
            code = re.search(r'ERROR ([0-9]+)',result.stderr)
            if code: reason += '_mysql_'+code[1]
        else:
            detail=result.stderr.lower()
            reason=('unit_not_loaded_or_found' if 'not loaded' in detail or 'not found' in detail else
                    'permission_or_authentication_denied' if 'permission denied' in detail or 'access denied' in detail else
                    'systemd_job_failed' if re.search(r'job.*failed',detail) else 'command_failed')
        raise InitializationError(f'{Path(arguments[0]).name} exit={result.returncode} reason={reason}; private output suppressed')
    return result.stdout


def sql(statement):
    return command(MYSQL,data=statement)


def catalogue_state(seed):
    # LIKE copies schema/index definitions but not rows or foreign keys. These temporary tables
    # exist only in this mysql connection. Flyway alone modifies the real catalogue on restart.
    synthetic = seed.replace('INSERT INTO categories ', 'INSERT INTO nt_seed_categories ')
    synthetic = synthetic.replace('categories.id','nt_seed_categories.id').replace('FROM categories WHERE','FROM nt_seed_categories WHERE')
    synthetic = synthetic.replace('INSERT INTO products ','INSERT INTO nt_seed_products ').replace('products.id','nt_seed_products.id')
    # MySQL cannot reopen a temporary table for several scalar subqueries in one INSERT.
    # Resolve category references once into connection-local variables first.
    references=list(dict.fromkeys(re.findall(r"\(SELECT id FROM nt_seed_categories WHERE name = '[^']+'\)",synthetic)))
    assignments=[]
    for number,reference in enumerate(references):
        variable='@nt_seed_category_'+str(number)
        assignments.append('SET '+variable+' = '+reference+';')
        synthetic=synthetic.replace(reference,variable)
    synthetic=synthetic.replace('INSERT INTO nt_seed_products ', '\n'.join(assignments)+'\nINSERT INTO nt_seed_products ',1)
    statements = 'CREATE TEMPORARY TABLE nt_seed_categories LIKE categories;\nCREATE TEMPORARY TABLE nt_seed_products LIKE products;\n'+synthetic+'\n'
    for prefix, category, product in [('expected','nt_seed_categories','nt_seed_products'),('actual','categories','products')]:
        statements += f"SELECT JSON_OBJECT('kind','{prefix}_category','id',id,'name',name) FROM {category};\n"
        statements += f"SELECT JSON_OBJECT('kind','{prefix}_product','id',p.id,'name',p.name,'description',p.description,'price',CAST(p.price AS CHAR),'currency',p.currency,'stock',p.stock,'image',p.image_path,'category',c.name) FROM {product} p JOIN {category} c ON c.id=p.category_id;\n"
    statements += "SELECT JSON_OBJECT('kind','category_name_conflict','id',e.id) FROM nt_seed_categories e JOIN categories a ON a.name=e.name WHERE BINARY a.name <> BINARY e.name;\n"
    statements += "SELECT JSON_OBJECT('kind','product_name_conflict','id',e.id) FROM nt_seed_products e JOIN products a ON a.name=e.name WHERE a.id<>e.id;\n"
    statements += "SELECT JSON_OBJECT('kind','history','success',success) FROM flyway_schema_history WHERE script='R__synthetic_catalogue.sql' ORDER BY installed_rank DESC LIMIT 1;\n"
    rows = [json.loads(line) for line in sql(statements).splitlines()]
    return {kind:[row for row in rows if row['kind']==kind] for kind in ('expected_category','expected_product','actual_category','actual_product','history','category_name_conflict','product_name_conflict')}


def validate_catalogue(state, require_complete=False):
    expected_categories, expected_products = state['expected_category'], state['expected_product']
    if len(expected_categories)!=8 or len(expected_products)!=14:
        raise InitializationError('packaged seed does not define the reviewed 8 categories/14 products')
    for kind in ('category_name_conflict','product_name_conflict'):
        if state.get(kind):
            raise InitializationError(f'catalogue conflict: {kind}, synthetic ID {state[kind][0]["id"]}; existing value suppressed')
    actual_categories = {row['id']:row for row in state['actual_category']}
    categories_by_name = {row['name']:row for row in state['actual_category']}
    actual_products = {row['id']:row for row in state['actual_product']}
    for row in expected_categories:
        current, named = actual_categories.get(row['id']),categories_by_name.get(row['name'])
        if row['id'] <= 3 and ((current and current['name']!=row['name']) or (named and named['id']!=row['id'])):
            raise InitializationError(f'catalogue conflict: reserved category ID {row["id"]} or its name is occupied by a different category')
    complete = True
    for row in expected_categories:
        complete = complete and row['name'] in categories_by_name
    for row in expected_products:
        current = actual_products.get(row['id'])
        if any(other['name']==row['name'] and other['id']!=row['id'] for other in state['actual_product']):
            raise InitializationError(f'catalogue conflict: synthetic product {row["id"]} name exists under another ID')
        if current:
            for field in ('name','description','price','currency','image','category'):
                if current[field]!=row[field]:
                    raise InitializationError(f'catalogue conflict: reserved product ID {row["id"]}, field={field}; existing value suppressed')
            # Never reset stock consumed by orders or changed by an administrator.
        else:
            complete = False
    if state['history'] and state['history'][0]['success']!=1:
        raise InitializationError('previous synthetic Flyway migration failed; manual review required, no repair attempted')
    if (require_complete or state['history']) and not complete:
        raise InitializationError('synthetic catalogue incomplete; existing Flyway history will not automatically recreate deleted rows')
    if require_complete and not state['history']:
        raise InitializationError('successful synthetic repeatable migration absent from Flyway history')
    return complete


def candidate_bytes(original):
    values = checks.parse_environment_file(original.decode())
    if values.get('SPRING_PROFILES_ACTIVE') != 'google':
        raise InitializationError('SPRING_PROFILES_ACTIVE must remain exactly google; no profile change attempted')
    current = values.get('SPRING_FLYWAY_LOCATIONS','classpath:db/migration')
    if current not in ('classpath:db/migration',LOCATIONS):
        raise InitializationError('unreviewed existing SPRING_FLYWAY_LOCATIONS; no change attempted')
    if original.rstrip(b'\r\n').endswith(b'\\'):
        raise InitializationError('environment file trailing continuation needs private review')
    if current == LOCATIONS:
        return original
    # Systemd uses the last assignment. Appending preserves every original credential byte.
    result = original+(b'' if original.endswith(b'\n') else b'\n')+('SPRING_FLYWAY_LOCATIONS='+LOCATIONS+'\n').encode()
    parsed = checks.parse_environment_file(result.decode())
    if {k:v for k,v in parsed.items() if k!='SPRING_FLYWAY_LOCATIONS'} != {k:v for k,v in values.items() if k!='SPRING_FLYWAY_LOCATIONS'}:
        raise InitializationError('candidate would change unrelated environment settings; nothing saved')
    return result


def backup_database(commit):
    directory = Path('/var/backups/northtrade')
    info=directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_gid!=0 or stat.S_IMODE(info.st_mode)!=0o700:
        raise InitializationError('existing backup directory must be root:root 0700')
    path=directory/('pre-catalogue-'+commit+'-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'.sql')
    descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(descriptor,'wb') as output:
            result=subprocess.run(checks.backup_command(),stdout=output,stderr=subprocess.PIPE,timeout=65)
            output.flush();os.fsync(output.fileno())
        if result.returncode or path.stat().st_size==0:
            raise InitializationError('database backup failed: '+checks.mysql_error_category(result.stderr.decode(errors='replace'))+'; incomplete dump retained, no configuration change')
        with path.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        with open(str(path)+'.sha256','x') as manifest:
            os.chmod(manifest.name,0o600);manifest.write(digest+'  '+str(path)+'\n')
    except subprocess.TimeoutExpired:
        raise InitializationError('database backup timed out; partial dump retained, no configuration change') from None
    print('Protected backup: '+str(path)+' (not restore-tested)',flush=True)


def verify_health():
    for label,url in [('local','http://127.0.0.1:8082/api/health'),('public','https://trade.northgenetics.org/api/health')]:
        for attempt in range(1,21):
            result=checks.run(['curl','--silent','--fail','--connect-timeout','2','--max-time','5','--max-filesize','4096',url],timeout=7)
            try:
                if result and result.returncode==0 and json.loads(result.stdout)=={'status':'UP'}:
                    print(label+' health: PASS',flush=True);break
            except ValueError: pass
            if attempt==20: raise InitializationError(label+' readiness failed after 20 bounded attempts; response suppressed')
            time.sleep(2)


def initialize(expected_seed):
    global stage
    if os.geteuid()!=0 or not os.environ.get('SUDO_USER') or os.environ['SUDO_USER'] in ('root','northtrade'):
        raise InitializationError('run via sudo from the authorized deployment account')
    os.umask(0o077)
    locks=[]
    try:
        for path in (Path('/run/lock/northtrade-deploy.lock'),ENVIRONMENT.parent/'.staging-env.lock'):
            descriptor=os.open(path,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600);locks.append(descriptor)
            info=os.fstat(descriptor)
            if info.st_uid!=0 or not stat.S_ISREG(info.st_mode): raise InitializationError('unsafe operation lock')
            fcntl.flock(descriptor,fcntl.LOCK_EX|fcntl.LOCK_NB)
        info=checks.protected_environment_info();original=ENVIRONMENT.read_bytes()
        candidate=candidate_bytes(original)
        values=checks.parse_environment_file(original.decode())
        effective,_=checks.effective_settings(values)
        if not checks.jdbc_target(effective.get('WEBSHOP_DB_URL','')) or effective.get('WEBSHOP_DB_USERNAME')!='northtrade_staging':
            raise InitializationError('application database target does not match dedicated staging schema/account')
        if command(['systemctl','show',SERVICE,'-p','EnvironmentFiles','--value']).strip()!='/etc/northtrade/staging.env (ignore_errors=no)':
            raise InitializationError('service does not reference the expected mandatory staging environment file')
        for setting in ('Environment','PassEnvironment','UnsetEnvironment'):
            if command(['systemctl','show',SERVICE,'-p',setting,'--value']).strip():
                raise InitializationError('unexpected service environment override: '+setting)
        command(['systemctl','is-active','--quiet',SERVICE])
        release=Path('/opt/northtrade/current').resolve(strict=True)
        if release.parent!=Path('/opt/northtrade/releases') or not re.fullmatch('[0-9a-f]{40}',release.name):
            raise InitializationError('active release path is unexpected')
        jar=release/'app.jar'
        with jar.open('rb') as stream: jar_sha=hashlib.file_digest(stream,'sha256').hexdigest()
        if (release/'SHA256SUMS').read_text()!=jar_sha+'  app.jar\n': raise InitializationError('active JAR checksum manifest mismatch')
        with zipfile.ZipFile(jar) as archive: seed=archive.read('BOOT-INF/classes/db/local/'+SEED)
        if hashlib.sha256(seed).hexdigest()!=expected_seed: raise InitializationError('active JAR seed differs from the reviewed local seed; no rebuild or substitution attempted')
        seed=seed.decode()
        stage='catalogue_conflict_check';validate_catalogue(catalogue_state(seed))
        temporary=None
        try:
            if candidate!=original:
                fd,name=tempfile.mkstemp(prefix='.staging.env.',dir=ENVIRONMENT.parent);temporary=Path(name)
                with os.fdopen(fd,'wb') as output:
                    os.fchown(output.fileno(),info.st_uid,info.st_gid);os.fchmod(output.fileno(),stat.S_IMODE(info.st_mode))
                    output.write(candidate);output.flush();os.fsync(output.fileno())
            stage='candidate_configuration'
            native=checks.native_probe(environment_file=temporary or ENVIRONMENT)
            if native is None or native['problems'] or not all(native['presence'].values()):
                raise InitializationError('native candidate environment validation failed; original configuration unchanged, private values suppressed')
            stage='stop_for_consistent_backup';command(['systemctl','stop',SERVICE],timeout=50)
            # Close the admin-write race between the first inspection and service stop.
            validate_catalogue(catalogue_state(seed))
            stage='database_backup';backup_database(release.name)
            stage='save_flyway_setting'
            now=ENVIRONMENT.lstat()
            if (now.st_ino,now.st_mtime_ns,now.st_size)!=(info.st_ino,info.st_mtime_ns,info.st_size) or ENVIRONMENT.read_bytes()!=original:
                raise InitializationError('environment changed concurrently; original file left untouched')
            if temporary:
                os.replace(temporary,ENVIRONMENT);temporary=None
                parent=os.open(ENVIRONMENT.parent,os.O_RDONLY|os.O_DIRECTORY)
                try: os.fsync(parent)
                finally: os.close(parent)
            print('Flyway locations enabled; google profile and all credential bytes preserved.',flush=True)
            stage='restart_northtrade';command(['systemctl','start','--no-block',SERVICE])
            stage='readiness';verify_health()
            stage='flyway_and_catalogue_verification';validate_catalogue(catalogue_state(seed),require_complete=True)
            command(['systemctl','is-active','--quiet',SERVICE])
            print('PASS: Flyway synthetic catalogue migration; 8 expected categories and 14 synthetic products present. Existing records/stock preserved.',flush=True)
        finally:
            if temporary is not None: temporary.unlink(missing_ok=True)
    finally:
        for descriptor in locks: os.close(descriptor)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yes',action='store_true');parser.add_argument('--seed-sha',required=True)
    args=parser.parse_args()
    if not args.yes or not re.fullmatch('[0-9a-f]{64}',args.seed_sha): raise InitializationError('explicit --yes and valid reviewed seed hash required')
    initialize(args.seed_sha)


if __name__=='__main__':
    try: main()
    except (InitializationError,OSError,ValueError,KeyError,UnicodeError,zipfile.BadZipFile) as error:
        message=str(error) if isinstance(error,InitializationError) else 'protected IO, metadata, lock or tool inspection failed; private details suppressed'
        print('FAIL stage='+stage+': '+message,file=sys.stderr)
        print('No automatic database repair/restore or credential rollback. Backup/state retained. If the service was stopped, it may remain stopped; review before restarting.',file=sys.stderr)
        sys.exit(1)
