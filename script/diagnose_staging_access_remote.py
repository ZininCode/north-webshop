"""Targeted read-only sudo-format and provisioning-rollback diagnosis. No runtime secrets."""
import os
from pathlib import Path
import re
import stat
import subprocess

USERS=('northtrade-ci','northtrade-config')
OPERATE='/usr/local/libexec/northtrade/operate'


def command(args,data=None):
    try:
        return subprocess.run(args,input=data,capture_output=True,text=True,timeout=20,
                              env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C','COLUMNS':'1000'})
    except (OSError,subprocess.TimeoutExpired):return None


def rollback_state(backup,ssh_config,sudo_file):
    """Return comparisons only; never return configuration bytes."""
    result={}
    for key,current,saved in (('ssh_config',ssh_config,backup/'sshd_config'),('sudoers',sudo_file,backup/'sudoers')):
        if saved.is_file():
            result[key]='RESTORED_BYTES_MATCH' if current.is_file() and not current.is_symlink() and current.read_bytes()==saved.read_bytes() else 'MISMATCH_OR_MISSING'
        elif key=='sudoers':
            result[key]='RESTORED_ABSENCE_MATCH' if not current.exists() and not current.is_symlink() else 'UNEXPECTED_FILE'
        else:result[key]='BACKUP_MISSING'
    return result


def listing_summary(text):
    """Describe sudo's listing without echoing arbitrary policy commands or defaults."""
    lines=text.splitlines()
    records=[line.strip() for line in lines if line.strip().startswith('(')]
    expected='(root) NOPASSWD: NOSETENV: '+OPERATE+' ""'
    dispatcher=[line for line in lines if OPERATE in line]
    tags=[]
    for line in dispatcher:
        tags.append([tag for tag in re.findall(r'\b(?:NOPASSWD|PASSWD|NOSETENV|SETENV):',line)])
    return {'grant_header_count':len(records),'dispatcher_line_count':len(dispatcher),
            'old_exact_validator_accepts':records==[expected],
            'dispatcher_tag_orders':tags,
            'dispatcher_empty_argument_marker_seen':any(OPERATE+' ""' in line for line in dispatcher)}


def main():
    if os.geteuid()!=0:
        print('FAIL administrative sudo required; no changes made');return 1
    print('INFO diagnostic is read-only: no policy installation, helper execution, reload, restart or deployment')
    version=command(['/usr/bin/sudo','-V'])
    if version:
        match=re.search(r'Sudo version ([0-9][0-9A-Za-z.+~-]*)',version.stdout)
        print('INFO sudo_version='+ (match[1] if match else 'unavailable'))
    # Parse a fixed candidate on stdin, NOT the active sudoers file; no privileges are granted.
    candidate='\n'.join(user+' ALL=(root) NOPASSWD: NOSETENV: '+OPERATE+' ""' for user in USERS)+'\n'
    native=command(['cvtsudoers','-f','sudoers'],candidate)
    if native and native.returncode==0:
        canonical=' '.join(native.stdout.replace('\\\n',' ').split())
        reversed_tags='NOSETENV: NOPASSWD:' in canonical
        print('INFO native_candidate_render_tag_order='+('NOSETENV,NOPASSWD' if reversed_tags else 'OTHER'))
        print('INFO native_candidate_render_wraps_command='+str('\\\n' in native.stdout).lower())
        print('INFO candidate_has_exact_empty_arguments='+str(OPERATE+' ""' in canonical).lower())
    else:print('INFO native_candidate_render=unavailable; active policy unchanged')
    import json
    for user in USERS:
        for flag in ('-l','-ll'):
            listing=command(['/usr/bin/sudo',flag,'-U',user])
            if listing is None:
                print('INFO '+user+' '+flag+' unavailable');continue
            print('INFO current_policy '+user+' '+flag+' exit='+str(listing.returncode)+' summary='+json.dumps(listing_summary(listing.stdout),sort_keys=True))
    # Retained backups are root-created; choose only the latest protected access backup.
    base=Path('/var/backups/northtrade')
    candidates=[]
    if base.is_dir() and not base.is_symlink() and base.stat().st_uid==0:
        for path in base.glob('access-*'):
            if re.fullmatch(r'access-[0-9]{8}T[0-9]{6}Z',path.name):
                info=path.lstat()
                if stat.S_ISDIR(info.st_mode) and info.st_uid==0 and stat.S_IMODE(info.st_mode)==0o700:candidates.append(path)
    if not candidates:
        print('FAIL rollback comparison: protected provisioning backup not found');return 1
    backup=max(candidates,key=lambda path:path.name)
    print('INFO compared_backup='+str(backup))
    outcomes=rollback_state(backup,Path('/etc/ssh/sshd_config'),Path('/etc/sudoers.d/northtrade-deployment'))
    healthy=True
    for name,value in outcomes.items():
        passed=value.startswith('RESTORED_');healthy=healthy and passed
        print(('PASS ' if passed else 'FAIL ')+name+' '+value)
    for name,args in (('restored_sudoers_syntax',['visudo','-cf','/etc/sudoers']),('restored_sshd_syntax',['/usr/sbin/sshd','-t'])):
        result=command(args);passed=result is not None and result.returncode==0;healthy=healthy and passed
        print(('PASS ' if passed else 'FAIL ')+name+' (output suppressed)')
    print('INFO at the reported failure stage: SSH reload and North Trade enable/start stages had not been reached')
    print('INFO earlier account/helper/key/policy installations are outside the SSH/sudo file rollback; no cleanup attempted')
    return 0 if healthy else 1


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError):
        print('FAIL read-only diagnostic could not complete; private output suppressed');raise SystemExit(1)
