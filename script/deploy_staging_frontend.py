"""North Trade static deployment: artifact -> S3 -> CloudFront, without deletion."""
import argparse
import fnmatch
import hashlib
import io
import json
import mimetypes
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

BUCKET = 'northtrade-staging-frontend'
REGION = 'eu-north-1'
DISTRIBUTION = 'E3B0X342PJH2DX'
PUBLIC = 'https://trade.northgenetics.org'
KNOWN_COMMIT = '2b6783b5761420cd810bc0103a3209fc15ada3f8'
KNOWN_PAYLOAD = 'd3580e2a3560a0d27ba7d85617f04b61cb29216f4bb1157075a4fdc876e4de7e'


class DeploymentError(Exception):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare_artifact(artifact, destination, expected=None):
    with zipfile.ZipFile(artifact) as archive:
        names = archive.namelist()
        if len(names) != 2 or set(names) != {'frontend.tar.gz', 'SHA256SUMS'}:
            raise DeploymentError('Artifact must contain frontend.tar.gz and SHA256SUMS only.')
        if archive.getinfo('SHA256SUMS').file_size > 4096 or archive.getinfo('frontend.tar.gz').file_size > 256*1024*1024:
            raise DeploymentError('Artifact exceeds extraction limits.')
        match = re.fullmatch(r'([0-9a-f]{64}) [ *]frontend\.tar\.gz\n?', archive.read('SHA256SUMS').decode('ascii'))
        if not match:
            raise DeploymentError('Invalid internal SHA-256 manifest.')
        payload = archive.read('frontend.tar.gz')
        digest = sha(payload)
        if digest != match[1] or (expected and digest != expected):
            raise DeploymentError('Frontend payload SHA-256 mismatch; nothing uploaded.')
    files = []
    with tarfile.open(fileobj=io.BytesIO(payload), mode='r:gz') as archive:
        members = archive.getmembers()
        if sum(m.size for m in members) > 512*1024*1024:
            raise DeploymentError('Expanded static artifact exceeds extraction limit.')
        seen = set()
        for member in members:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or '\\' in member.name or any(ord(c)<32 for c in member.name):
                raise DeploymentError('Unsafe static archive path.')
            if member.isdir():
                continue
            if not member.isfile() or not path.parts or str(path) in seen:
                raise DeploymentError('Static archive must contain unique regular files; links are not allowed.')
            seen.add(str(path))
            # Never publish local/runtime metadata even if accidentally included in an artifact.
            if any(part.startswith('.') for part in path.parts) or path.name in {'SHA256SUMS','frontend.tar.gz'}:
                raise DeploymentError('Unexpected private or packaging metadata in static payload.')
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, target.open('xb') as output:
                shutil.copyfileobj(source, output)
            files.append(str(path))
    if 'index.html' not in files:
        raise DeploymentError('Static payload has no root index.html.')
    return digest, sorted(files)


def cache_control(key):
    if key == 'index.html':
        return 'no-cache'
    # Vite outputs 8-character base64url hashes, which can include '-' and '_'.
    if re.fullmatch(r'assets/[^/]+-[A-Za-z0-9_-]{8}\.[A-Za-z0-9]+', key):
        return 'public,max-age=31536000,immutable'
    return 'public,max-age=300'


def aws(*arguments, timeout=90):
    environment = dict(os.environ, AWS_PAGER='', AWS_CLI_AUTO_PROMPT='off')
    environment.setdefault('AWS_MAX_ATTEMPTS','3')
    command = ['aws', '--region', REGION, '--no-cli-pager', '--cli-connect-timeout','5',
               '--cli-read-timeout','20', *arguments]
    try:
        result = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise DeploymentError(f'AWS {arguments[0]} {arguments[1]} timed out.') from None
    if result.returncode:
        match = re.search(r'An error occurred \(([A-Za-z0-9_.-]+)\)', result.stderr)
        reason = match[1] if match else ('credentials unavailable' if 'credentials' in result.stderr.lower()
                 else 'endpoint unavailable' if 'endpoint URL' in result.stderr else 'CLI operation failed')
        raise DeploymentError(f'AWS {arguments[0]} {arguments[1]}: {reason} (exit {result.returncode}); private CLI details suppressed.')
    return result.stdout


def behavior_for(config, key):
    for behavior in config.get('CacheBehaviors',{}).get('Items',[]):
        if fnmatch.fnmatchcase('/'+key, '/'+behavior['PathPattern'].lstrip('/')):
            return behavior
    return config['DefaultCacheBehavior']


def check_cache(config, files, get_policy, get_headers):
    if not config.get('Enabled') or PUBLIC.removeprefix('https://') not in config.get('Aliases',{}).get('Items',[]):
        raise DeploymentError('Distribution is disabled or lacks the intended public alias.')
    origins = {o['Id']:o for o in config['Origins']['Items']}
    policies, headers = {}, {}
    caching_disabled = False
    html_minimum = False
    # Check each actual static path and root; do not touch API/OAuth behaviors.
    for key in ['', *files]:
        behavior = behavior_for(config,key)
        origin = origins[behavior['TargetOriginId']]
        if not origin['DomainName'].startswith(BUCKET+'.s3') or origin.get('OriginPath',''):
            raise DeploymentError('Frontend path /'+key+' does not map to the intended S3 bucket root.')
        policy_id = behavior.get('CachePolicyId')
        if policy_id:
            if policy_id not in policies:
                policies[policy_id] = get_policy(policy_id)
            policy = policies[policy_id]
        else:
            policy = behavior  # Legacy TTL fields are supported too.
        permitted_min = 1 if key in ('','index.html') else (31536000 if 'immutable' in cache_control(key) else 300)
        if policy.get('MinTTL',0) > permitted_min:
            raise DeploymentError('CloudFront MinTTL overrides intended caching for /'+key+'; index/root allow MinTTL up to 1 second. No AWS settings changed.')
        html_minimum = html_minimum or (key in ('','index.html') and policy.get('MinTTL',0) == 1)
        caching_disabled = caching_disabled or policy.get('MaxTTL',31536000) == 0
        header_id = behavior.get('ResponseHeadersPolicyId')
        if header_id:
            if header_id not in headers:
                headers[header_id] = get_headers(header_id)
            if any(h['Header'].lower() == 'cache-control' for h in headers[header_id].get('RemoveHeadersConfig',{}).get('Items',[])):
                raise DeploymentError('Frontend response-headers policy removes Cache-Control; review it before publishing.')
            for header in headers[header_id].get('CustomHeadersConfig',{}).get('Items',[]):
                if header['Header'].lower() == 'cache-control' and header.get('Override'):
                    raise DeploymentError('Frontend response-headers policy overrides Cache-Control; review it before publishing.')
    if html_minimum:
        print('NOTE: CloudFront enforces a 1-second HTML minimum despite no-cache; full invalidation follows publication.',flush=True)
    if caching_disabled:
        print('NOTE: A frontend behavior disables CloudFront edge caching; browser Cache-Control still applies.',flush=True)
    print('Frontend routing/cache policies: PASS (HTML minimum TTL <=1s; origin Cache-Control preserved).',flush=True)


def preflight(files):
    aws('sts','get-caller-identity','--query','Account','--output','text')
    bucket = json.loads(aws('s3api','head-bucket','--bucket',BUCKET,'--output','json') or '{}')
    if bucket.get('BucketRegion',REGION) != REGION:
        raise DeploymentError('Bucket region differs from eu-north-1.')
    config = json.loads(aws('cloudfront','get-distribution-config','--id',DISTRIBUTION,'--output','json'))['DistributionConfig']
    check_cache(config,files,
        lambda identifier: json.loads(aws('cloudfront','get-cache-policy','--id',identifier,'--output','json'))['CachePolicy']['CachePolicyConfig'],
        lambda identifier: json.loads(aws('cloudfront','get-response-headers-policy','--id',identifier,'--output','json'))['ResponseHeadersPolicy']['ResponseHeadersPolicyConfig'])
    print('AWS authentication/read access: PASS. PutObject/CreateInvalidation authorization is established only when those operations run.',flush=True)


def verify_public(root, files):
    # Verify exact CI bytes and Cache-Control, rather than accepting an S3/SPA error page with HTTP 200.
    checks = [('', 'index.html'), *[(key,key) for key in files if key != 'index.html']]
    for path, key in checks:
        from urllib.parse import quote
        body, headers = root.parent/'response-body', root.parent/'response-headers'
        passed = False
        reason = 'not_checked'
        for attempt in range(1,7):
            try:
                result = subprocess.run(['curl','--silent','--show-error','--fail','--connect-timeout','3','--max-time','15',
                    '--max-filesize','67108864','--output',str(body),'--dump-header',str(headers),'--write-out','%{http_code}', PUBLIC+'/'+quote(path,safe='/')],
                    capture_output=True, text=True, timeout=20)
                code = result.stdout if re.fullmatch('[0-9]{3}',result.stdout) else 'unknown'
                reason = f'HTTP={code} curl_exit={result.returncode}'
                if result.returncode == 0:
                    if sha(body.read_bytes()) != sha((root/key).read_bytes()):
                        reason = 'CI_content_checksum_mismatch'
                    else:
                        values = [line.partition(':')[2].strip().lower() for line in headers.read_text().splitlines() if line.lower().startswith('cache-control:')]
                        desired = cache_control(key).split(',')
                        if values and all(item in values[-1].replace(' ','').split(',') for item in desired):
                            passed = True
                            break
                        reason = 'cache_control_mismatch'
            except subprocess.TimeoutExpired:
                reason = 'request_timeout'
            if attempt < 6:
                time.sleep(2)
        if not passed:
            raise DeploymentError('Public verification failed for /'+path+': '+reason+' after 6 attempts; deployment retained, no automatic deletion/rollback.')
    print(f'Public frontend: PASS ({len(checks)} exact-content/cache-header checks).',flush=True)


def main():
    import staging_pipeline_client as pipeline
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact',type=Path)
    parser.add_argument('--ci-run-id',required=True)
    parser.add_argument('--commit',help='Inferred from frontend-<full-sha>.zip when omitted')
    parser.add_argument('--sha256',help='Optional independently trusted frontend.tar.gz SHA-256')
    parser.add_argument('--yes',action='store_true',help='Authorize publishing without confirmation')
    parser.add_argument('--check-only',action='store_true',help='Local artifact validation only; no AWS or network calls')
    parser.add_argument('--operation-id');parser.add_argument('--ssh-target',default='northtrade-config@vmi3456682.contaboserver.net');parser.add_argument('--ssh-key');parser.add_argument('--known-hosts')
    parser.add_argument('--preflight-only',action='store_true',help='Artifact and read-only AWS/cache checks; never upload or invalidate')
    args = parser.parse_args()
    name = re.fullmatch(r'frontend-([0-9a-f]{40})\.zip',args.artifact.name)
    commit = args.commit or (name[1] if name else '')
    if not re.fullmatch('[0-9a-f]{40}',commit) or (name and name[1] != commit) or not re.fullmatch('[0-9]+',args.ci_run_id):
        raise DeploymentError('Supply matching full commit SHA and numeric CI run ID.')
    if args.sha256 and not re.fullmatch('[0-9a-f]{64}',args.sha256):
        raise DeploymentError('Invalid independently supplied SHA-256.')
    expected = args.sha256 or (KNOWN_PAYLOAD if commit == KNOWN_COMMIT else None)
    with tempfile.TemporaryDirectory(prefix='northtrade-frontend-') as temporary:
        root = Path(temporary)/'static';root.mkdir()
        digest, files = prepare_artifact(args.artifact,root,expected)
        print(f'Target: s3://{BUCKET}/ ({REGION}) -> {DISTRIBUTION} -> {PUBLIC}\nCommit: {commit}\nCI run: {args.ci_run_id}\nPayload SHA-256: {digest}\nStatic files: {len(files)}',flush=True)
        if args.check_only:
            print('Local artifact verification PASS. No AWS calls or deployment.');return 0
        if not args.preflight_only and not args.yes:
            if not sys.stdin.isatty() or input('Publish this frontend? [y/N] ').strip().lower() not in ('y','yes'):
                raise DeploymentError('Deployment not authorized; use --yes for noninteractive CD.')
        for command in ('aws','curl'):
            if not shutil.which(command):
                raise DeploymentError('Required command unavailable: '+command)
        print('STAGE AWS/cache preflight',flush=True)
        preflight(files)
        if args.preflight_only:
            print('Read-only preflight complete. No upload or invalidation.');return 0
        if not args.operation_id:raise DeploymentError('Frontend publishing requires a unified staging operation; use script/deploy-staging.sh')
        client=pipeline.Client(args.ssh_target,args.ssh_key,args.known_hosts,args.operation_id)
        state=client.require()
        if str(state['candidate']['ci_run_id'])!=args.ci_run_id or state['candidate']['commit']!=commit or state['candidate']['artifacts']['frontend']['payload_sha256']!=digest:raise DeploymentError('Frontend does not match the reserved candidate')
        client.stage('frontend-running')
        for key in [*[key for key in files if key != 'index.html'],'index.html']:
            print('STAGE upload '+key,flush=True)
            content_type = mimetypes.guess_type(key)[0] or 'application/octet-stream'
            if key.endswith('.js'): content_type='application/javascript'
            aws('s3','cp',str(root/key),'s3://'+BUCKET+'/'+key,'--only-show-errors',
                '--cache-control',cache_control(key),'--content-type',content_type,
                '--metadata','commit='+commit+',ci-run-id='+args.ci_run_id)
        print('STAGE invalidate CloudFront /*',flush=True)
        invalidation = aws('cloudfront','create-invalidation','--distribution-id',DISTRIBUTION,'--paths','/*','--query','Invalidation.Id','--output','text').strip()
        if not re.fullmatch('[A-Za-z0-9_-]+',invalidation):
            raise DeploymentError('Unexpected invalidation ID; uploads retained. Inspect CloudFront before retry.')
        print('Invalidation: '+invalidation+'; waiting for completion.',flush=True)
        aws('cloudfront','wait','invalidation-completed','--distribution-id',DISTRIBUTION,'--id',invalidation,timeout=660)
        print('STAGE public verification',flush=True)
        verify_public(root,files)
        client.stage('frontend-done')
        print(f'SUCCESS frontend commit={commit} ci_run_id={args.ci_run_id} invalidation={invalidation}',flush=True)
    return 0


if __name__ == '__main__':
    import staging_pipeline_client as pipeline
    try:
        sys.exit(main())
    except (DeploymentError,pipeline.PipelineError) as error:
        print('FAIL: '+str(error),file=sys.stderr);sys.exit(1)
    except (OSError,ValueError,KeyError,zipfile.BadZipFile,tarfile.TarError,subprocess.TimeoutExpired):
        print('FAIL: artifact, tool output or network operation unavailable/invalid; private details suppressed. No automatic rollback or deletion.',file=sys.stderr)
        sys.exit(1)
