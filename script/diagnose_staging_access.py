"""Run the targeted read-only diagnostic with interactive administrative sudo and pinned SSH."""
import argparse
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys


def ci_capabilities(key,pin):
    from staging_ssh import options
    try:transport=options(key,pin)
    except (OSError,ValueError):
        print('FAIL ci_ssh_probe selected key/host pin missing or unsafe; contents not read',flush=True);return
    try:
        result=subprocess.run(['ssh','-v','-T',*transport,'northtrade-ci@vmi3456682.contaboserver.net','nt-capabilities'],
                              stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=25)
    except (OSError,subprocess.TimeoutExpired):
        print('FAIL ci_ssh_probe transport unavailable/timed out',flush=True);return
    # OpenSSH debug is captured, never displayed or persisted. No key contents read here.
    authenticated=bool(re.search(r'Authenticated to vmi3456682\.contaboserver\.net [^\n]* using "publickey"',result.stderr))
    remote_exit=bool(re.search(r'Exit status '+str(result.returncode)+r'\b',result.stderr))
    print(('PASS' if authenticated else 'UNCONFIRMED')+' ci_publickey_authentication debug_marker='+str(authenticated).lower(),flush=True)
    print('INFO ci_nt_capabilities exit='+str(result.returncode)+' remote_exit_marker='+str(remote_exit).lower(),flush=True)
    from verify_staging_access import ssh_failure
    if result.returncode:print('INFO ci_nt_capabilities sanitized_reason='+ssh_failure(result,'northtrade-ci'),flush=True)


def structured_status_probe(pin):
    import json
    from staging_ssh import options
    try:
        result=subprocess.run(['ssh','-T',*options(None,pin),'northtrade-config@vmi3456682.contaboserver.net','nt-pipeline inspect'],
                              stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=25)
        try:valid=isinstance(json.loads(result.stdout),dict)
        except (ValueError,TypeError):valid=False
        warning='Could not chdir to home directory' in result.stderr
        print('INFO management_status exit='+str(result.returncode)+' stdout_is_JSON='+str(valid).lower()+' home_warning_on_stderr='+str(warning).lower(),flush=True)
    except (OSError,ValueError,subprocess.TimeoutExpired):
        print('INFO management_status stream probe unavailable; no contents printed',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--operation',help='Only inspect the saved operation completion and identity-home traversal')
    parser.add_argument('--gateway',action='store_true',help='Only CI authentication, forced gateway and read-only capabilities')
    parser.add_argument('--ci-key',type=Path,default=Path.home()/'.ssh/northtrade-staging-ci')
    parser.add_argument('--ssh-target',default='nz@vmi3456682.contaboserver.net')
    parser.add_argument('--known-hosts',type=Path,default=Path.home()/'.ssh/northtrade-staging-known_hosts')
    args=parser.parse_args()
    if not re.fullmatch(r'[a-z_][a-z0-9_-]*@vmi3456682\.contaboserver\.net',args.ssh_target) or args.ssh_target.split('@')[0] in ('northtrade-ci','northtrade-config','northtrade'):
        raise ValueError('Use the existing administrative identity on the staging VPS')
    pin=args.known_hosts.expanduser().absolute();info=pin.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or stat.S_IMODE(info.st_mode)!=0o600:
        raise ValueError('Existing independently verified host pin must be a user-owned 0600 regular file')
    if not sys.stdin.isatty() or not sys.stdout.isatty():raise ValueError('Run in your WSL terminal for interactive administrative sudo')
    if args.operation and (args.gateway or not re.fullmatch('[0-9a-f]{32}',args.operation)):raise ValueError('choose one valid completion/gateway diagnostic')
    if args.operation:structured_status_probe(pin)
    if args.gateway:
        ci_capabilities(args.ci_key,pin)
    source=Path(__file__).with_name('diagnose_staging_completion_remote.py' if args.operation else ('diagnose_staging_gateway_remote.py' if args.gateway else 'diagnose_staging_access_remote.py')).read_text()
    operation='sudo /usr/bin/python3 -I -B -c '+shlex.quote(source)+(' '+shlex.quote(args.operation) if args.operation else '')
    result=subprocess.run(['ssh','-t','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
        '-o','GlobalKnownHostsFile=/dev/null','-o','UserKnownHostsFile='+str(pin),
        '-o','HostKeyAlgorithms=ssh-ed25519','-o','ConnectTimeout=10',args.ssh_target,operation])
    return result.returncode


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError,KeyboardInterrupt):
        print('FAIL read-only diagnostic: administrative transport/host pin/terminal unavailable; no fallback or remote changes',file=sys.stderr)
        raise SystemExit(1)
