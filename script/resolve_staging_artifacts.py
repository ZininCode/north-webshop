"""Read-only GitHub CI selection/download. Never rebuilds, deploys or prints credentials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPOSITORY='ZininCode/north-webshop'
PREFIX='/repos/'+REPOSITORY+'/actions/'
LIMIT=512*1024*1024


class ArtifactError(Exception): pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None


class HttpsRedirect(HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,msg,headers,newurl):
        if urlsplit(newurl).scheme!='https': raise ArtifactError('Non-HTTPS artifact redirect refused.')
        return super().redirect_request(request,fp,code,msg,headers,newurl)


def token():
    value=os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not value and shutil.which('gh'):
        result=subprocess.run(['gh','auth','token','--hostname','github.com'],capture_output=True,text=True,timeout=10)
        if result.returncode==0: value=result.stdout.strip()
    if not value: raise ArtifactError('GitHub read authentication required: GH_TOKEN/GITHUB_TOKEN or existing gh authentication. No value requested or printed.')
    return value


class GitHub:
    def __init__(self,credential): self.credential=credential

    def request(self,path):
        # Never accept a repository/API URL supplied by artifact metadata.
        if not path.startswith(PREFIX): raise ArtifactError('Unexpected API resource.')
        return Request('https://api.github.com'+path,headers={'Accept':'application/vnd.github+json',
            'Authorization':'Bearer '+self.credential,'X-GitHub-Api-Version':'2026-03-10'})

    def json(self,path):
        try:
            with build_opener(NoRedirect()).open(self.request(path),timeout=30) as response:
                return json.loads(response.read(4*1024*1024))
        except HTTPError as error: raise ArtifactError('GitHub API HTTP '+str(error.code)+'; check Actions read permission/run availability.') from None
        except (URLError,TimeoutError): raise ArtifactError('GitHub API network/timeout failure; private details suppressed.') from None

    def download(self,identifier,destination):
        request=self.request(PREFIX+f'artifacts/{identifier}/zip')
        try:
            try: response=build_opener(NoRedirect()).open(request,timeout=30)
            except HTTPError as redirect:
                if redirect.code!=302: raise
                url=redirect.headers['Location']
                if urlsplit(url).scheme!='https': raise ArtifactError('Non-HTTPS artifact download refused.')
                # New request/opener: NEVER forward the GitHub bearer token to storage hosts.
                response=build_opener(HttpsRedirect()).open(Request(url),timeout=30)
            with response, destination.open('xb') as output:
                size=0
                while chunk:=response.read(1024*1024):
                    size+=len(chunk)
                    if size>LIMIT: raise ArtifactError('Artifact download exceeds size limit.')
                    output.write(chunk)
        except HTTPError as error: raise ArtifactError('Artifact download HTTP '+str(error.code)+'; artifact may have expired.') from None
        except (URLError,TimeoutError): raise ArtifactError('Artifact download network/timeout failure; signed URL suppressed.') from None


def valid_run(run,workflow_id):
    return (run.get('workflow_id')==workflow_id and run.get('repository',{}).get('full_name')==REPOSITORY
        and (run.get('head_repository') or {}).get('full_name')==REPOSITORY and run.get('head_branch')=='main'
        and run.get('event') in ('push','workflow_dispatch') and run.get('status')=='completed'
        and run.get('conclusion')=='success' and re.fullmatch('[0-9a-f]{40}',run.get('head_sha',''))
        and run.get('path','').split('@')[0]=='.github/workflows/ci.yml')


def select_run(api,run_id=None):
    workflow=api.json(PREFIX+'workflows/ci.yml')
    if run_id:
        run=api.json(PREFIX+'runs/'+str(run_id))
    else:
        run=None
        # API lists newest runs first. Do not select by completion time: rerunning an old
        # commit must not displace a newer successful run. No fallback on missing artifacts.
        for page in range(1,11):
            rows=api.json(PREFIX+f'workflows/ci.yml/runs?branch=main&status=success&per_page=100&page={page}')['workflow_runs']
            candidates=[r for r in rows if valid_run(r,workflow['id'])]
            if candidates: run=max(candidates,key=lambda r:r['run_number']);break
            if len(rows)<100: break
        if run is None: raise ArtifactError('No successful trusted main CI run found.')
        # Refresh the chosen run, then use that fixed ID for both artifact downloads.
        run=api.json(PREFIX+'runs/'+str(run['id']))
    if not valid_run(run,workflow['id']) or (run_id and run['id']!=run_id):
        raise ArtifactError('Run must be successful completed ci.yml from this repository/main, triggered by push or workflow_dispatch; PR/fork runs refused.')
    return run


def select_artifacts(api,run):
    entries=[]
    for page in range(1,101):
        rows=api.json(PREFIX+f'runs/{run["id"]}/artifacts?per_page=100&page={page}')['artifacts']
        entries+=rows
        if len(rows)<100: break
    selected={}
    for kind in ('backend','frontend'):
        matches=[a for a in entries if a['name']==kind+'-'+run['head_sha']]
        if len(matches)!=1 or matches[0].get('expired'):
            raise ArtifactError(kind+' artifact missing, duplicated or expired; no rebuild/fallback attempted.')
        artifact=matches[0];origin=artifact.get('workflow_run',{})
        if (origin.get('id')!=run['id'] or origin.get('head_sha')!=run['head_sha'] or origin.get('head_branch')!='main'
            or origin.get('repository_id')!=run['repository']['id'] or origin.get('head_repository_id')!=run['repository']['id']):
            raise ArtifactError(kind+' artifact provenance differs from the selected repository/run/commit.')
        selected[kind]=artifact
    return selected


def verify_payload(kind,path,commit,run_id):
    directory=Path(__file__).resolve().parent
    result=subprocess.run(['bash',str(directory/f'deploy-staging-{kind}.sh'),'--check-only','--commit',commit,
        '--ci-run-id',str(run_id),str(path)],capture_output=True,text=True,timeout=60)
    if result.returncode: raise ArtifactError(kind+' internal artifact validation failed; no deployment attempted.')
    # Read the already validated manifest; capture payload provenance independently of ZIP name.
    import zipfile
    with zipfile.ZipFile(path) as archive:
        return archive.read('SHA256SUMS').decode('ascii').split()[0]


def resolve(api,run_id,output):
    run=select_run(api,run_id);selected=select_artifacts(api,run)
    target=output or Path('artifacts')/f'ci-{run["id"]}-attempt-{run["run_attempt"]}'
    target=target.absolute();target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.northtrade-artifacts-',dir=target.parent) as temporary:
        work=Path(temporary);records={}
        for kind,artifact in selected.items():
            name=kind+'-'+run['head_sha']+'.zip';path=work/name
            api.download(artifact['id'],path)
            with path.open('rb') as stream: archive_sha=hashlib.file_digest(stream,'sha256').hexdigest()
            digest=artifact.get('digest')
            if digest is not None and digest!='sha256:'+archive_sha:
                raise ArtifactError(kind+' GitHub archive digest mismatch.')
            payload_sha=verify_payload(kind,path,run['head_sha'],run['id'])
            records[kind]={'artifact_id':artifact['id'],'file':name,'archive_sha256':archive_sha,
                'github_digest':digest,'payload_sha256':payload_sha}
        # Guard a rerun/conclusion change while downloading.
        refreshed=select_run(api,run['id'])
        if refreshed['run_attempt']!=run['run_attempt']: raise ArtifactError('CI run attempt changed during retrieval; retry selection.')
        manifest={'repository':REPOSITORY,'workflow':'.github/workflows/ci.yml','ci_run_id':run['id'],
            'run_attempt':run['run_attempt'],'commit':run['head_sha'],'artifacts':records}
        (work/'deployment-manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
        if target.exists() or target.is_symlink():
            if target.is_symlink() or not target.is_dir() or (target/'deployment-manifest.json').is_symlink() or json.loads((target/'deployment-manifest.json').read_text())!=manifest:
                raise ArtifactError('Output exists with different provenance; choose another output directory.')
            for record in records.values():
                if (target/record['file']).is_symlink():raise ArtifactError('Existing artifact cache contains a symlink.')
                with (target/record['file']).open('rb') as stream:
                    if hashlib.file_digest(stream,'sha256').hexdigest()!=record['archive_sha256']:
                        raise ArtifactError('Existing artifact cache is corrupted; choose another output directory.')
        else:
            os.rename(work,target)
            # TemporaryDirectory cleanup tolerates the renamed-away directory.
    print(f'PASS: CI run={run["id"]} attempt={run["run_attempt"]} commit={run["head_sha"]}')
    print('Verified artifact directory: '+str(target))
    if any(a.get('digest') is None for a in selected.values()):
        print('NOTE: GitHub archive digest unavailable for an artifact; internal SHA-256 and API provenance verified.')
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ci-run-id',type=int);parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    if args.ci_run_id is not None and args.ci_run_id<=0: raise ArtifactError('CI run ID must be positive.')
    resolve(GitHub(token()),args.ci_run_id,args.output_dir)


if __name__=='__main__':
    try:main()
    except ArtifactError as error: print('FAIL: '+str(error),file=sys.stderr);sys.exit(1)
    except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired):
        print('FAIL: artifact metadata, storage or validation unavailable/invalid; private details suppressed.',file=sys.stderr);sys.exit(1)
