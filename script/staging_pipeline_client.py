"""Pinned closed-protocol client; operation IDs are non-secret actor-bound state references."""
import json
from pathlib import Path
import re
import subprocess
import staging_ssh


class PipelineError(Exception):pass


class Client:
    def __init__(self,target='northtrade-config@vmi3456682.contaboserver.net',key=None,known_hosts=None,operation=None):
        if target not in ('northtrade-config@vmi3456682.contaboserver.net','northtrade-ci@vmi3456682.contaboserver.net'):raise PipelineError('use a restricted staging identity')
        if operation and not re.fullmatch('[0-9a-f]{32}',operation):raise PipelineError('invalid operation ID')
        self.target=target;self.key=key;self.known_hosts=known_hosts;self.operation=operation

    def call(self,command,data=None,output=None):
        wire=('nt-operation '+self.operation+' ' if self.operation else '')+command
        args=['ssh','-T',*staging_ssh.options(self.key,self.known_hosts),self.target,wire]
        try:
            if output:
                with Path(output).open('xb') as stream:result=subprocess.run(args,input=data,stdout=stream,stderr=subprocess.PIPE,timeout=600)
            else:result=subprocess.run(args,input=data,capture_output=True,timeout=600)
        except (OSError,subprocess.TimeoutExpired):raise PipelineError('restricted SSH operation failed/timed out; durable reservation retained for review') from None
        if result.returncode:
            for line in result.stderr.decode(errors='replace').splitlines():
                if line.startswith(('FAIL operation: ','DENIED: ')) and len(line)<500:raise PipelineError(' '.join(command.split()[:2])+': '+line)
            raise PipelineError('restricted operation '+' '.join(command.split()[:2])+' rejected/failed (exit '+str(result.returncode)+'); private output suppressed; check installed helper version/authentication and operation status')
        if output:return None
        try:return json.loads(result.stdout)
        except (ValueError,TypeError):raise PipelineError('invalid restricted operation response; contents suppressed') from None

    def require(self):
        state=Client(self.target,self.key,self.known_hosts).call('nt-pipeline inspect')
        if state.get('id')!=self.operation or state.get('owner')!=self.target.split('@')[0]:raise PipelineError('durable operation is missing or belongs to another identity')
        return state

    def stage(self,value):return self.call('nt-pipeline stage '+value)
