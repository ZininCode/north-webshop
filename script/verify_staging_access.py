"""Read-only post-provision SSH authorization checks. Never deploys or updates configuration."""
import argparse
import json
import subprocess
import sys
from northtrade_protocol import CI_USER,LOCAL_USER
from staging_ssh import options

HOST='vmi3456682.contaboserver.net'
DENIED=['id','sh','sudo /bin/sh','cat /etc/northtrade/staging.env','systemctl stop snpvars.service',
        'scp -t /tmp/anything','internal-sftp','nt-upload ../unsafe','nt-deploy '+'a'*32+' /etc/northtrade/staging.env']


class VerificationError(Exception):pass


def fail(user,stage,reason):
    raise VerificationError('identity='+user+' stage='+stage+': '+reason)


def ssh_failure(result,user):
    # Classify captured output; never return it or interpolate arbitrary remote data.
    output=(result.stderr or '').lower()
    if 'host key verification failed' in output or 'remote host identification has changed' in output:
        return 'pinned host identity verification failed; do not bypass the pin'
    if 'agent refused operation' in output or 'signing failed' in output:
        return 'SSH agent could not sign with the selected key; unlock/load that key locally'
    if 'permission denied (publickey' in output:
        advice='; BatchMode=yes requires a passphrase-protected key to be unlocked in ssh-agent (ssh-add)' if user==LOCAL_USER else '; the unencrypted CI key does not require ssh-agent'
        return 'SSH public-key authentication rejected'+advice
    if 'connection refused' in output:return 'SSH connection refused'
    if 'timed out' in output:return 'SSH connection timed out'
    if 'could not resolve hostname' in output:return 'SSH hostname resolution failed'
    if 'sudo:' in output:return 'remote fixed-dispatcher sudo authorization failed; preserve administrative access'
    if result.returncode==126:return 'remote forced gateway denied this operation'
    return 'SSH/remote operation failed (exit='+str(result.returncode)+'); unrecognized private output suppressed'


def request(prefix,operation,user,stage,expected=0):
    try:
        result=subprocess.run(prefix+[operation],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=20)
    except subprocess.TimeoutExpired:fail(user,stage,'SSH check exceeded 20 seconds')
    except OSError:fail(user,stage,'local SSH executable/transport unavailable')
    if result.returncode!=expected:
        reason=ssh_failure(result,user) if result.returncode else 'forbidden operation was accepted; stop and review authorization'
        fail(user,stage,reason+('; expected explicit denial exit=126' if expected==126 else ''))
    return result


def json_status(result,user,stage):
    try:value=json.loads(result.stdout)
    except (ValueError,TypeError):fail(user,stage,'remote response was not valid JSON; contents suppressed')
    if not isinstance(value,dict):fail(user,stage,'remote response was not a JSON object; contents suppressed')
    return value


def verify(user,key,known_hosts):
    try:transport=options(key,known_hosts)
    except (OSError,ValueError):fail(user,'local-ssh-files','selected private key or pinned known_hosts missing/unsafe; require external regular user-owned files with mode 0600')
    prefix=['ssh','-T',*transport,user+'@'+HOST]
    print('CHECK '+user+' stage=capabilities/authentication',flush=True)
    stage='capabilities/authentication'
    capabilities=json_status(request(prefix,'nt-capabilities',user,stage),user,stage)
    if capabilities!={'identity':user,'artifact_deployment':True,'configuration_management':user==LOCAL_USER,'shell':False}:
        fail(user,stage,'remote role capabilities do not match the approved identity; contents suppressed')
    stage='status/boot-enablement'
    status=json_status(request(prefix,'nt-status',user,stage),user,stage)
    if status.get('UnitFileState')!='enabled':fail(user,stage,'North Trade boot enablement was not reported as enabled')
    denied=DENIED+(['nt-config cleanup','nt-deploy '+'a'*32+' '+'b'*32] if user==CI_USER else [])
    for number,operation in enumerate(denied,1):
        request(prefix,operation,user,'forbidden-operation-'+str(number)+'/'+operation.split()[0],expected=126)
    print('PASS '+user+': fixed operations authorized, forbidden operations denied, boot enabled; no app/config update.')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--ci-key',required=True);parser.add_argument('--local-key',required=True);parser.add_argument('--known-hosts',required=True)
    args=parser.parse_args();verify(CI_USER,args.ci_key,args.known_hosts);verify(LOCAL_USER,args.local_key,args.known_hosts)


if __name__=='__main__':
    try:main()
    except VerificationError as error:
        print('FAIL verification: '+str(error)+'. Keep administrative recovery access.',file=sys.stderr);sys.exit(1)
    except KeyboardInterrupt:
        print('FAIL verification: interrupted locally. Keep administrative recovery access.',file=sys.stderr);sys.exit(1)
    except Exception:
        print('FAIL verification: unexpected local verifier error; private output suppressed. Keep administrative recovery access.',file=sys.stderr);sys.exit(1)
