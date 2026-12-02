"""One administrative WSL entry point: pin host, transfer reviewed code/public keys, provision."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from northtrade_protocol import public_key
from provision_staging_access_remote import FILES

HOST='vmi3456682.contaboserver.net'


def command(args,**kwargs):
    result=subprocess.run(args,**kwargs)
    if result.returncode:raise RuntimeError('Administrative transport/check failed; no weaker SSH/sudo fallback used')
    return result


def pin_host(expected,destination):
    destination=destination.expanduser().absolute()
    repository=Path(__file__).resolve().parents[1]
    if destination.is_relative_to(repository) or destination.parent.resolve().is_relative_to(repository):raise RuntimeError('Host pin must remain outside the repository')
    if not re.fullmatch(r'SHA256:[A-Za-z0-9+/]{43}',expected):raise RuntimeError('Supply the independently verified Ed25519 SHA256 host fingerprint')
    result=command(['ssh-keyscan','-T','5','-t','ed25519',HOST],capture_output=True,text=True)
    lines=[line for line in result.stdout.splitlines() if not line.startswith('#')]
    if len(lines)!=1 or not lines[0].startswith(HOST+' ssh-ed25519 '):raise RuntimeError('Unexpected host-key scan; pinning stopped')
    with tempfile.TemporaryDirectory(prefix='northtrade-host-pin-') as temporary:
        candidate=Path(temporary)/'known_hosts';candidate.write_text(lines[0]+'\n')
        fingerprint=command(['ssh-keygen','-lf',str(candidate),'-E','sha256'],capture_output=True,text=True).stdout.split()[1]
        if fingerprint!=expected:raise RuntimeError('VPS host identity mismatch; nothing provisioned')
    destination.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if destination.exists() or destination.is_symlink():
        if destination.is_symlink() or destination.read_text()!=lines[0]+'\n':raise RuntimeError('Existing dedicated host pin differs; explicit maintenance review required')
    else:
        fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as stream:stream.write(lines[0]+'\n')
    if destination.stat().st_uid!=os.geteuid() or destination.stat().st_mode&0o777!=0o600:raise RuntimeError('Dedicated known_hosts must be owned by this user with mode 0600')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ci-public-key',type=Path,required=True);parser.add_argument('--local-public-key',type=Path,required=True)
    parser.add_argument('--host-key-sha256',required=True);parser.add_argument('--known-hosts',type=Path,default=Path.home()/'.ssh/northtrade-staging-known_hosts')
    parser.add_argument('--helpers-only',action='store_true');parser.add_argument('--admin-user',default='nz');parser.add_argument('--yes',action='store_true');parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    ci=public_key(args.ci_public_key.read_text());local=public_key(args.local_public_key.read_text())
    if ci==local:raise RuntimeError('Separate CI and local keys required')
    if not re.fullmatch('[a-z_][a-z0-9_-]*',args.admin_user) or args.admin_user in ('northtrade-ci','northtrade-config','northtrade'):raise RuntimeError('Use the existing administrative SSH identity')
    if not re.fullmatch(r'SHA256:[A-Za-z0-9+/]{43}',args.host_key_sha256):raise RuntimeError('Verified Ed25519 host fingerprint required')
    if args.check_only:print('Provisioning arguments/public keys: PASS. No SSH, files or VPS changes.');return
    if not args.yes or not sys.stdin.isatty() or not sys.stdout.isatty():raise RuntimeError('Run --yes in your WSL terminal for initial administrative sudo')
    pin_host(args.host_key_sha256,args.known_hosts)
    options=['-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','GlobalKnownHostsFile=/dev/null','-o','UserKnownHostsFile='+str(args.known_hosts),
             '-o','HostKeyAlgorithms=ssh-ed25519','-o','ConnectTimeout=10']
    target=args.admin_user+'@'+HOST;source=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='northtrade-provision-') as temporary:
        bundle=Path(temporary)
        for name in set(FILES)|{'provision_staging_access_remote.py'}:(bundle/name).write_bytes((source/name).read_bytes())
        (bundle/'ci.pub').write_text(ci+'\n');(bundle/'local.pub').write_text(local+'\n')
        manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in bundle.iterdir()}
        (bundle/'bundle-manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
        destination=command(['ssh',*options,target,'umask 077; mktemp -d /tmp/northtrade-provision.XXXXXXXX'],capture_output=True,text=True).stdout.strip()
        if not re.fullmatch(r'/tmp/northtrade-provision\.[A-Za-z0-9]{8}',destination):raise RuntimeError('Unexpected administrative staging path')
        for path in sorted(bundle.iterdir()):
            command(['scp',*options,str(path),target+':'+destination+'/'+path.name],capture_output=True)
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            command(['ssh',*options,target,"printf '%s  %s\\n' '"+digest+"' '"+destination+'/'+path.name+"' | sha256sum --check --status"],capture_output=True)
        print('Administrative code/public-key upload: '+destination,flush=True)
        print('Provisioning upload verified. Sudo input stays in your SSH terminal; no application deployment.',flush=True)
        command(['ssh','-t',*options,target,'sudo /usr/bin/python3 -B '+destination+'/provision_staging_access_remote.py --yes'+(' --helpers-only' if args.helpers_only else '')])
    print('Trusted helpers updated only; existing authorization/services preserved.' if args.helpers_only else 'Provisioning complete. Run the supplied authorization verification before closing your administrative recovery access.')
    print('Dedicated host pin: '+str(args.known_hosts))


if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as error:
        print('FAIL provisioning: '+(str(error) if isinstance(error,RuntimeError) else 'public-key/IO/tool operation failed; private details suppressed'),file=sys.stderr);sys.exit(1)
