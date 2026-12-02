"""Read-only inspection of a completed operation and SSH home traversal; never replays finish."""
import ast
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys

BASE=Path('/var/lib/northtrade-deploy')


def record(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o600:raise RuntimeError('unsafe/missing protected operation record')
    return json.loads(path.read_text())


def main():
    identifier=sys.argv[1]
    if os.geteuid()!=0 or not re.fullmatch('[0-9a-f]{32}',identifier):raise RuntimeError('administrative sudo and valid operation ID required')
    state=record(BASE/'operations'/(identifier+'.json'))
    print(('PASS ' if state.get('id')==identifier and state.get('phase')=='completed' else 'FAIL ')+'operation_record_completed')
    print(('PASS ' if not (BASE/'active-operation.json').exists() else 'INFO ')+'active_reservation_'+('absent' if not (BASE/'active-operation.json').exists() else 'present_no_action_taken'))
    candidate=state.get('candidate')
    if candidate:
        print(('PASS ' if record(BASE/'frontend-current.json')==candidate else 'FAIL ')+'retained_frontend_pointer_matches_operation')
        commit=candidate.get('commit','')
        if re.fullmatch('[0-9a-f]{40}',commit):
            print('INFO operation_commit='+commit)
            print(('PASS ' if Path('/opt/northtrade/current').resolve().name==commit else 'FAIL ')+'backend_pointer_matches_operation_commit')
    path=Path('/usr/local/libexec/northtrade/privileged_deployment.py');info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:raise RuntimeError('untrusted installed helper source')
    tree=ast.parse(path.read_text())
    stdout_logs=False
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name=='verify_active':
            for call in ast.walk(node):
                if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='print' and not any(keyword.arg=='file' for keyword in call.keywords):stdout_logs=True
    print('INFO installed_verify_active_progress_on_stdout='+str(stdout_logs).lower())
    for user in ('northtrade-config','northtrade-ci'):
        home=Path('/var/lib/northtrade-identities')/user
        if pwd.getpwnam(user).pw_dir!=str(home):print('FAIL '+user+' unexpected_home_path; contents suppressed');continue
        paths=[Path('/var'),Path('/var/lib'),home.parent,home]
        for path in paths:
            info=path.lstat()
            print('INFO home_path='+str(path)+' mode='+oct(stat.S_IMODE(info.st_mode))+' uid='+str(info.st_uid)+' gid='+str(info.st_gid)+' symlink='+str(stat.S_ISLNK(info.st_mode)).lower())
        code='import os,json; print(json.dumps({p:os.access(p,os.X_OK) for p in '+repr([str(path) for path in paths])+'}))'
        result=subprocess.run(['runuser','-u',user,'--','/usr/bin/python3','-I','-B','-c',code],capture_output=True,text=True,timeout=15)
        if result.returncode:print('FAIL '+user+' home_access_probe; output suppressed');continue
        flags=json.loads(result.stdout)
        for path in paths:print(('PASS ' if flags.get(str(path)) is True else 'FAIL ')+user+' home_traversal '+str(path))
    print('INFO no finish/deployment/rollback/unlock, permissions, policies or service actions performed')


if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt):print('FAIL read-only completion diagnostic incomplete; private details suppressed');raise SystemExit(1)
