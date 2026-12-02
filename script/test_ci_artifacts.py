"""Mocked GitHub API/download tests. No authentication or network access."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import resolve_staging_artifacts as resolver
SHA='a'*40


def run():
    return {'id':42,'workflow_id':7,'run_number':2,'run_attempt':1,'repository':{'id':9,'full_name':resolver.REPOSITORY},
        'head_repository':{'full_name':resolver.REPOSITORY},'head_branch':'main','head_sha':SHA,'event':'push',
        'status':'completed','conclusion':'success','path':'.github/workflows/ci.yml'}


def archives():
    jar=io.BytesIO()
    with zipfile.ZipFile(jar,'w') as archive:
        archive.writestr('META-INF/MANIFEST.MF','Main-Class: org.springframework.boot.loader.launch.JarLauncher\nStart-Class: nz.webshop.WebshopApplication\n')
        archive.writestr('BOOT-INF/classes/nz/webshop/health/HealthController.class',b'synthetic fixture')
    payload=io.BytesIO()
    with tarfile.open(fileobj=payload,mode='w:gz') as archive:
        content=b'<html>synthetic</html>';entry=tarfile.TarInfo('./index.html');entry.size=len(content);archive.addfile(entry,io.BytesIO(content))
    result={}
    for kind,name,data in [('backend','app.jar',jar.getvalue()),('frontend','frontend.tar.gz',payload.getvalue())]:
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w') as archive:
            archive.writestr(name,data);archive.writestr('SHA256SUMS',hashlib.sha256(data).hexdigest()+'  '+name+'\n')
        result[kind]=buffer.getvalue()
    return result


class FakeAPI:
    def __init__(self):
        self.run=run();self.payloads=archives();self.downloads=[]
        self.artifacts=[{'id':i,'name':kind+'-'+SHA,'expired':False,'digest':'sha256:'+hashlib.sha256(self.payloads[kind]).hexdigest(),
            'workflow_run':{'id':42,'head_sha':SHA,'head_branch':'main','repository_id':9,'head_repository_id':9}}
            for i,kind in enumerate(('backend','frontend'),1)]
    def json(self,path):
        if path.endswith('workflows/ci.yml'):return {'id':7}
        if '/artifacts?' in path:return {'artifacts':copy.deepcopy(self.artifacts)}
        if '/runs?' in path:return {'workflow_runs':[copy.deepcopy(self.run)]}
        return copy.deepcopy(self.run)
    def download(self,identifier,destination):
        self.downloads.append(identifier);destination.write_bytes(self.payloads['backend' if identifier==1 else 'frontend'])


class ArtifactTests(unittest.TestCase):
    def test_explicit_and_latest_successful_run(self):
        api=FakeAPI()
        self.assertEqual(resolver.select_run(api,42)['id'],42)
        self.assertEqual(resolver.select_run(api)['id'],42)

    def test_untrusted_or_failed_runs_refused(self):
        for field,value in [('conclusion','failure'),('status','in_progress'),('head_branch','feature'),('event','pull_request'),('workflow_id',8),('path','.github/workflows/other.yml')]:
            api=FakeAPI();api.run[field]=value
            with self.subTest(field=field),self.assertRaises(resolver.ArtifactError):resolver.select_run(api,42)
        api=FakeAPI();api.run['head_repository']['full_name']='fork/north-webshop'
        with self.assertRaises(resolver.ArtifactError):resolver.select_run(api,42)

    def test_expired_missing_and_mismatched_artifacts_refused(self):
        for change in ('expired','missing','sha','repository','duplicate'):
            api=FakeAPI()
            if change=='expired':api.artifacts[0]['expired']=True
            if change=='missing':api.artifacts.pop()
            if change=='sha':api.artifacts[0]['workflow_run']['head_sha']='b'*40
            if change=='repository':api.artifacts[0]['workflow_run']['head_repository_id']=10
            if change=='duplicate':api.artifacts.append(api.artifacts[0])
            with self.subTest(change=change),self.assertRaises(resolver.ArtifactError):resolver.select_artifacts(api,api.run)

    def test_real_internal_validators_and_manifest(self):
        api=FakeAPI()
        with tempfile.TemporaryDirectory() as temporary,contextlib.redirect_stdout(io.StringIO()):
            output=Path(temporary)/'bundle';manifest=resolver.resolve(api,42,output)
            self.assertEqual(manifest,json.loads((output/'deployment-manifest.json').read_text()))
            self.assertEqual(set(manifest['artifacts']),{'backend','frontend'})
            self.assertEqual(resolver.resolve(api,42,output),manifest)
            self.assertEqual(len(list(output.glob('*.zip'))),2)

    def test_digest_mismatch_and_internal_checksum_corruption_leave_no_bundle(self):
        for api_digest in (True,False):
            api=FakeAPI()
            if api_digest:api.artifacts[0]['digest']='sha256:'+'0'*64
            else:
                broken=io.BytesIO(api.payloads['backend'])
                replacement=io.BytesIO()
                with zipfile.ZipFile(broken) as old,zipfile.ZipFile(replacement,'w') as archive:
                    archive.writestr('app.jar',old.read('app.jar'));archive.writestr('SHA256SUMS','0'*64+'  app.jar\n')
                api.payloads['backend']=replacement.getvalue();api.artifacts[0]['digest']=None
            with tempfile.TemporaryDirectory() as temporary,contextlib.redirect_stdout(io.StringIO()):
                output=Path(temporary)/'bundle'
                with self.assertRaises(resolver.ArtifactError):resolver.resolve(api,42,output)
                self.assertFalse(output.exists())

    def test_authorization_not_forwarded_to_artifact_storage(self):
        from urllib.error import HTTPError
        from email.message import Message
        headers=Message();headers['Location']='https://storage.example.invalid/signed-private-url'
        artifact=io.BytesIO(b'synthetic')
        first=unittest.mock.Mock();first.open.side_effect=HTTPError('https://api.github.com',302,'redirect',headers,None)
        second=unittest.mock.Mock();second.open.return_value=artifact
        with tempfile.TemporaryDirectory() as temporary,patch.object(resolver,'build_opener',side_effect=[first,second]):
            resolver.GitHub('synthetic-private-token').download(1,Path(temporary)/'archive')
        request=second.open.call_args.args[0]
        self.assertFalse(request.has_header('Authorization'))


if __name__=='__main__':unittest.main()
