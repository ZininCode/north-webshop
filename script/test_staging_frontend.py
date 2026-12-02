"""Offline deployment tests. AWS and public checks are mocked; no real uploads."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('frontend_deploy',ROOT/'script/deploy_staging_frontend.py')
deploy=importlib.util.module_from_spec(spec);spec.loader.exec_module(deploy)


def fixture(path, unsafe=False, corrupt=False):
    payload=io.BytesIO()
    with tarfile.open(fileobj=payload,mode='w:gz') as archive:
        for name,data in [('index.html',b'<html>synthetic</html>'),('assets/index-Xq8a8-t-.js',b'synthetic javascript'),('assets/product-photos/wide-leg-trousers.png',b'synthetic image')]:
            info=tarfile.TarInfo('../escape' if unsafe and name=='index.html' else './'+name)
            info.size=len(data);archive.addfile(info,io.BytesIO(data))
    data=payload.getvalue()
    with zipfile.ZipFile(path,'w') as archive:
        archive.writestr('frontend.tar.gz',data)
        archive.writestr('SHA256SUMS',('0'*64 if corrupt else hashlib.sha256(data).hexdigest())+'  frontend.tar.gz\n')


def config():
    return {'Enabled':True,'Aliases':{'Items':['trade.northgenetics.org']},
            'Origins':{'Items':[{'Id':'static','DomainName':'northtrade-staging-frontend.s3.eu-north-1.amazonaws.com','OriginPath':''}]},
            'DefaultCacheBehavior':{'TargetOriginId':'static','CachePolicyId':'static-policy'}}


class FrontendTests(unittest.TestCase):
    def test_artifact_extracts_only_verified_static_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);artifact=base/'ci.zip';fixture(artifact)
            target=base/'static';target.mkdir()
            digest,files=deploy.prepare_artifact(artifact,target)
            self.assertEqual(len(files),3)
            self.assertTrue((target/'index.html').is_file())
            self.assertFalse((target/'SHA256SUMS').exists())
            self.assertEqual(len(digest),64)

    def test_bad_checksum_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);artifact=base/'ci.zip';fixture(artifact,corrupt=True)
            target=base/'static';target.mkdir()
            with self.assertRaisesRegex(deploy.DeploymentError,'SHA-256 mismatch'):
                deploy.prepare_artifact(artifact,target)
            self.assertEqual(list(target.iterdir()),[])

    def test_archive_cannot_escape_temporary_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);artifact=base/'ci.zip';fixture(artifact,unsafe=True)
            target=base/'static';target.mkdir()
            with self.assertRaisesRegex(deploy.DeploymentError,'Unsafe'):
                deploy.prepare_artifact(artifact,target)
            self.assertFalse((base/'escape').exists())

    def test_cache_classification_handles_vite_hash_and_unhashed_product_name(self):
        self.assertEqual(deploy.cache_control('index.html'),'no-cache')
        self.assertIn('immutable',deploy.cache_control('assets/index-Xq8a8-t-.js'))
        self.assertIn('immutable',deploy.cache_control('assets/index-ZD-6TRVN.css'))
        self.assertEqual(deploy.cache_control('assets/product-photos/wide-leg-trousers.png'),'public,max-age=300')
        self.assertEqual(deploy.cache_control('assets/shop-emblem.png'),'public,max-age=300')

    def test_cloudfront_html_minimum_ttl_above_one_second_is_rejected(self):
        with self.assertRaisesRegex(deploy.DeploymentError,'MinTTL'):
            deploy.check_cache(config(),['index.html'],lambda _: {'MinTTL':2,'MaxTTL':31536000},lambda _: {})

    def test_caching_optimized_one_second_minimum_is_accepted(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            deploy.check_cache(config(),['index.html','assets/index-Xq8a8-t-.js'],
                lambda _: {'Name':'Managed-CachingOptimized','MinTTL':1,'MaxTTL':31536000},lambda _: {})
        self.assertIn('1-second HTML minimum',output.getvalue())
        self.assertIn('PASS',output.getvalue())
        self.assertEqual(deploy.cache_control('index.html'),'no-cache')

    def test_legacy_cache_settings_are_supported(self):
        settings=config();settings['DefaultCacheBehavior'].pop('CachePolicyId')
        settings['DefaultCacheBehavior'].update(MinTTL=0,MaxTTL=31536000)
        with contextlib.redirect_stdout(io.StringIO()):
            deploy.check_cache(settings,['index.html'],lambda _: self.fail('unexpected lookup'),lambda _: {})

    def test_other_origin_is_rejected(self):
        settings=config();settings['Origins']['Items'][0]['DomainName']='another.s3.amazonaws.com'
        with self.assertRaisesRegex(deploy.DeploymentError,'intended S3'):
            deploy.check_cache(settings,['index.html'],lambda _: {},lambda _: {})

    def test_response_cache_control_override_is_rejected(self):
        settings=config();settings['DefaultCacheBehavior']['ResponseHeadersPolicyId']='headers'
        with self.assertRaisesRegex(deploy.DeploymentError,'overrides Cache-Control'):
            deploy.check_cache(settings,['index.html'],lambda _: {'MinTTL':0},lambda _: {'CustomHeadersConfig':{'Items':[{'Header':'Cache-Control','Override':True}]}})

    def test_aws_error_reports_operation_and_code_without_private_details(self):
        from types import SimpleNamespace
        result=SimpleNamespace(returncode=254,stdout='',stderr='An error occurred (AccessDenied) when calling PutObject: secret-example')
        with patch.object(deploy.subprocess,'run',return_value=result):
            with self.assertRaises(deploy.DeploymentError) as error:
                deploy.aws('s3','cp','fixture','s3://target')
        self.assertIn('AccessDenied',str(error.exception))
        self.assertNotIn('secret-example',str(error.exception))

    def run_deployment(self, fail_upload=False, preflight_only=False):
        with tempfile.TemporaryDirectory() as temporary:
            artifact=Path(temporary)/('frontend-'+'a'*40+'.zip');fixture(artifact)
            events=[]
            def aws(*args,**kwargs):
                events.append(args)
                if args[:2]==('s3','cp') and fail_upload:
                    raise deploy.DeploymentError('synthetic upload failed')
                if args[:2]==('cloudfront','create-invalidation'): return 'I123\n'
                return ''
            options=['deployment',str(artifact),'--ci-run-id','123','--yes','--operation-id','a'*32]
            from types import SimpleNamespace
            with zipfile.ZipFile(artifact) as archive:payload_digest=archive.read('SHA256SUMS').decode().split()[0]
            client=SimpleNamespace(require=lambda:{'candidate':{'commit':'a'*40,'ci_run_id':123,'artifacts':{'frontend':{'payload_sha256':payload_digest}}}},stage=lambda value:None)
            if preflight_only: options.append('--preflight-only')
            with patch('staging_pipeline_client.Client',return_value=client),patch('sys.argv',options),patch.object(deploy,'preflight',side_effect=lambda _:events.append(('preflight',))),patch.object(deploy,'aws',side_effect=aws),patch.object(deploy,'verify_public',side_effect=lambda *_:events.append(('verify',))),patch.object(deploy.shutil,'which',return_value='/synthetic/tool'),contextlib.redirect_stdout(io.StringIO()):
                if fail_upload:
                    with self.assertRaises(deploy.DeploymentError): deploy.main()
                else: self.assertEqual(deploy.main(),0)
            return events

    def test_assets_before_index_then_invalidation_wait_and_verification(self):
        events=self.run_deployment()
        uploads=[e for e in events if e[:2]==('s3','cp')]
        self.assertTrue(uploads[-1][3].endswith('/index.html'))
        self.assertTrue(all(not e[3].endswith('/index.html') for e in uploads[:-1]))
        self.assertEqual(events[0],('preflight',))
        self.assertEqual(events[-1],('verify',))
        self.assertEqual(events[-2][:3],('cloudfront','wait','invalidation-completed'))
        self.assertTrue(all('delete' not in e and 'sync' not in e for e in events))

    def test_upload_failure_never_publishes_index_or_invalidates(self):
        events=self.run_deployment(fail_upload=True)
        self.assertFalse(any(e[:2]==('cloudfront','create-invalidation') for e in events))
        self.assertFalse(any(e[:2]==('s3','cp') and e[3].endswith('/index.html') for e in events))

    def test_public_verification_requires_exact_bytes_and_cache_headers(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'static';root.mkdir();(root/'index.html').write_bytes(b'CI index')
            def curl(*args,**kwargs):
                (root.parent/'response-body').write_bytes(b'CI index')
                (root.parent/'response-headers').write_text('HTTP/2 200\r\nCache-Control: no-cache\r\n')
                return SimpleNamespace(returncode=0,stdout='200')
            with patch.object(deploy.subprocess,'run',side_effect=curl),contextlib.redirect_stdout(io.StringIO()):
                deploy.verify_public(root,['index.html'])

    def test_public_verification_rejects_success_status_with_wrong_content_or_headers(self):
        from types import SimpleNamespace
        for wrong_content in (True,False):
            with self.subTest(wrong_content=wrong_content),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary)/'static';root.mkdir();(root/'index.html').write_bytes(b'CI index')
                def curl(*args,**kwargs):
                    (root.parent/'response-body').write_bytes(b'generic error page' if wrong_content else b'CI index')
                    (root.parent/'response-headers').write_text('HTTP/2 200\r\nCache-Control: public,max-age=3600\r\n')
                    return SimpleNamespace(returncode=0,stdout='200')
                with patch.object(deploy.subprocess,'run',side_effect=curl),patch.object(deploy.time,'sleep'):
                    with self.assertRaisesRegex(deploy.DeploymentError,'CI_content_checksum_mismatch' if wrong_content else 'cache_control_mismatch'):
                        deploy.verify_public(root,['index.html'])

    def test_preflight_mode_performs_no_writes(self):
        self.assertEqual(self.run_deployment(preflight_only=True),[('preflight',)])


if __name__=='__main__':
    unittest.main()
