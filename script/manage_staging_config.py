"""Local configuration transport for the future unified deployment entry point; no builds/artifact retrieval."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

import staging_backend_checks as checks
import staging_ssh
from staging_config import ConfigError,MAX_BYTES,validate_bytes

PROJECT=Path(__file__).resolve().parents[1]
DEFAULT_TARGET='northtrade-config@vmi3456682.contaboserver.net'
HELPER='/usr/local/libexec/northtrade/manage-config'


def private_input(path):
    path=Path(path).absolute()
    if path.is_symlink() or path.resolve().is_relative_to(PROJECT):raise ConfigError('private --env-file must be a regular file outside the repository')
    descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        info=os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or stat.S_IMODE(info.st_mode)!=0o600:
            raise ConfigError('local private environment file must be owned by this user with mode 0600')
        if 'system.posix_acl_access' in os.listxattr(descriptor):raise ConfigError('custom local environment ACL requires review')
        with os.fdopen(descriptor,'rb',closefd=False) as stream:data=stream.read(MAX_BYTES+1)
        after=os.fstat(descriptor);current=path.lstat()
        if (info.st_dev,info.st_ino,info.st_mtime_ns,info.st_ctime_ns,info.st_size)!=(after.st_dev,after.st_ino,after.st_mtime_ns,after.st_ctime_ns,after.st_size) or (current.st_dev,current.st_ino)!=(info.st_dev,info.st_ino):
            raise ConfigError('local environment file changed during validation; retry after saving')
    finally:os.close(descriptor)
    validate_bytes(data,checks)
    return data


def remote(target,action,data=None,identifier=None,previous_oauth_valid=False,ssh_key=None,known_hosts=None,operation_id=None):
    if not re.fullmatch(r'[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*',target):raise ConfigError('invalid SSH target')
    if identifier is not None and not re.fullmatch('[0-9a-f]{32}',identifier):raise ConfigError('invalid configuration transaction ID')
    if action not in ('apply','prepare','abort','rollback','cleanup'):raise ConfigError('unapproved configuration action')
    arguments=['ssh','-T',*staging_ssh.options(ssh_key,known_hosts),target]
    if operation_id and not re.fullmatch('[0-9a-f]{32}',operation_id):raise ConfigError('invalid operation ID')
    operation=('nt-operation '+operation_id+' ' if operation_id else '')+'nt-config '+action
    if identifier:operation+=' --transaction '+identifier
    if previous_oauth_valid:operation+=' --previous-oauth-valid'
    payload=hashlib.sha256(data).hexdigest().encode()+b'\n'+data if data is not None else b''
    try:result=subprocess.run(arguments+[operation],input=payload,capture_output=True,timeout=600)
    except (OSError,subprocess.TimeoutExpired):raise ConfigError('configuration SSH operation unavailable/timed out; protected pending state may need operator cleanup') from None
    if result.returncode:
        # Never echo arbitrary SSH/server output: secret-bearing stdin must never reach logs.
        text=result.stderr.decode(errors='replace').lower()
        reason=('restricted identity is not authorized for this configuration operation' if result.returncode==126 else
                'host identity verification failed' if 'host key' in text or 'remote host identification' in text else
                'SSH authentication denied' if 'permission denied (publickey' in text else
                'fixed installed helper/sudo authorization unavailable; administrative provisioning required' if 'sudo:' in text or 'no such file' in text else
                'configuration helper rejected the operation; inspect its sanitized failure locally')
        # Root helper emits known static failure rules only; preserve precise reason when present.
        for line in result.stderr.decode(errors='replace').splitlines():
            if line.startswith('FAIL configuration: ') and len(line)<1200:
                reason=line.removeprefix('FAIL configuration: ');break
        raise ConfigError(reason)
    try:answer=json.loads(result.stdout)
    except (ValueError,UnicodeError):raise ConfigError('installed configuration helper returned invalid status; output suppressed') from None
    if set(answer)!={'transaction','status'} or answer['status'] not in ('unchanged','prepared','committed','rolled_back','abort','cleaned') or (answer['transaction'] is not None and not re.fullmatch('[0-9a-f]{32}',answer['transaction'])):
        raise ConfigError('invalid configuration helper status')
    return answer


def prepare_optional(path=None,target=DEFAULT_TARGET):
    if path is None:return None  # No configuration read, transfer, backup or change.
    return remote(target,'prepare',private_input(path))['transaction']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env-file',type=Path);parser.add_argument('--config-only',action='store_true')
    parser.add_argument('--prepare',action='store_true',help='Internal combined-deployment preparation; no restart')
    parser.add_argument('--rollback');parser.add_argument('--abort');parser.add_argument('--previous-oauth-valid',action='store_true')
    parser.add_argument('--cleanup',action='store_true',help='Remove expired prepared secret files only; never backups/live configuration')
    parser.add_argument('--check-only',action='store_true');parser.add_argument('--yes',action='store_true')
    parser.add_argument('--ssh-target',default=DEFAULT_TARGET)
    parser.add_argument('--operation-id');parser.add_argument('--ssh-key');parser.add_argument('--known-hosts')
    args=parser.parse_args()
    transport={'ssh_key':args.ssh_key,'known_hosts':args.known_hosts,'operation_id':args.operation_id}
    if sum(bool(v) for v in (args.config_only,args.prepare,args.rollback,args.abort,args.cleanup))>1:raise ConfigError('choose one configuration operation')
    if (args.rollback or args.abort) and args.env_file:raise ConfigError('rollback/abort use protected server backups, not an --env-file')
    if args.config_only and not args.env_file:raise ConfigError('--config-only requires --env-file')
    if not args.yes and not args.check_only:raise ConfigError('explicit --yes required; no SSH operation performed')
    if args.cleanup:
        if args.env_file:raise ConfigError('--cleanup does not accept --env-file')
        if args.check_only:print('Cleanup arguments: PASS; no SSH.');return
        result=remote(args.ssh_target,'cleanup',**transport)
    elif args.rollback or args.abort:
        identifier=args.rollback or args.abort
        if not re.fullmatch('[0-9a-f]{32}',identifier):raise ConfigError('invalid configuration transaction ID')
        if args.check_only:print('Configuration operation arguments: PASS; no SSH.');return
        result=remote(args.ssh_target,'rollback' if args.rollback else 'abort',identifier=identifier,previous_oauth_valid=args.previous_oauth_valid,**transport)
    elif args.env_file:
        data=private_input(args.env_file)
        if args.check_only:print('Local private environment validation: PASS; no values printed, no SSH.');return
        if not args.config_only and not args.prepare:raise ConfigError('use --config-only here, or --env-file with the backend upgrade entry point')
        result=remote(args.ssh_target,'apply' if args.config_only else 'prepare',data,**transport)
    else:
        print('Existing VPS configuration preserved; no private file read or SSH operation.');return
    if args.prepare:print(result['transaction'] or '')
    else:print('Configuration status: '+result['status']+'; transaction: '+str(result['transaction']))


if __name__=='__main__':
    try:main()
    except ConfigError as error:print('FAIL configuration: '+str(error),file=sys.stderr);sys.exit(1)
    except (OSError,ValueError,TypeError,KeyError):
        print('FAIL configuration: local private file/IO unavailable; values suppressed',file=sys.stderr);sys.exit(1)
