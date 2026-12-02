"""Root-managed empty identity homes: execute-only shared parent, no credential/file access."""
import fcntl
import os
from pathlib import Path
import stat

ROOT_UID=0
ROOT_GID=0
USERS={'northtrade-ci','northtrade-config'}


def ensure_identity_parent(path,existing_only=False):
    if not existing_only:
        try:path.mkdir(mode=0o711)
        except FileExistsError:pass
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        info=os.fstat(fd)
        if (info.st_uid,info.st_gid)!=(ROOT_UID,ROOT_GID) or stat.S_IMODE(info.st_mode) not in (0o700,0o711,0o755):
            raise RuntimeError('identity parent must be root:root with reviewed mode 0700, 0711 or 0755; no change made')
        names=set(os.listdir(fd))
        if (existing_only and names!=USERS) or names-USERS:
            raise RuntimeError('identity parent contents do not match the two dedicated homes; no change made')
        for name in sorted(names):
            child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            try:
                info=os.fstat(child)
                if (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))!=(ROOT_UID,ROOT_GID,0o755):
                    raise RuntimeError('dedicated homes must remain root:root 0755; no change made')
                if os.listdir(child):raise RuntimeError('unexpected contents in a dedicated home; review required; no change made')
            finally:os.close(child)
        # Explicit after validation: umask must not remove traversal for these accounts.
        os.fchmod(fd,0o711)
        info=os.fstat(fd)
        if (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))!=(ROOT_UID,ROOT_GID,0o711):raise RuntimeError('identity parent verification failed')
    finally:os.close(fd)


def repair():
    if os.geteuid()!=0:raise RuntimeError('existing administrative sudo required')
    lock=os.open('/run/lock/northtrade-deploy.lock',os.O_RDWR|os.O_NOFOLLOW)
    try:
        info=os.fstat(lock)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o600:raise RuntimeError('unsafe/missing existing staging lock')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        active=Path('/var/lib/northtrade-deploy/active-operation.json')
        if active.exists() or active.is_symlink():raise RuntimeError('active staging reservation; repair stopped without releasing it')
        for path in ('/','/var','/var/lib'):
            info=os.lstat(path)
            if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:raise RuntimeError('unsafe or symlinked ancestor; repair stopped')
        ensure_identity_parent(Path('/var/lib/northtrade-identities'),existing_only=True)
        print('PASS identity parent root:root 0711; both empty root-owned homes unchanged at 0755; no SSH/key/policy/credential/service changes')
    finally:os.close(lock)


if __name__=='__main__':
    try:repair()
    except (OSError,RuntimeError,KeyboardInterrupt) as error:
        print('FAIL identity-parent repair: '+(str(error) if isinstance(error,RuntimeError) else 'lock/directory check or mode update failed; private details suppressed'))
        raise SystemExit(1)
