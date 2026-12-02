"""Shared, value-redacting staging checks. No shell evaluation of private configuration."""
import argparse
import fcntl
import getpass
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import warnings
from urllib.parse import parse_qsl, urlsplit

ENVIRONMENT = Path('/etc/northtrade/staging.env')
JAVA = '/usr/lib/jvm/java-21-openjdk-amd64/bin/java'
PRIVATE_KEYS = ('WEBSHOP_DB_PASSWORD','WEBSHOP_GOOGLE_CLIENT_ID','WEBSHOP_GOOGLE_CLIENT_SECRET')
DATABASE_FLAGS = ('attempted','connected','schema_grants','global_scope','schema_scope')
GRANT_REASONS = {'ok','grant_output_unavailable','unrecognized_grant_statement','batch_escaped_output',
                 'unescaped_schema_wildcard','outside_staging_schema','missing_required_schema_privileges',
                 'global_privileges_present','partial_revokes_mode_unavailable'}
ERROR_CATEGORIES = {'none','missing_private_settings','unsafe_database_target','unsupported_client_option',
                    'authentication_rejected','database_access_rejected','required_privilege_rejected',
                    'socket_or_network_unavailable','connection_lost','client_server_metadata_mismatch',
                    'tls_failure','execution_unavailable_or_timeout','unclassified_failure'}
SAFE_RUNTIME_RULES = (
    'enable google, optionally staging; local/unknown profiles are not approved',
    'backend port must be the staging port', 'must be the public staging HTTPS origin',
    'secure cookies must be enabled',
    'must target only the dedicated loopback staging schema, without URL credentials or unreviewed parameters',
    'must use the dedicated staging account', 'must be the public staging OAuth callback',
    'must use framework forwarded-header handling', 'required setting is missing or empty',
    'required private setting is missing or empty; value suppressed',
    'optional override must preserve the reviewed staging target/security settings',
    'unreviewed runtime override; no value displayed',
)


def issue(name, rule):
    # Names are identifiers, never values; reject malformed names instead of echoing them.
    safe = name if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,100}', name) and not re.search(r'AKIA[A-Z0-9]{16}|GOCSPX|AIza', name) else 'environment_variable'
    return f'FAIL {safe}: {rule}'


def jdbc_target(value):
    if not value.startswith('jdbc:mysql://'):
        raise ValueError()
    parsed = urlsplit(value[5:])
    if (parsed.hostname not in ('127.0.0.1', 'localhost') or (parsed.port or 3306) != 3306
            or parsed.path != '/northtrade_staging' or parsed.username is not None
            or parsed.password is not None or parsed.fragment):
        raise ValueError()
    allowed = {
        'connectionTimeZone': {'UTC'}, 'serverTimezone': {'UTC'},
        'useSSL': {'true', 'false'}, 'allowPublicKeyRetrieval': {'true', 'false'},
        'sslMode': {'DISABLED', 'PREFERRED', 'REQUIRED', 'VERIFY_CA', 'VERIFY_IDENTITY'},
        'useUnicode': {'true'}, 'characterEncoding': {'UTF-8', 'utf8'},
    }
    seen = set()
    for key, setting in parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True):
        if key in seen or key not in allowed or setting not in allowed[key]:
            raise ValueError()
        seen.add(key)
    return True


def true_value(value):
    return value.strip().lower() in ('true', 'yes', 'on', '1')


def effective_settings(environment):
    result = dict(environment)
    aliases = {
        'SERVER_PORT':'WEBSHOP_PORT',
        'SERVER_SERVLET_SESSION_COOKIE_SECURE':'WEBSHOP_SECURE_COOKIE',
        'SPRING_DATASOURCE_URL':'WEBSHOP_DB_URL',
        'SPRING_DATASOURCE_USERNAME':'WEBSHOP_DB_USERNAME',
        'SPRING_DATASOURCE_PASSWORD':'WEBSHOP_DB_PASSWORD',
    }
    sources = {}
    for alias, canonical in aliases.items():
        if alias in environment:
            result[canonical] = environment[alias]
            sources[canonical] = alias
    return result, sources


def previous_validator_failures(environment):
    """Explain the old exact-string/prefix rejection without displaying a single value."""
    exact = {
        'SPRING_PROFILES_ACTIVE':'google','WEBSHOP_PORT':'8082',
        'WEBSHOP_FRONTEND_URL':'https://trade.northgenetics.org','WEBSHOP_SECURE_COOKIE':'true',
        'WEBSHOP_DB_URL':'jdbc:mysql://127.0.0.1:3306/northtrade_staging?connectionTimeZone=UTC',
        'WEBSHOP_DB_USERNAME':'northtrade_staging',
        'WEBSHOP_GOOGLE_REDIRECT_URI':'https://trade.northgenetics.org/login/oauth2/code/google',
        'SERVER_FORWARD_HEADERS_STRATEGY':'framework',
    }
    required = {'WEBSHOP_DB_PASSWORD','WEBSHOP_GOOGLE_CLIENT_ID','WEBSHOP_GOOGLE_CLIENT_SECRET'}
    failures = [(name,'exact-string or missing-setting rule') for name,value in exact.items() if environment.get(name)!=value]
    failures += [(name,'required private setting missing/empty') for name in sorted(required) if not environment.get(name)]
    failures += [(name,'blanket prefix rejection') for name in sorted(environment)
                 if name.startswith(('SPRING_','SERVER_','WEBSHOP_','JAVA_','JDK_')) and name not in exact and name not in required]
    return failures


def runtime_failures(environment):
    """Return ALL failures. Never include an actual or expected secret value in a message."""
    failures = []
    effective, sources = effective_settings(environment)
    rules = {
        'SPRING_PROFILES_ACTIVE': (lambda v: {p.strip() for p in v.split(',')} in ({'google'}, {'staging', 'google'}), 'enable google, optionally staging; local/unknown profiles are not approved'),
        'WEBSHOP_PORT': (lambda v: v.strip().isdigit() and int(v)==8082, 'backend port must be the staging port'),
        'WEBSHOP_FRONTEND_URL': (lambda v: v.rstrip('/') == 'https://trade.northgenetics.org', 'must be the public staging HTTPS origin'),
        'WEBSHOP_SECURE_COOKIE': (true_value, 'secure cookies must be enabled'),
        'WEBSHOP_DB_URL': (jdbc_target, 'must target only the dedicated loopback staging schema, without URL credentials or unreviewed parameters'),
        'WEBSHOP_DB_USERNAME': (lambda v: v == 'northtrade_staging', 'must use the dedicated staging account'),
        'WEBSHOP_GOOGLE_REDIRECT_URI': (lambda v: v == 'https://trade.northgenetics.org/login/oauth2/code/google', 'must be the public staging OAuth callback'),
        'SERVER_FORWARD_HEADERS_STRATEGY': (lambda v: v.strip().lower() == 'framework', 'must use framework forwarded-header handling'),
    }
    for name, (check, rule) in rules.items():
        if not effective.get(name):
            failures.append(issue(sources.get(name,name), 'required setting is missing or empty'))
            continue
        try:
            valid = check(effective[name])
        except (ValueError, TypeError):
            valid = False
        if not valid:
            failures.append(issue(sources.get(name,name), rule))
    secrets = {'WEBSHOP_DB_PASSWORD', 'WEBSHOP_GOOGLE_CLIENT_ID', 'WEBSHOP_GOOGLE_CLIENT_SECRET'}
    for name in sorted(secrets):
        if not effective.get(name):
            failures.append(issue(sources.get(name,name), 'required private setting is missing or empty; value suppressed'))
    optional = {
        'JAVA_HOME': lambda v: v == '/usr/lib/jvm/java-21-openjdk-amd64',
        'SERVER_ADDRESS': lambda v: v == '127.0.0.1',
        'SERVER_PORT': lambda v: v.strip().isdigit() and int(v)==8082,
        'SERVER_SERVLET_SESSION_COOKIE_SECURE': true_value,
        'SERVER_SERVLET_SESSION_COOKIE_HTTP_ONLY': true_value,
        'SERVER_SERVLET_SESSION_COOKIE_SAME_SITE': lambda v: v.lower() == 'lax',
        'SPRING_JPA_HIBERNATE_DDL_AUTO': lambda v: v == 'validate',
        'SPRING_FLYWAY_ENABLED': true_value,
        'SPRING_FLYWAY_LOCATIONS': lambda v: v in ('classpath:db/migration', 'classpath:db/migration,classpath:db/local'),
        'SPRING_DATASOURCE_URL': jdbc_target,
        'SPRING_DATASOURCE_USERNAME': lambda v: v == 'northtrade_staging',
        'SPRING_DATASOURCE_PASSWORD': lambda v: bool(v),
    }
    for name, check in optional.items():
        if name in environment:
            try:
                valid = check(environment[name])
            except (ValueError, TypeError):
                valid = False
            if not valid:
                failures.append(issue(name, 'optional override must preserve the reviewed staging target/security settings'))
    for name in sorted(environment):
        if name.startswith(('SPRING_', 'SERVER_', 'WEBSHOP_', 'JAVA_', 'JDK_')) and name not in rules and name not in secrets and name not in optional:
            failures.append(issue(name, 'unreviewed runtime override; no value displayed'))
    return failures


def parse_environment_file(text):
    """Non-evaluating EnvironmentFile parser. Reject ambiguous syntax rather than guess.

    Handles quoted multiline values, escapes, continuation, whitespace and literal $/#.
    Quoted values followed by non-whitespace are deliberately rejected for private review.
    """
    if len(text) > 65536 or '\0' in text or '\ufeff' in text:
        raise ValueError('EnvironmentFile: invalid encoding/size/content (values suppressed)')
    result = {}
    position = 0
    while position < len(text):
        end = text.find('\n', position)
        end = len(text) if end < 0 else end
        line = text[position:end].lstrip(' \t\r')
        if not line or line.startswith(('#', ';')) or '=' not in line:
            position = end + 1
            continue
        key, _ = line.split('=', 1)
        key = key.strip(' \t\r')
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key):
            raise ValueError('EnvironmentFile: invalid assignment name; shell export syntax is not supported')
        equals = text.find('=', position, end)
        i = equals + 1
        while i < len(text) and text[i] in ' \t\r':
            i += 1
        quote = text[i] if i < len(text) and text[i] in "'\"" else None
        if quote:
            i += 1
        value = []
        closed = not quote
        while i < len(text):
            char = text[i]
            if quote and char == quote:
                closed = True
                i += 1
                while i < len(text) and text[i] in ' \t\r':
                    i += 1
                if i < len(text) and text[i] != '\n':
                    raise ValueError('EnvironmentFile: unsupported trailing quoted-value syntax; private review required')
                break
            if not quote and char == '\n':
                break
            if char == '\\' and quote != "'":
                if i + 1 >= len(text):
                    raise ValueError('EnvironmentFile: incomplete escape; private review required')
                following = text[i + 1]
                if following == '\n':
                    i += 2
                    continue
                if not quote or following in '\\"`$':
                    value.append(following)
                else:
                    value.extend((char, following))
                i += 2
                continue
            value.append(char)
            i += 1
        if not closed:
            raise ValueError('EnvironmentFile: unclosed quote (value suppressed)')
        result[key] = ''.join(value) if quote else ''.join(value).rstrip(' \t\r')
        position = i + 1
    return result


def run(command, *, environment=None, timeout=10):
    try:
        return subprocess.run(command, env=environment, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def mysql_error_category(error, unavailable=False):
    text=error.lower()
    if unavailable:
        return 'execution_unavailable_or_timeout'
    if 'unknown variable' in text or 'unknown option' in text or 'unrecognized option' in text:
        return 'unsupported_client_option'
    for code,category in [('1045','authentication_rejected'),('1044','database_access_rejected'),
                          ('1142','required_privilege_rejected'),('1227','required_privilege_rejected'),
                          ('2002','socket_or_network_unavailable'),('2003','socket_or_network_unavailable'),
                          ('2006','connection_lost'),('2013','connection_lost'),('2026','tls_failure')]:
        if re.search(r'(?<!\d)'+code+r'(?!\d)',text):
            return category
    if any(name in text for name in ('column_statistics','information_schema.libraries')):
        return 'client_server_metadata_mismatch'
    return 'unclassified_failure'


def backup_command(schema_only=False):
    # mysql's --connect-timeout is NOT a mysqldump option. The caller bounds total execution.
    command=['mysqldump','--no-defaults','--protocol=SOCKET','--socket=/run/mysqld/mysqld.sock','--user=root']
    if schema_only:
        command.append('--no-data')
    return command+['--single-transaction','--routines','--events','--triggers','--hex-blob',
                    '--no-tablespaces','--set-gtid-purged=OFF','--databases','northtrade_staging']


def assess_grants(grants, partial_revokes=False):
    """Interpret raw SHOW GRANTS only. Never unescape a batch-encoded string by guessing."""
    required={'SELECT','INSERT','UPDATE','DELETE','CREATE','ALTER','INDEX','REFERENCES'}
    permissions=set()
    scope_reason='ok'
    global_reason='ok'
    if not grants:
        return {name:False for name in ('schema_grants','global_scope','schema_scope')}, {name:'grant_output_unavailable' for name in ('schema_grants','global_scope','schema_scope')}
    for line in grants:
        match=re.fullmatch(r'GRANT (.+) ON (\*\.\*|`([^`]+)`\.\*) TO .+',line)
        if not match:
            scope_reason='unrecognized_grant_statement';continue
        privileges={p.strip() for p in match[1].split(',')}
        if match[2]=='*.*':
            if privileges!={'USAGE'}:
                global_reason='global_privileges_present';scope_reason=global_reason
            continue
        pattern=match[3]
        if pattern==r'northtrade\_staging' or (pattern=='northtrade_staging' and partial_revokes is True):
            permissions.update(privileges)
        elif pattern==r'northtrade\\_staging':
            scope_reason='batch_escaped_output'
        elif pattern=='northtrade_staging':
            scope_reason='unescaped_schema_wildcard' if partial_revokes is False else 'partial_revokes_mode_unavailable'
        else:
            scope_reason='outside_staging_schema'
    sufficient='ALL PRIVILEGES' in permissions or required<=permissions
    privilege_reason='ok' if sufficient else (scope_reason if scope_reason!='ok' else 'missing_required_schema_privileges')
    return {'schema_grants':sufficient,'global_scope':global_reason=='ok','schema_scope':scope_reason=='ok'}, {
        'schema_grants':privilege_reason,'global_scope':global_reason,'schema_scope':scope_reason}


def database_reason(database,key):
    return database.get('grant_reasons',{}).get(key,database['error'])


def application_database_report(environment):
    settings,_=effective_settings(environment)
    result={name:False for name in DATABASE_FLAGS}
    result['error']='missing_private_settings'
    if not settings.get('WEBSHOP_DB_PASSWORD') or settings.get('WEBSHOP_DB_USERNAME')!='northtrade_staging':
        return result
    try:
        jdbc_target(settings.get('WEBSHOP_DB_URL',''))
    except ValueError:
        result['error']='unsafe_database_target';return result
    child={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','MYSQL_PWD':settings['WEBSHOP_DB_PASSWORD']}
    command=['mysql','--no-defaults','--protocol=TCP','--host=127.0.0.1','--port=3306',
             '--user=northtrade_staging','--connect-timeout=5','--database=northtrade_staging',
             '--batch','--raw','--skip-column-names',
             '--execute=SELECT 1; SELECT @@GLOBAL.partial_revokes; SHOW GRANTS FOR CURRENT_USER;']
    response=run(command,environment=child)
    result['attempted']=True
    lines=response.stdout.splitlines() if response else []
    result['connected']=bool(lines and lines[0]=='1')
    result['error']='none' if response and response.returncode==0 else mysql_error_category(response.stderr if response else '',response is None)
    mode=(lines[1]=='1') if len(lines)>1 and lines[1] in ('0','1') else None
    grants=lines[2:] if response and response.returncode==0 and mode is not None else []
    flags,reasons=assess_grants(grants,mode)
    result.update(flags);result['grant_reasons']=reasons
    return result


def native_payload(environment, include_database):
    settings,sources=effective_settings(environment)
    return {'kind':'northtrade-native-v1',
            'presence':{name:bool(settings.get(name)) for name in PRIVATE_KEYS},
            'sources':{name:sources.get(name,name) for name in PRIVATE_KEYS},
            'problems':runtime_failures(environment),
            'database':application_database_report(environment) if include_database else None}


def validate_native_payload(value):
    if not isinstance(value,dict) or set(value)!= {'kind','presence','sources','problems','database'} or value['kind']!='northtrade-native-v1':
        return False
    if not isinstance(value['presence'],dict) or set(value['presence'])!=set(PRIVATE_KEYS) or any(type(v) is not bool for v in value['presence'].values()):
        return False
    if not isinstance(value['sources'],dict) or set(value['sources'])!=set(PRIVATE_KEYS):
        return False
    for name,source in value['sources'].items():
        if source not in ((name,'SPRING_DATASOURCE_PASSWORD') if name=='WEBSHOP_DB_PASSWORD' else (name,)):
            return False
    if not isinstance(value['problems'],list):
        return False
    for line in value['problems']:
        if not isinstance(line,str) or not line.startswith('FAIL ') or ': ' not in line:
            return False
        name,rule=line[5:].split(': ',1)
        if rule not in SAFE_RUNTIME_RULES or issue(name,rule)!=line:
            return False
    database=value['database']
    if database is not None and (not isinstance(database,dict) or set(database) not in (set(DATABASE_FLAGS)|{'error'},set(DATABASE_FLAGS)|{'error','grant_reasons'})
            or any(type(database[k]) is not bool for k in DATABASE_FLAGS) or not isinstance(database['error'],str) or database['error'] not in ERROR_CATEGORIES):
        return False
    if database is not None and 'grant_reasons' in database:
        reasons=database['grant_reasons']
        if not isinstance(reasons,dict) or set(reasons)!={'schema_grants','global_scope','schema_scope'} or any(not isinstance(reason,str) or reason not in GRANT_REASONS for reason in reasons.values()):
            return False
    return True


def native_probe(include_database=False, environment_file=ENVIRONMENT):
    # Only static code is in argv. EnvironmentFile values stay inside the server's service manager/child.
    try:
        original_info=protected_environment_info()
        environment_file=Path(environment_file)
        if environment_file!=ENVIRONMENT:
            if environment_file.parent!=ENVIRONMENT.parent or not re.fullmatch(r'\.staging\.env\.[A-Za-z0-9_]+',environment_file.name):
                return None
            info=environment_file.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or not ((info.st_gid==0 and stat.S_IMODE(info.st_mode)==0o600) or (info.st_gid==original_info.st_gid and stat.S_IMODE(info.st_mode)==stat.S_IMODE(original_info.st_mode))):
                return None
    except (OSError,ValueError,KeyError):
        return None
    code=Path(__file__).read_text(encoding='utf-8')
    command=['systemd-run','--quiet','--wait','--pipe','--collect','--expand-environment=no',
             '--property=RuntimeMaxSec=20s','--property=TimeoutStopSec=5s',
             '--property=EnvironmentFile='+str(environment_file),'--property=User=northtrade',
             '/usr/bin/python3','-I','-c',code,'--native-private-checks' if include_database else '--native-presence']
    response=run(command,timeout=25)
    if not response or response.returncode!=0:
        return None
    for line in response.stdout.splitlines():
        try:
            value=json.loads(line)
        except (ValueError,TypeError):
            continue
        if validate_native_payload(value):
            return value
    return None


def encode_environment_value(value):
    if not value or any(char in value for char in '\x00\r\n'):
        raise ValueError('Private input must be non-empty and contain no line breaks/NUL; value suppressed')
    return '"'+''.join('\\'+char if char in '\\"`$' else char for char in value)+'"'


def missing_fields(native):
    if not validate_native_payload(native):
        raise ValueError('Authoritative native report required; no changes')
    return {name:native['sources'][name] for name in PRIVATE_KEYS if not native['presence'][name]}


def candidate_bytes(original,values):
    parsed=parse_environment_file(original.decode('utf-8'))
    if original.rstrip(b'\r\n').endswith(b'\\'):
        raise ValueError('Trailing continuation requires private review')
    allowed=set(PRIVATE_KEYS)|{'SPRING_DATASOURCE_PASSWORD'}
    if not values or not set(values)<=allowed or any(parsed.get(name) for name in values):
        raise ValueError('Only absent/empty reviewed credential keys may be appended')
    addition='\n# Missing North Trade credentials supplied interactively\n'+''.join(name+'='+encode_environment_value(value)+'\n' for name,value in values.items())
    return original+addition.encode('utf-8')


def protected_environment_info():
    for directory in (Path('/etc'),ENVIRONMENT.parent):
        info=directory.lstat()
        writable=run(['runuser','-u','northtrade','--','test','-w',str(directory)])
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or writable is None or writable.returncode!=1:
            raise ValueError('Protected real root-owned configuration ancestors required')
    info=ENVIRONMENT.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode) not in (0o400,0o440,0o600,0o640) or info.st_gid not in (0,pwd.getpwnam('northtrade').pw_gid):
        raise ValueError('Existing protected root-owned regular configuration file required')
    if 'system.posix_acl_access' in os.listxattr(ENVIRONMENT,follow_symlinks=False):
        raise ValueError('Custom ACL requires private review')
    return info


def configure_missing():
    """Explicit operator action only; preserve existing bytes and append only native-confirmed empty fields."""
    if os.geteuid()!=0 or not sys.stdin.isatty() or not sys.stdout.isatty():
        print('FAIL configuration_access: run the secure helper in an interactive sudo terminal');return 1
    info=protected_environment_info()
    initial=native_probe()
    if initial is None:
        print('FAIL native_environment_execution: no authoritative presence report; nothing changed');return 1
    missing=missing_fields(initial)
    if not missing:
        print('PASS native_credentials: all already present; no prompt, no configuration write');return 0
    private_sources={initial['sources'][name] for name in PRIVATE_KEYS}
    other=[line for line in initial['problems'] if line[5:].split(': ',1)[0] not in private_sources]
    if other:
        print('\n'.join(other));print('FAIL configuration_preconditions: review non-credential failures first; nothing changed');return 1
    # Lock only this North Trade config operation; never modify SSH/sudoers or another application.
    descriptor=os.open(ENVIRONMENT.parent/'.staging-env.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    temporary=None
    saved=False
    try:
        lock_info=os.fstat(descriptor)
        if lock_info.st_uid!=0 or not stat.S_ISREG(lock_info.st_mode) or stat.S_IMODE(lock_info.st_mode)!=0o600:
            print('FAIL configuration_lock: expected root-owned 0600 regular file');return 1
        fcntl.flock(descriptor,fcntl.LOCK_EX|fcntl.LOCK_NB)
        initial=native_probe()
        if initial is None:
            print('FAIL native_environment_execution: recheck failed; nothing changed');return 1
        missing=missing_fields(initial)
        if not missing:
            print('PASS native_credentials: already filled by another operation; no write');return 0
        info=protected_environment_info()
        original=ENVIRONMENT.read_bytes()
        # Refuse ambiguous formats instead of risking changes to existing setting semantics.
        parse_environment_file(original.decode('utf-8'))
        if original.rstrip(b'\r\n').endswith(b'\\'):
            print('FAIL configuration_syntax: trailing continuation needs private review; nothing changed');return 1
        values={}
        print('Only native-confirmed missing fields will be appended. Existing non-empty values are preserved.')
        with warnings.catch_warnings():
            warnings.simplefilter('error',getpass.GetPassWarning)
            for name in missing:
                value=getpass.getpass(name+' (hidden input): ')
                encode_environment_value(value)
                values[missing[name]]=value
        candidate_contents=candidate_bytes(original,values)
        fd,path=tempfile.mkstemp(prefix='.staging.env.',dir=ENVIRONMENT.parent)
        temporary=Path(path)
        with os.fdopen(fd,'wb') as candidate:
            os.fchown(candidate.fileno(),info.st_uid,info.st_gid)
            os.fchmod(candidate.fileno(),stat.S_IMODE(info.st_mode))
            candidate.write(candidate_contents);candidate.flush();os.fsync(candidate.fileno())
        verified=native_probe(True,temporary)
        if verified is None or verified['problems'] or not all(verified['presence'].values()) or not verified['database'] or not verified['database']['connected']:
            print('FAIL candidate_verification: native settings or MySQL connectivity did not pass; original file unchanged')
            if verified:
                print('\n'.join(verified['problems']))
                if verified['database']:print('INFO application_mysql_error_category: '+verified['database']['error'])
            return 1
        now=ENVIRONMENT.lstat()
        if (now.st_dev,now.st_ino,now.st_mtime_ns,now.st_size)!=(info.st_dev,info.st_ino,info.st_mtime_ns,info.st_size) or ENVIRONMENT.read_bytes()!=original:
            print('FAIL configuration_concurrent_change: source changed; original left untouched');return 1
        os.replace(temporary,ENVIRONMENT);temporary=None;saved=True
        parent=os.open(ENVIRONMENT.parent,os.O_DIRECTORY|os.O_RDONLY)
        try:os.fsync(parent)
        finally:os.close(parent)
        print('PASS missing_credentials_saved: atomic update, original settings/present credentials and permissions preserved')
        after=native_probe(True)
        if after is None:
            print('FAIL post_save_native_verification: settings saved; inspection failed; no automatic overwrite/restore');return 1
        for name in PRIVATE_KEYS:
            print(('PASS ' if after['presence'][name] else 'FAIL ')+name+': native presence check; value suppressed')
        connected=bool(after['database'] and after['database']['connected'])
        print(('PASS ' if connected else 'FAIL ')+'application_mysql_connectivity: native environment check; private details suppressed')
        if after['database']:
            for name in ('schema_grants','global_scope','schema_scope'):
                print(('PASS ' if after['database'][name] else 'FAIL ')+'application_'+name+': category='+database_reason(after['database'],name))
        return int(not connected or bool(after['problems']) or not all(after['database'][name] for name in DATABASE_FLAGS))
    except (OSError,ValueError,UnicodeError,EOFError,KeyboardInterrupt,getpass.GetPassWarning):
        print('FAIL secure_configuration: '+('settings were saved; post-save verification failed' if saved else 'input/format/locking/IO operation failed before saving')+'; no secret values displayed');return 1
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        os.close(descriptor)


def diagnose(commit, upload, helper, use_native=False):
    """Read-only aggregate inspection. No mkdir, lock acquisition, backup, units or app startup."""
    failures = []
    def report(name, passed, rule):
        if not passed:
            failures.append(name)
        print(('PASS ' if passed else 'FAIL ') + name + ('' if passed else ': ' + rule))
    def property_value(name):
        response = run(['systemctl', 'show', 'northtrade.service', '-p', name, '--value'])
        return response.stdout.strip() if response and response.returncode == 0 else None
    def service_access(path, mode):
        response = run(['runuser', '-u', 'northtrade', '--', 'test', mode, str(path)])
        return bool(response and response.returncode == 0)
    print('READ-ONLY North Trade staging diagnostic; values and raw logs are suppressed')
    print('Commit: ' + commit)
    for tool in ('systemctl', 'systemd-run', 'runuser', 'flock', 'sha256sum', 'curl', 'python3', 'mysql', 'mysqldump', 'timeout', 'install', 'stat', 'readlink', 'ss'):
        report('tool_' + tool.replace('-', '_'), bool(shutil.which(tool)), 'required tool unavailable')
    native_help = run(['systemd-run','--help'])
    report('native_probe_literal_arguments', bool(native_help and native_help.returncode==0 and '--expand-environment=' in native_help.stdout), 'systemd-run must support disabling argument variable expansion')
    expected = {'Id': {'northtrade.service'}, 'LoadState': {'loaded'}, 'User': {'northtrade'},
                'Type': {'simple', 'exec'}, 'ActiveState': {'inactive', 'failed'}, 'MainPID': {'0'},
                'NeedDaemonReload': {'no'}, 'Environment': {''}, 'PassEnvironment': {''},
                'UnsetEnvironment': {''}, 'EnvironmentFiles': {'/etc/northtrade/staging.env (ignore_errors=no)'}}
    for name, allowed in expected.items():
        report('systemd_' + name, property_value(name) in allowed, 'loaded unit differs from reviewed first-deployment requirements')
    definition = property_value('ExecStart') or ''
    # Send the raw property via stdin, never through argv or diagnostic output.
    try:
        response = subprocess.run(['bash', '-c', 'source "$1"; IFS= read -r definition; select_java_executable "$definition"', 'diagnostic', str(helper)],
                                  input=definition+'\n', capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        response = None
    selected = response.stdout.strip() if response and response.returncode == 0 else None
    report('systemd_ExecStart', selected in ('/usr/bin/java', JAVA), 'must use one approved executable with the exact JAR and arguments')
    if selected:
        executable = Path(selected).resolve()
        info = executable.stat()
        report('java_ownership_mode', info.st_uid == 0 and not stat.S_IMODE(info.st_mode) & 0o22, 'Java must be root-owned and not group/world writable')
        report('java_service_access', service_access(selected, '-x'), 'service user cannot execute the selected Java')
        for parent in executable.parents:
            report('java_ancestor_' + str(parent).replace('/', '_'), parent.stat().st_uid == 0 and not service_access(parent, '-w'), 'Java ancestor is not protected')
        version = run([selected, '-version'])
        report('java_version', bool(version and version.returncode == 0 and re.search(r'version "21(?:\.|\")', version.stdout+version.stderr)), 'selected executable must report Java 21')
    working = property_value('WorkingDirectory')
    report('systemd_WorkingDirectory', working in ('/opt/northtrade', '/opt/northtrade/current', '/var/lib/northtrade'), 'working directory is not approved')
    for parent in ('/etc', '/etc/northtrade', '/opt', '/var', '/var/lib'):
        path = Path(parent)
        report('protected_' + parent.replace('/', '_'), path.is_dir() and not path.is_symlink() and path.stat().st_uid == 0 and not service_access(path, '-w'), 'ancestor must be real/root-owned and non-writable by northtrade')
    for value in ('/opt/northtrade', '/opt/northtrade/releases', '/var/backups/northtrade'):
        path = Path(value)
        if path.exists() or path.is_symlink():
            valid = path.is_dir() and not path.is_symlink() and path.stat().st_uid == 0 and not service_access(path, '-w')
            if value == '/var/backups/northtrade':
                valid = valid and stat.S_IMODE(path.stat().st_mode) == 0o700
            report('directory_' + value.replace('/', '_'), valid, 'existing deployment/backup directory is not protected')
        else:
            print('INFO ' + value + ': absent; deployment may create this dedicated directory')
    backup_parent = Path('/var/backups')
    report('backup_parent_protection', backup_parent.is_dir() and not backup_parent.is_symlink() and backup_parent.stat().st_uid == 0 and not service_access(backup_parent, '-w'), 'backup parent must be protected')
    space = shutil.disk_usage('/opt/northtrade' if Path('/opt/northtrade').exists() else '/opt')
    report('release_free_space', space.free >= 256*1024*1024, 'less than the conservative 256 MiB first-release space allowance is available')
    lock = Path('/run/lock/northtrade-deploy.lock')
    if lock.exists():
        info = lock.stat();identity=(os.major(info.st_dev),os.minor(info.st_dev),info.st_ino)
        held=False
        for line in Path('/proc/locks').read_text().splitlines():
            for token in line.split():
                parts=token.split(':')
                if len(parts)==3:
                    try:
                        held = held or (int(parts[0],16),int(parts[1],16),int(parts[2])) == identity
                    except ValueError:
                        pass
        report('deployment_lock_available', not held, 'another deployment appears to hold the lock; no lock was acquired by this diagnostic')
    else:
        print('INFO deployment_lock: absent; no lock file was created by this diagnostic')
    if working in ('/opt/northtrade', '/opt/northtrade/current', '/var/lib/northtrade'):
        if working == '/var/lib/northtrade':
            path = Path(working)
            try:
                valid = path.is_dir() and not path.is_symlink() and path.stat().st_uid in (0, pwd.getpwnam('northtrade').pw_uid) and not stat.S_IMODE(path.stat().st_mode) & 0o22
            except (OSError, KeyError):
                valid = False
            report('state_directory', valid, 'state directory owner/type/permissions differ from reviewed requirements')
        for directory in {Path('/opt/northtrade'), Path(working)}:
            suspicious = list(directory.glob('application*.properties'))+list(directory.glob('application*.yaml'))+list(directory.glob('application*.yml'))
            suspicious += [p for p in (directory/'config', directory/'.private', directory/'backend/.private') if p.exists() or p.is_symlink()]
            report('external_configuration_' + str(directory).replace('/', '_'), not suspicious, 'unreviewed external config location exists; filenames/contents suppressed')
    for value in ('/opt/northtrade/current', '/opt/northtrade/releases/'+commit):
        path = Path(value)
        report('absent_' + value.replace('/', '_'), not path.exists() and not path.is_symlink(), 'first deployment requires no active/target release')
    listener = run(['ss', '-H', '-ltn', '( sport = :8082 )'])
    report('port_8082_unused', bool(listener and listener.returncode == 0 and not listener.stdout.strip()), 'port is occupied or inspection unavailable')
    native = native_probe(True) if use_native else None
    if use_native:
        report('native_EnvironmentFile_execution',native is not None,'native service-manager probe unavailable; no claim that credentials are missing')
        if native is not None:
            for name in PRIVATE_KEYS:
                report(name,native['presence'][name],'native effective setting is genuinely absent/empty; value suppressed')
    configuration = None
    try:
        info = ENVIRONMENT.lstat()
        safe_file = stat.S_ISREG(info.st_mode) and info.st_uid == 0 and stat.S_IMODE(info.st_mode) in (0o400,0o440,0o600,0o640) and info.st_gid in (0,pwd.getpwnam('northtrade').pw_gid) and not service_access(ENVIRONMENT, '-w')
        report('EnvironmentFile_permissions', safe_file, 'private file owner/group/mode must be reviewed; unsafe files are not read')
        if safe_file:
            configuration = parse_environment_file(ENVIRONMENT.read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError, KeyError):
        if native is not None:
            print('INFO diagnostic_parser: file parser cannot represent this format; native systemd report is authoritative; no rewrite needed merely for parser compatibility')
        else:
            report('EnvironmentFile_syntax', False, 'file unreadable or unsupported/invalid syntax; do not share its contents')
    if configuration is not None:
        legacy = previous_validator_failures(configuration)
        for name,rule in legacy:
            safe_name=issue(name,'').split(':',1)[0].removeprefix('FAIL ')
            print('LEGACY_FAIL '+safe_name+': '+rule+' (parser estimate only; native result is authoritative)')
        if native is not None:
            parsed,_=effective_settings(configuration)
            for name in PRIVATE_KEYS:
                if bool(parsed.get(name)) != native['presence'][name]:
                    print('INFO '+name+': parser/native presence differs; native result is authoritative')
    problems = native['problems'] if native is not None else (runtime_failures(configuration) if configuration is not None and not use_native else None)
    if problems is not None:
        for problem in problems:
            print(problem)
        failures.extend(problems)
        if not problems:
            print('PASS runtime_configuration')
    elif use_native:
        print('INFO runtime_configuration: unknown until native execution succeeds; no missing-credential conclusion from the parser')
    mysql = ['mysql','--no-defaults','--protocol=SOCKET','--socket=/run/mysqld/mysqld.sock','--user=root','--connect-timeout=5','--batch','--skip-column-names']
    def sql(statement):
        result = run(mysql+['--execute='+statement])
        return result.stdout.strip() if result and result.returncode == 0 else None
    present = sql("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='northtrade_staging';")
    report('mysql_root_socket_access', present is not None, 'root socket authentication/inspection unavailable; no credentials requested')
    report('staging_schema_exists', present == '1', 'dedicated schema is missing or cannot be inspected')
    version = (sql('SELECT VERSION();') or '') if present is not None else ''
    match = re.match(r'(\d+)\.(\d+)\.(\d+)', version)
    report('mysql_version', bool(match and 'mariadb' not in version.lower() and tuple(map(int,match.groups())) >= (8,0,16)), 'MySQL 8.0.16+ required')
    count = sql("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='northtrade_staging';") if present is not None else None
    report('staging_schema_empty', count == '0', 'tables exist or schema inspection failed; no reset/repair performed')
    dump_help = run(['mysqldump','--no-defaults','--help'])
    report('backup_client_options', bool(dump_help and dump_help.returncode == 0 and 'set-gtid-purged' in dump_help.stdout and 'no-tablespaces' in dump_help.stdout), 'client lacks required backup options')
    if present == '1' and count == '0':
        dry_backup = run(backup_command(schema_only=True),timeout=20)
        report('backup_read_access', bool(dry_backup and dry_backup.returncode == 0),
               'schema-only backup check failed; category='+mysql_error_category(dry_backup.stderr if dry_backup else '',dry_backup is None))
        if dry_backup and dry_backup.returncode!=0 and 'connect-timeout' in dry_backup.stderr.lower():
            print('INFO backup_client_option: mysql supports connect-timeout; mysqldump does not; no privileges should be granted to bypass this')
    else:
        report('backup_read_access', False, 'empty staging schema prerequisite failed; schema-only dump was skipped')
    if use_native and native is not None and native['database'] is not None:
        database=native['database']
        report('application_mysql_connectivity',database['connected'],'native environment connection check did not pass; category='+database['error'])
        if database['connected']:
            for key in ('schema_grants','global_scope','schema_scope'):
                report('application_mysql_'+key,database[key],'native account metadata check did not pass; category='+database_reason(database,key))
        else:
            print('INFO application_mysql_grants: not assessed because connectivity did not pass; no privilege changes made')
    else:
        print('INFO application_mysql_connectivity: run --native for authoritative credential-based verification; no parser-based authentication attempted')
    if upload:
        directory = Path(upload)
        try:
            info = directory.lstat()
            safe_upload = stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode)==0o700 and info.st_uid==pwd.getpwnam(os.environ['SUDO_USER']).pw_uid
            report('retained_upload_permissions', safe_upload, 'upload must be private and owned by the deployment account; unsafe uploads are not read')
            if safe_upload:
                names = set(p.name for p in directory.iterdir())
                report('retained_upload_entries', names <= {'app.jar','deploy-staging-backend-remote.sh','staging_backend_checks.py'} and {'app.jar','deploy-staging-backend-remote.sh'} <= names, 'unexpected/missing upload entries; contents not printed')
                payload = directory/'app.jar'
                safe_payload = stat.S_ISREG(payload.lstat().st_mode) and payload.lstat().st_uid == info.st_uid
                report('retained_upload_JAR_type', safe_payload, 'JAR must be a regular deployment-user-owned file; unsafe targets are not read')
                if safe_payload:
                    with payload.open('rb') as f:
                        digest=hashlib.file_digest(f,'sha256').hexdigest()
                    print('INFO retained_JAR_SHA256: '+digest)
        except (OSError,KeyError):
            report('retained_upload', False, 'retained upload could not be inspected')
    for label, url in [('SNPVars_origin','https://vmi3456682.contaboserver.net/api/health'),
                       ('staging_origin','https://trade-origin.northgenetics.org/api/health'),
                       ('staging_public','https://trade.northgenetics.org/api/health')]:
        response=run(['curl','--silent','--connect-timeout','2','--max-time','5','--output','/dev/null','--write-out','%{http_code}',url],timeout=7)
        transport=bool(response and response.returncode==0 and re.fullmatch('[1-5][0-9]{2}',response.stdout))
        report(label+'_HTTPS',transport,'DNS/TLS/HTTP transport unavailable; no raw response printed')
        if label == 'SNPVars_origin':
            report('SNPVars_origin_reachable',transport and response.stdout=='200','existing origin must remain reachable; no SNPVars changes made')
        elif transport:
            print('INFO '+label+': HTTP '+response.stdout+' before deployment; readiness/routing require post-start verification')
    print('INFO No backup, migration, file installation, service start/stop, or configuration change was performed.')
    print('INFO '+('Native environment probe ran; post-start readiness remains a deployment-time check.' if use_native else 'Native environment execution and post-start readiness remain pending; use --native.'))
    print('SUMMARY: '+str(len(failures))+' failing rules; values and raw command errors suppressed')
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description='Value-redacting staging checks')
    parser.add_argument('--runtime', action='store_true')
    parser.add_argument('--native',action='store_true')
    parser.add_argument('--native-presence',action='store_true')
    parser.add_argument('--native-private-checks',action='store_true')
    parser.add_argument('--configure-missing',action='store_true')
    parser.add_argument('--classify-backup-error',action='store_true')
    parser.add_argument('--diagnose', action='store_true')
    parser.add_argument('--redact-runtime-report', action='store_true')
    parser.add_argument('--commit')
    parser.add_argument('--upload')
    parser.add_argument('--helper')
    args = parser.parse_args()
    if args.native_presence or args.native_private_checks:
        print(json.dumps(native_payload(os.environ,args.native_private_checks)))
        return 0
    if args.configure_missing:
        return configure_missing()
    if args.classify_backup_error:
        print('FAIL backup_read_access: category='+mysql_error_category(sys.stdin.read()))
        return 0
    if args.redact_runtime_report:
        found = False
        for line in sys.stdin:
            if line.strip() == 'PASS runtime_configuration':
                print('PASS runtime_configuration');found = True
            elif line.startswith('FAIL ') and ': ' in line:
                name, message = line[5:].rstrip('\n').split(': ',1)
                if message in SAFE_RUNTIME_RULES:
                    print(issue(name, message));found = True
        if not found:
            print('FAIL runtime_probe_execution: native probe did not produce a valid report; private tool output suppressed')
        return int(not found)
    if args.runtime and not args.diagnose:
        problems = runtime_failures(os.environ)
        print('\n'.join(problems) if problems else 'PASS runtime_configuration')
        return int(bool(problems))
    if args.diagnose and not args.runtime and os.geteuid()==0:
        if not args.commit or not re.fullmatch('[0-9a-f]{40}',args.commit):
            return 2
        if args.upload and not re.fullmatch(r'/tmp/northtrade-upload\.[A-Za-z0-9]{8}',args.upload):
            return 2
        if not args.helper or not Path(args.helper).is_file():
            return 2
        return diagnose(args.commit,args.upload,args.helper,args.native)
    return 2


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,UnicodeError):
        print('FAIL diagnostic_execution: inspection unavailable; private details suppressed')
        sys.exit(1)
