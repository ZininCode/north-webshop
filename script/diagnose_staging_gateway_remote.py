"""Read-only forced-gateway/capabilities diagnosis. No runtime configuration or DB access."""
import json
import os
from pathlib import Path
import pwd
import stat
import subprocess

INSTALL=Path('/usr/local/libexec/northtrade')
USER='northtrade-ci'


def run(args,data=None):
    try:return subprocess.run(args,input=data,capture_output=True,text=True,timeout=20,
                              env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
    except (OSError,subprocess.TimeoutExpired):return None


def summary(result):
    if result is None:return 'tool unavailable or exceeded 20 seconds'
    text=(result.stderr or '').lower()
    if 'permission denied' in text:return 'permission denied (raw output suppressed)'
    if 'sudo:' in text:return 'sudo refused or could not launch the fixed dispatcher (raw output suppressed)'
    if 'modulenotfounderror' in text or 'importerror' in text:return 'installed Python dependency import failed (raw traceback suppressed)'
    if 'denied:' in text:return 'installed protocol/trust/authorization check denied the request (details suppressed)'
    if 'fail: approved operation unavailable' in text:return 'root dispatcher caught an internal exception'
    if 'fail: restricted gateway unavailable' in text:return 'unprivileged gateway caught an internal exception'
    return 'unrecognized output suppressed'


def capability_probe(label,args):
    packet=json.dumps({'command':'nt-capabilities'})+'\n'
    result=run(args,packet)
    if result is None:print('FAIL '+label+' '+summary(result));return False
    try:reply=json.loads(result.stdout)
    except (ValueError,TypeError):reply=None
    expected={'identity':USER,'artifact_deployment':True,'configuration_management':False,'shell':False}
    okay=result.returncode==0 and reply==expected
    print(('PASS ' if okay else 'FAIL ')+label+' exit='+str(result.returncode)+(' exact CI capabilities received' if okay else ' '+summary(result)))
    return okay


def dispatcher_checks():
    # Only import root-owned, non-writable installed code after checking its full path.
    import importlib.util
    import sys
    names=('privileged_deployment','backend_release','northtrade_protocol','staging_config')
    for path in (INSTALL,*INSTALL.parents,*(INSTALL/(name+'.py') for name in names)):
        info=path.lstat()
        if info.st_uid!=0 or info.st_mode&0o022 or not (stat.S_ISDIR(info.st_mode) if path in (INSTALL,*INSTALL.parents) else stat.S_ISREG(info.st_mode)):
            print('FAIL root_dispatcher_read_only_checks untrusted path; no module loaded');return
    sys.path.insert(0,str(INSTALL))
    try:
        spec=importlib.util.spec_from_file_location('northtrade_diagnostic_dispatcher',INSTALL/'privileged_deployment.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    except Exception:
        print('FAIL root_dispatcher_module_import (traceback/values suppressed)');return
    for label,check in (('root_dispatcher_trusted_paths',module.trusted),('root_dispatcher_ci_authorization',lambda:module.authorize(USER))):
        try:check();print('PASS '+label)
        except Exception as error:
            # Exception class only, never the message or private policy contents.
            print('FAIL '+label+' exception='+type(error).__name__)


def main():
    if os.geteuid()!=0:print('FAIL existing administrative sudo required');return 1
    print('INFO diagnostic only: no installation, permissions changes, service actions, runtime secrets or DB checks')
    account=pwd.getpwnam(USER)
    print(('PASS ' if account.pw_shell==str(INSTALL/'gateway-shell') else 'FAIL ')+'ci_login_shell_matches_fixed_gateway')
    access={str(path):'x' for path in reversed((INSTALL,*INSTALL.parents))}
    access.update({str(INSTALL/name):'x' for name in ('gateway-shell','gateway','operate')})
    access.update({str(INSTALL/name):'r' for name in ('ssh_gateway.py','northtrade_protocol.py')})
    for name in access:
        path=Path(name)
        try:
            info=path.lstat()
            print('INFO path='+name+' uid='+str(info.st_uid)+' gid='+str(info.st_gid)+' mode='+oct(stat.S_IMODE(info.st_mode))+' symlink='+str(stat.S_ISLNK(info.st_mode)).lower())
        except OSError:print('FAIL missing/unreadable installed path='+name)
    code='import os,json; paths='+repr(access)+'; print(json.dumps({p:os.access(p,os.X_OK if mode=="x" else os.R_OK) for p,mode in paths.items()}))'
    result=run(['runuser','-u',USER,'--','/usr/bin/python3','-I','-B','-c',code])
    try:flags=json.loads(result.stdout) if result and result.returncode==0 else None
    except ValueError:flags=None
    if isinstance(flags,dict) and set(flags)==set(access):
        for path,okay in flags.items():print(('PASS ' if okay is True else 'FAIL ')+'ci_path_access '+path)
    else:print('FAIL ci_path_access probe unavailable; output suppressed')
    gateway=capability_probe('unprivileged_gateway_capabilities',['runuser','-u',USER,'--','/usr/bin/env','-i','PATH=/usr/sbin:/usr/bin:/sbin:/bin','SSH_ORIGINAL_COMMAND=nt-capabilities',str(INSTALL/'gateway-shell')])
    dispatcher=capability_probe('sudo_dispatcher_capabilities',['runuser','-u',USER,'--','/usr/bin/sudo','-n',str(INSTALL/'operate')])
    if not dispatcher:dispatcher_checks()
    if dispatcher and not gateway:print('CONFIRMED root dispatcher/capabilities work; failure is before or within the unprivileged gateway')
    if gateway and dispatcher:print('INFO both installed capability paths work outside SSH; compare SSH authentication/forced-command context next')
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:
        print('FAIL targeted gateway diagnostic incomplete; private details suppressed');raise SystemExit(1)
