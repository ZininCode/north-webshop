"""Operator-run repair of ONLY the two confirmed helper-directory modes; personal sudo required."""
import argparse
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys

REMOTE=r'''
import os,stat
paths=('/usr/local/libexec','/usr/local/libexec/northtrade')
fds=[]
try:
    if os.geteuid()!=0:raise RuntimeError('administrative sudo required')
    # Validate ancestors without altering their permissions.
    for path in ('/','/usr','/usr/local'):
        info=os.lstat(path)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise RuntimeError('unsafe ancestor; no permissions changed')
    fds.append(os.open(paths[0],os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW))
    fds.append(os.open('northtrade',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fds[0]))
    for fd in fds:
        info=os.fstat(fd)
        if (info.st_uid,info.st_gid)!=(0,0) or stat.S_IMODE(info.st_mode) not in (0o700,0o755):
            raise RuntimeError('expected root:root directories with mode 0700 or 0755; no permissions changed')
    if stat.S_IMODE(os.fstat(fds[0]).st_mode)!=0o755 and set(os.listdir(fds[0]))-{'northtrade'}:
        raise RuntimeError('unrelated entries exist in shared libexec; review their access before repair; no permissions changed')
    # Both targets validated before either is changed. No recursion or ownership changes.
    for fd in reversed(fds):os.fchmod(fd,0o755)
    for fd in fds:
        info=os.fstat(fd)
        if (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))!=(0,0,0o755):raise RuntimeError('post-repair verification failed')
    print('PASS both helper directories root:root 0755; no contents, ownership, policies or services changed')
except (OSError,RuntimeError) as error:
    print('FAIL repair: '+(str(error) if isinstance(error,RuntimeError) else 'directory check/mode update failed; inspect the two target modes; details suppressed'))
    raise SystemExit(1)
finally:
    for fd in reversed(fds):os.close(fd)
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--known-hosts',type=Path,default=Path.home()/'.ssh/northtrade-staging-known_hosts')
    args=parser.parse_args()
    return run_remote(REMOTE,args.known_hosts)


def run_remote(source,known_hosts):
    pin=known_hosts.expanduser().absolute();info=pin.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or stat.S_IMODE(info.st_mode)!=0o600:
        raise RuntimeError('existing verified host pin must be a user-owned 0600 regular file')
    if not sys.stdin.isatty() or not sys.stdout.isatty():raise RuntimeError('run in WSL terminal for personal administrative sudo')
    return subprocess.run(['ssh','-t','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
        '-o','GlobalKnownHostsFile=/dev/null','-o','UserKnownHostsFile='+str(pin),
        '-o','HostKeyAlgorithms=ssh-ed25519','-o','ConnectTimeout=10','nz@vmi3456682.contaboserver.net',
        'sudo /usr/bin/python3 -I -B -c '+shlex.quote(source)]).returncode


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,RuntimeError,KeyboardInterrupt):
        print('FAIL repair: administrative terminal/transport/host pin unavailable; no fallback',file=sys.stderr)
        raise SystemExit(1)
