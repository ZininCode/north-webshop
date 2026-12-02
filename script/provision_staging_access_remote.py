"""Administrative provisioning only. Never callable through deployment sudo authorization."""
import argparse
import fcntl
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
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from northtrade_protocol import INSTALL,USERS,CI_USER,LOCAL_USER,public_key,authorized_key,sudoers,ssh_block

FILES={
 'staging_identity_permissions.py':'staging_identity_permissions.py',
 'staging_operation.py':'staging_operation.py','deploy_staging_frontend.py':'deploy_staging_frontend.py',
 'northtrade-operate.sh':'operate','northtrade-gateway.sh':'gateway',
 'staging-config-privileged.sh':'manage-config','privileged_deployment.py':'privileged_deployment.py',
 'ssh_gateway.py':'ssh_gateway.py','northtrade_protocol.py':'northtrade_protocol.py','staging_config.py':'staging_config.py',
 'staging_backend_checks.py':'staging_backend_checks.py','backend_release.py':'backend_release.py',
 'inspect_staging_failure.py':'inspect_staging_failure.py','deploy-staging-backend-remote.sh':'deploy-staging-backend-remote.sh',
 'deploy-staging-backend.sh':'deploy-staging-backend.sh'}
SSH_CONFIG=Path('/etc/ssh/sshd_config')
BEGIN='# BEGIN NORTHTRADE RESTRICTED ACCESS'
END='# END NORTHTRADE RESTRICTED ACCESS'


def run(args,timeout=20):
    result=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if result.returncode:raise RuntimeError('Required administrative check failed: '+' '.join(args)+' (output suppressed)')
    return result.stdout.strip()


def atomic(path,data,mode):
    fd,name=tempfile.mkstemp(prefix='.northtrade-provision-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            os.fchown(stream.fileno(),0,0);os.fchmod(stream.fileno(),mode)
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
    finally:Path(name).unlink(missing_ok=True)


def managed_ssh(original):
    if original.count(BEGIN)!=original.count(END) or original.count(BEGIN)>1:raise RuntimeError('Malformed existing North Trade SSH block')
    if BEGIN in original:
        start=original.index(BEGIN);end=original.index(END)+len(END)
        original=original[:start]+original[end:]
    return original.rstrip()+'\n\n'+ssh_block()


def ssh_effective(user):
    result=run(['/usr/sbin/sshd','-T','-C',f'user={user},host=localhost,addr=127.0.0.1'])
    values={}
    for line in result.splitlines():
        key,_,value=line.partition(' ');values.setdefault(key,[]).append(value)
    return values


def validate_ssh(user):
    values=ssh_effective(user)
    expected={'pubkeyacceptedalgorithms':'ssh-ed25519','authenticationmethods':'publickey','passwordauthentication':'no','kbdinteractiveauthentication':'no',
        'forcecommand':INSTALL+'/gateway','authorizedkeysfile':'/etc/ssh/northtrade-keys/%u','disableforwarding':'yes',
        'permittty':'no','permituserrc':'no','allowtcpforwarding':'no','allowstreamlocalforwarding':'no','allowagentforwarding':'no','x11forwarding':'no'}
    for key,value in expected.items():
        if values.get(key)!=[value]:raise RuntimeError('Effective SSH policy mismatch: '+key+'; existing policy must be reviewed')
    for name in ' '.join(values.get('acceptenv',[])).split():
        if name not in ('LANG','LC_*'):raise RuntimeError('Unsafe inherited SSH AcceptEnv policy; no global policy weakened')


def validate_sudo_listing(listing,user):
    """Consume the entire C-locale grant section; accept only the one approved rule."""
    heading=re.compile(r'^User '+re.escape(user)+r' may run the following commands on [^\r\n]+:$',re.MULTILINE)
    headings=list(heading.finditer(listing))
    if len(headings)!=1:raise RuntimeError('Effective sudo listing has an unrecognized grant section for '+user)
    # Native sudo/cvtsudoers can wrap with indentation or an explicit continuation.
    body=' '.join(listing[headings[0].end():].replace('\\\n',' ').split())
    match=re.fullmatch(r'\(root\)\s+((?:(?:NOPASSWD|NOSETENV):\s*){2})'+re.escape(INSTALL+'/operate')+r'\s+""',body)
    if not match or set(re.findall(r'(NOPASSWD|NOSETENV):',match[1]))!={'NOPASSWD','NOSETENV'}:
        raise RuntimeError('Effective sudo grants must be exactly root, NOPASSWD, NOSETENV, fixed dispatcher, empty arguments, and no additional grants for '+user+'; policy values suppressed')
    # Do not silently ignore another grant record hidden before the expected heading.
    if re.search(r'^\s*\(',listing[:headings[0].start()],re.MULTILINE):
        raise RuntimeError('Unexpected effective sudo grant outside the command section for '+user)


def validate_sudo(user):
    result=subprocess.run(['sudo','-l','-U',user],capture_output=True,text=True,timeout=20,
                          env=dict(os.environ,LC_ALL='C',COLUMNS='1000'))
    if result.returncode:raise RuntimeError('Effective sudo listing unavailable for '+user+'; output suppressed')
    validate_sudo_listing(result.stdout,user)


ROOT_UID=0
ROOT_GID=0


def protected_node(path,mode,directory=False):
    try:info=path.lstat()
    except OSError:raise RuntimeError('Required retained provisioning file/directory is missing or unreadable: '+str(path)) from None
    if (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))!=(ROOT_UID,ROOT_GID,mode) or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('Retained provisioning file/directory has unsafe ownership, type or mode: '+str(path))


def validate_retained_identity(user,account,home,key,root,policy_path,policy,keys):
    """Resume only the exact root-managed account/key/policy from the interrupted setup."""
    app=pwd.getpwnam('northtrade')
    if account.pw_name!=user or account.pw_dir!=str(home) or account.pw_shell!=str(root/'gateway-shell'):
        raise RuntimeError('Refusing to take over an existing unmanaged account: '+user)
    if account.pw_uid in (0,app.pw_uid) or account.pw_gid in (0,app.pw_gid):
        raise RuntimeError('Retained identity shares root/application ownership: '+user)
    import grp
    if grp.getgrgid(account.pw_gid).gr_name!=user or run(['id','-G',user]).split()!=[str(account.pw_gid)]:
        raise RuntimeError('Retained identity has unexpected primary or supplemental groups: '+user)
    status=run(['passwd','-S',user]).split()
    if len(status)<2 or status[:2]!=[user,'L']:raise RuntimeError('Retained identity must have a locked/unusable password: '+user)
    protected_node(home,0o755,True)
    protected_node(root/'gateway-shell',0o755)
    protected_node(policy_path,0o600)
    if json.loads(policy_path.read_text())!=policy:raise RuntimeError('Retained authorization policy differs; explicit maintenance review required')
    protected_node(keys,0o755,True);protected_node(keys/user,0o644)
    if (keys/user).read_text()!=authorized_key(key):raise RuntimeError('Retained public key/forced restrictions differ; keys were not replaced: '+user)


def ensure_helper_directory(path):
    """Set public-code traversal explicitly; mkdir's mode is reduced by the process umask."""
    try:path.mkdir(mode=0o755)
    except FileExistsError:pass
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        info=os.fstat(fd)
        if (info.st_uid,info.st_gid)!=(ROOT_UID,ROOT_GID) or info.st_mode&0o022:
            raise RuntimeError('Unsafe trusted helper directory ownership/permissions: '+str(path))
        # Do not expose unrelated files that may have relied on a private shared parent.
        if path==Path(INSTALL).parent and stat.S_IMODE(info.st_mode)!=0o755:
            if set(os.listdir(fd))-{Path(INSTALL).name}:
                raise RuntimeError('Shared libexec contains unrelated entries; review access before changing its mode')
        os.fchmod(fd,0o755)
    finally:os.close(fd)


def prepare_helper_directory(path,helpers_only=False):
    if helpers_only:protected_node(path,0o755,True)  # Validate existing modes; maintenance never repairs them.
    else:ensure_helper_directory(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--yes',action='store_true');parser.add_argument('--helpers-only',action='store_true');args=parser.parse_args()
    if not args.yes or os.geteuid()!=0 or os.environ.get('SUDO_USER') in USERS+('northtrade',):raise RuntimeError('Initial administrative sudo and --yes required')
    os.umask(0o077)
    deployment_lock=open('/run/lock/northtrade-deploy.lock','a')
    fcntl.flock(deployment_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if Path('/var/lib/northtrade-deploy/active-operation.json').exists():raise RuntimeError('Unfinished staging operation; helper maintenance blocked')
    source=Path(__file__).resolve().parent
    manifest=json.loads((source/'bundle-manifest.json').read_text())
    expected=set(FILES)|{'ci.pub','local.pub','northtrade_protocol.py','provision_staging_access_remote.py'}
    if set(manifest)!=expected:raise RuntimeError('Unexpected provisioning bundle contents')
    for name,digest in manifest.items():
        if Path(name).name!=name or hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Provisioning bundle checksum mismatch')
    ci=public_key((source/'ci.pub').read_text());local=public_key((source/'local.pub').read_text())
    if ci==local:raise RuntimeError('CI and local management must use different SSH keys')
    for tool in ('visudo','sshd','useradd','passwd','systemctl','runuser','ssh-keygen','mysql','mysqldump','curl','flock'):
        if not shutil.which(tool):raise RuntimeError('Required VPS tool missing: '+tool)
    run(['/usr/sbin/sshd','-t'])
    if run(['systemctl','show','northtrade.service','-p','User','--value'])!='northtrade':raise RuntimeError('North Trade must run as its separate application user')
    before_state=run(['systemctl','show','northtrade.service','-p','ActiveState','--value'])
    admin=os.environ.get('SUDO_USER','root');admin_before=ssh_effective(admin)
    root=Path(INSTALL)
    for directory in (*reversed(root.parents),root):
        if directory in (root.parent,root):
            prepare_helper_directory(directory,args.helpers_only)
        info=directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022:raise RuntimeError('Unsafe trusted helper directory')
    policy={'configuration_users':[LOCAL_USER],'deployment_users':list(USERS),'ci_users':[CI_USER]}
    policy_path=Path('/etc/northtrade/deployment-auth.json')
    identities=Path('/var/lib/northtrade-identities');keys=Path('/etc/ssh/northtrade-keys')
    if args.helpers_only and not policy_path.exists():raise RuntimeError('Helper-only update requires the existing authorization policy')
    if policy_path.exists() or policy_path.is_symlink():
        protected_node(policy_path,0o600)
        if json.loads(policy_path.read_text())!=policy:raise RuntimeError('Existing authorization policy differs; explicit maintenance review required')
    # Inspect retained accounts/keys BEFORE overwriting any installed helpers or policy.
    for user,key in ((CI_USER,ci),(LOCAL_USER,local)):
        if (keys/user).exists() or (keys/user).is_symlink():
            protected_node(keys,0o755,True);protected_node(keys/user,0o644)
            if (keys/user).read_text()!=authorized_key(key):raise RuntimeError('Existing public key/restrictions differ; explicit key rotation required: '+user)
        try:account=pwd.getpwnam(user)
        except KeyError:
            if args.helpers_only:raise RuntimeError('Helper-only update requires both existing deployment identities') from None
            continue
        validate_retained_identity(user,account,identities/user,key,root,policy_path,policy,keys)
    backup=Path('/var/backups/northtrade/access-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()))
    backup.mkdir(mode=0o700)
    for target in (*FILES.values(),'gateway-shell'):
        path=root/target
        if path.exists():
            info=path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0:raise RuntimeError('Existing helper is not trusted')
            (backup/target).write_bytes(path.read_bytes());(backup/target).chmod(0o600)
    for name,target in FILES.items():atomic(root/target,(source/name).read_bytes(),0o755 if target in ('operate','gateway','manage-config') or target.endswith('.sh') else 0o644)
    atomic(root/'gateway-shell',(source/'northtrade-gateway.sh').read_bytes(),0o755)
    if args.helpers_only:
        print('PASS root-owned helpers updated only; no accounts/keys/directory-permissions/policies/services/application changes.')
        print('Protected helper backup: '+str(backup));return
    state_root=Path('/var/lib/northtrade-deploy');state_root.mkdir(mode=0o700,exist_ok=True)
    if state_root.lstat().st_uid!=0 or not state_root.is_dir() or state_root.is_symlink():raise RuntimeError('Unsafe deployment state directory')
    state_root.chmod(0o700)
    tickets=state_root/'tickets';tickets.mkdir(mode=0o700,exist_ok=True)
    if not stat.S_ISDIR(tickets.lstat().st_mode) or tickets.lstat().st_uid!=0:raise RuntimeError('Unsafe ticket directory')
    tickets.chmod(0o700)
    if not policy_path.exists():atomic(policy_path,(json.dumps(policy,indent=2)+'\n').encode(),0o600)
    from staging_identity_permissions import ensure_identity_parent
    identities=Path('/var/lib/northtrade-identities');ensure_identity_parent(identities)
    managed=state_root/'access-provisioned.json'
    for user in USERS:
        home=identities/user
        try:account=pwd.getpwnam(user)
        except KeyError:
            home.mkdir(mode=0o755)
            run(['useradd','--no-create-home','--user-group','--home-dir',str(home),'--shell',str(root/'gateway-shell'),'--password','*',user])
            account=pwd.getpwnam(user)
        else:
            # Fully validated before installation; never reset an existing password or key.
            pass
        if account.pw_uid in (0,pwd.getpwnam('northtrade').pw_uid) or account.pw_gid in (0,pwd.getpwnam('northtrade').pw_gid):raise RuntimeError('Dedicated identity must not share root/application ownership')
        if len(run(['id','-G',user]).split())!=1:raise RuntimeError('Dedicated account must not have supplemental/app/sudo groups')
        if home.lstat().st_uid!=0 or not stat.S_ISDIR(home.lstat().st_mode):raise RuntimeError('Dedicated home must be root-owned')
        home.chmod(0o755)
    keys=Path('/etc/ssh/northtrade-keys');keys.mkdir(mode=0o755,exist_ok=True)
    if keys.lstat().st_uid!=0 or not stat.S_ISDIR(keys.lstat().st_mode):raise RuntimeError('Unsafe managed key directory')
    keys.chmod(0o755)
    for user,key in ((CI_USER,ci),(LOCAL_USER,local)):
        if not (keys/user).exists():atomic(keys/user,authorized_key(key).encode(),0o644)
    # Save the exact previous SSH/sudo configuration; never change unrelated Match rules.
    ssh_mode=stat.S_IMODE(SSH_CONFIG.stat().st_mode)
    original=SSH_CONFIG.read_bytes();(backup/'sshd_config').write_bytes(original)
    sudo_path=Path('/etc/sudoers.d/northtrade-deployment')
    old_sudo=sudo_path.read_bytes() if sudo_path.exists() else None
    if old_sudo is not None:(backup/'sudoers').write_bytes(old_sudo)
    try:
        atomic(sudo_path,sudoers().encode(),0o440);run(['visudo','-cf','/etc/sudoers'])
        atomic(SSH_CONFIG,managed_ssh(original.decode()).encode(),ssh_mode)
        run(['/usr/sbin/sshd','-t'])
        for user in USERS:
            validate_ssh(user)
            validate_sudo(user)
        if ssh_effective(admin)!=admin_before:raise RuntimeError('Administrator effective SSH configuration changed; refusing reload')
        run(['systemctl','reload','ssh.service'])
    except BaseException:
        atomic(SSH_CONFIG,original,ssh_mode)
        if old_sudo is None:sudo_path.unlink(missing_ok=True)
        else:atomic(sudo_path,old_sudo,0o440)
        raise
    # Enable only; NEVER --now, restart, migrate, or deploy application code here.
    run(['systemctl','enable','northtrade.service'])
    if run(['systemctl','is-enabled','northtrade.service'])!='enabled':raise RuntimeError('Boot enablement not confirmed')
    if run(['systemctl','show','northtrade.service','-p','ActiveState','--value'])!=before_state:raise RuntimeError('Application activity changed unexpectedly; review required')
    atomic(managed,(json.dumps({'users':list(USERS),'host_key_pinning':'required','service_enabled':True})+'\n').encode(),0o600)
    print('PASS: restricted access provisioned; North Trade boot enablement confirmed; no app restart/deployment. Keep the admin session available until local authorization checks pass.')
    print('Protected administrative backup: '+str(backup))


if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as error:print(('Reason: '+str(error)+'\n' if isinstance(error,RuntimeError) else '')+'FAIL: provisioning stopped; SSH/sudo rollback attempted if validation failed. Preserve admin access and review protected state; no application deployment performed.',file=sys.stderr);sys.exit(1)
