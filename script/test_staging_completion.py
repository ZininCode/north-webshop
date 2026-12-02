"""Focused final-response regressions; no SSH, service, DB or actual credential access."""
from contextlib import redirect_stdout,redirect_stderr
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import backend_release
import privileged_deployment as dispatcher
import staging_pipeline_client as client
import diagnose_staging_access as diagnostic
import test_staging_pipeline as fixtures


class CompletionTests(unittest.TestCase):
    def test_finish_completes_durable_state_and_returns_only_one_json_document(self):
        fixture=fixtures.OperationTests(methodName='runTest');fixture.setUp();self.addCleanup(fixture.doCleanups)
        state=fixture.begin();fixture.retain();fixture.operation.phase('backend-running');fixture.operation.phase('backend-done');fixture.operation.phase('frontend-running');fixture.operation.phase('frontend-done')
        current=fixture.application/'current';current.unlink();release=fixture.application/'releases'/fixture.candidate['commit'];release.mkdir();current.symlink_to(release)
        actual_path=Path
        def path(value):return current if value=='/opt/northtrade/current' else actual_path(value)
        frame=json.dumps({'command':'nt-operation '+state['id']+' nt-pipeline finish'}).encode()+b'\n'
        stdout=io.StringIO();stderr=io.StringIO()
        reply=SimpleNamespace(returncode=0,stdout=b'{"status":"UP"}')
        with patch.object(dispatcher,'trusted'),patch.object(dispatcher,'authorize'),patch.dict(dispatcher.os.environ,SUDO_USER=fixture.actor),patch.object(dispatcher.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(frame))),patch.object(dispatcher,'Path',side_effect=path),patch.object(backend_release,'release_metadata',return_value={'jar_sha256':fixture.candidate['artifacts']['backend']['payload_sha256']}),patch.object(backend_release,'migration_plan'),patch.object(backend_release,'history',return_value=[]),patch.object(backend_release,'sample_enabled',return_value=True),patch.object(dispatcher.subprocess,'run',return_value=reply),redirect_stdout(stdout),redirect_stderr(stderr):
            self.assertEqual(dispatcher.execute(),0)
        record=json.loads(stdout.getvalue())
        self.assertEqual(record['phase'],'completed')
        self.assertEqual(record['id'],state['id'])
        self.assertFalse((fixture.store/'active-operation.json').exists())
        saved=json.loads((fixture.store/'operations'/(state['id']+'.json')).read_text())
        self.assertEqual(saved['phase'],'completed')
        self.assertIn('Backend already current:',stderr.getvalue())
        self.assertNotIn('Backend already current:',stdout.getvalue())

    def test_stderr_home_warning_does_not_interfere_with_strict_json_parser(self):
        response=SimpleNamespace(returncode=0,stdout=b'{"phase":"completed"}',stderr=b'Could not chdir to home directory /var/lib/northtrade-identities/northtrade-config: Permission denied\n')
        with patch.object(client.staging_ssh,'options',return_value=[]),patch.object(client.subprocess,'run',return_value=response):
            self.assertEqual(client.Client().call('nt-pipeline finish'),{'phase':'completed'})

    def test_parser_still_rejects_mixed_stdout_without_echoing_it(self):
        response=SimpleNamespace(returncode=0,stdout=b'Backend already current: synthetic-sensitive\n{"phase":"completed"}\n',stderr=b'')
        with patch.object(client.staging_ssh,'options',return_value=[]),patch.object(client.subprocess,'run',return_value=response),self.assertRaises(client.PipelineError) as error:
            client.Client().call('nt-pipeline finish')
        self.assertNotIn('synthetic-sensitive',str(error.exception))

    def test_readonly_stream_probe_identifies_stderr_warning_without_echoing_output(self):
        response=SimpleNamespace(returncode=0,stdout='{"active":null}',stderr='Could not chdir to home directory synthetic-sensitive: Permission denied\n')
        output=io.StringIO()
        with patch('staging_ssh.options',return_value=[]),patch.object(diagnostic.subprocess,'run',return_value=response) as invoked,redirect_stdout(output):
            diagnostic.structured_status_probe(Path('/synthetic/pin'))
        self.assertEqual(invoked.call_args.args[0][-1],'nt-pipeline inspect')
        self.assertIn('stdout_is_JSON=true home_warning_on_stderr=true',output.getvalue())
        self.assertNotIn('synthetic-sensitive',output.getvalue())


if __name__=='__main__':unittest.main()
