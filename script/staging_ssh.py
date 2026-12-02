"""Pinned dedicated-key SSH options shared by local staging clients."""
import argparse
import os
from pathlib import Path
import stat
import sys

BASE=Path(__file__).resolve().parents[1]


def options(key=None,known_hosts=None):
    key=Path(key or os.environ.get('NORTHTRADE_SSH_KEY',Path.home()/'.ssh/northtrade-staging-local'))
    known_hosts=Path(known_hosts or os.environ.get('NORTHTRADE_KNOWN_HOSTS',Path.home()/'.ssh/northtrade-staging-known_hosts'))
    for path in (key,known_hosts):
        if any(c in str(path) for c in '\n\r\0') or path.is_symlink() or path.resolve().is_relative_to(BASE):raise ValueError('SSH files must be outside Git, regular and privately owned')
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or stat.S_IMODE(info.st_mode)!=0o600:raise ValueError('SSH key and pinned known_hosts must be owned by this user with mode 0600')
    return ['-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
        '-o','ServerAliveCountMax=3','-o','IdentitiesOnly=yes','-o','GlobalKnownHostsFile=/dev/null',
        '-o','UserKnownHostsFile='+str(known_hosts),'-o','HostKeyAlgorithms=ssh-ed25519','-i',str(key)]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--key','--ssh-key',dest='key');p.add_argument('--known-hosts');args=p.parse_args()
    try:print('\n'.join(options(args.key,args.known_hosts)))
    except (OSError,ValueError):print('FAIL: private SSH key/pinned known_hosts unavailable or unsafe; provision access first',file=sys.stderr);sys.exit(1)
