"""Unprivileged forced SSH gateway; never evaluates SSH_ORIGINAL_COMMAND as code."""
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys

INSTALL=Path('/usr/local/libexec/northtrade')
sys.path.insert(0,str(INSTALL))
from northtrade_protocol import Denied,parse


def main():
    actor=pwd.getpwuid(os.getuid()).pw_name
    original=os.environ.get('SSH_ORIGINAL_COMMAND','')
    request=parse(original,actor)
    process=subprocess.Popen(['/usr/bin/sudo','-n',str(INSTALL/'operate')],stdin=subprocess.PIPE)
    try:
        process.stdin.write((json.dumps({'command':original})+'\n').encode());process.stdin.flush()
        if (request['action']=='pipeline' and request['pipeline_action'] in ('put','begin')) or request['action']=='upload' or (request['action']=='config' and request['config_action'] in ('apply','prepare')):
            shutil.copyfileobj(sys.stdin.buffer,process.stdin,1024*1024)
        process.stdin.close()
        return process.wait()
    except (OSError,BrokenPipeError):
        process.stdin.close();process.wait();return 1


if __name__=='__main__':
    try:sys.exit(main())
    except Denied:print('DENIED: operation not permitted',file=sys.stderr);sys.exit(126)
    except (OSError,ValueError,KeyError):print('FAIL: restricted gateway unavailable',file=sys.stderr);sys.exit(1)
