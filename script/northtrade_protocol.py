"""Closed North Trade SSH protocol. No user-supplied paths or shell commands."""
import base64
import re
import shlex
import struct

CI_USER='northtrade-ci'
LOCAL_USER='northtrade-config'
USERS=(CI_USER,LOCAL_USER)
INSTALL='/usr/local/libexec/northtrade'
MAX_JAR=256*1024*1024


class Denied(Exception):pass


def parse(command,actor):
    if actor not in USERS or not isinstance(command,str) or len(command)>2048:raise Denied('unauthorized identity/command')
    try:args=shlex.split(command)
    except ValueError:raise Denied('invalid protocol command') from None
    if len(args)>=3 and args[0]=='nt-operation' and re.fullmatch('[0-9a-f]{32}',args[1]):
        if args[2]=='nt-operation':raise Denied('nested operation contexts forbidden')
        child=parse(shlex.join(args[2:]),actor)
        if child['action']=='pipeline' and child['pipeline_action'] in ('begin','inspect','version'):raise Denied('invalid operation context')
        child['operation_id']=args[1];return child
    if args[:1]==['nt-pipeline']:
        if args[1:] in (['inspect'],['version']):return {'action':'pipeline','pipeline_action':args[1]}
        if len(args)==3 and args[1]=='begin' and args[2] in ('deploy','config','rollback'):
            if args[2]=='config' and actor!=LOCAL_USER:raise Denied('CI cannot manage configuration')
            return {'action':'pipeline','pipeline_action':'begin','mode':args[2]}
        if len(args)==3 and args[1]=='stage' and args[2] in ('frontend-running','frontend-done','frontend-failed'):
            return {'action':'pipeline','pipeline_action':'stage','phase':args[2]}
        if len(args)==2 and args[1] in ('finish','abandon','abandon-stopped','recover-rollback'):return {'action':'pipeline','pipeline_action':args[1]}
        if len(args) in (3,4) and args[1] in ('put','get') and args[2] in ('candidate','previous'):
            if args[1]=='get' and len(args)==3:return {'action':'pipeline','pipeline_action':'get','which':args[2]}
            if args[1]=='put' and len(args)==4 and re.fullmatch('[0-9]{1,10}',args[3]) and 0<int(args[3])<=MAX_JAR:
                return {'action':'pipeline','pipeline_action':'put','which':args[2],'size':int(args[3])}
        raise Denied('invalid pipeline command')
    if args in (['nt-status'],['nt-capabilities'],['nt-rollback']):return {'action':args[0][3:]}
    if len(args)==5 and args[0]=='nt-upload':
        commit,digest,run,size=args[1:]
        if not re.fullmatch('[0-9a-f]{40}',commit) or not re.fullmatch('[0-9a-f]{64}',digest) or not re.fullmatch('[0-9]{1,20}',run) or not re.fullmatch('[0-9]{1,10}',size):raise Denied('invalid artifact metadata')
        if int(run)<1 or not 1<=int(size)<=MAX_JAR:raise Denied('invalid artifact size/run')
        return {'action':'upload','commit':commit,'sha256':digest,'ci_run_id':run,'size':int(size)}
    if len(args) in (2,3) and args[0]=='nt-deploy' and re.fullmatch('[0-9a-f]{32}',args[1]):
        result={'action':'deploy','ticket':args[1]}
        if len(args)==3:
            if actor!=LOCAL_USER or not re.fullmatch('[0-9a-f]{32}',args[2]):raise Denied('CI cannot apply configuration')
            result['configuration_transaction']=args[2]
        return result
    if len(args)>=2 and args[0]=='nt-config':
        if actor!=LOCAL_USER:raise Denied('CI cannot manage configuration')
        action=args[1]
        if action in ('apply','prepare','cleanup') and len(args)==2:return {'action':'config','config_action':action}
        if action in ('abort','rollback') and len(args) in (4,5) and args[2]=='--transaction' and re.fullmatch('[0-9a-f]{32}',args[3]):
            result={'action':'config','config_action':action,'transaction':args[3]}
            if len(args)==5:
                if action!='rollback' or args[4]!='--previous-oauth-valid':raise Denied('invalid configuration option')
                result['previous_oauth_valid']=True
            return result
    raise Denied('operation not permitted')


def public_key(text):
    parts=text.strip().split()
    if len(parts) not in (2,3) or parts[0]!='ssh-ed25519':raise Denied('one Ed25519 public key required')
    try:
        blob=base64.b64decode(parts[1],validate=True)
        size=struct.unpack('>I',blob[:4])[0]
        if size!=11 or blob[4:15]!=b'ssh-ed25519' or struct.unpack('>I',blob[15:19])[0]!=32 or len(blob)!=51:raise ValueError()
    except (ValueError,struct.error):raise Denied('invalid Ed25519 public key') from None
    return 'ssh-ed25519 '+parts[1]


def authorized_key(key):return 'restrict,command="'+INSTALL+'/gateway" '+public_key(key)+'\n'


def sudoers():
    # Empty quoted argument specification means NO arguments, not arbitrary arguments.
    return '\n'.join(f'{user} ALL=(root) NOPASSWD: NOSETENV: {INSTALL}/operate ""' for user in USERS)+'\n'


def ssh_block():
    return '''# BEGIN NORTHTRADE RESTRICTED ACCESS
Match all
Match User northtrade-ci,northtrade-config
    AuthenticationMethods publickey
    PubkeyAuthentication yes
    PubkeyAcceptedAlgorithms ssh-ed25519
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    AuthorizedKeysFile /etc/ssh/northtrade-keys/%u
    AuthorizedKeysCommand none
    ForceCommand /usr/local/libexec/northtrade/gateway
    DisableForwarding yes
    AllowTcpForwarding no
    AllowStreamLocalForwarding no
    AllowAgentForwarding no
    X11Forwarding no
    PermitTunnel no
    PermitTTY no
    PermitUserRC no
Match all
# END NORTHTRADE RESTRICTED ACCESS
'''
