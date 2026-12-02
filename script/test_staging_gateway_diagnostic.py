"""Focused read-only gateway diagnostic tests; no SSH or privilege operations."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import diagnose_staging_access as client
import diagnose_staging_gateway_remote as remote


class GatewayDiagnosticTests(unittest.TestCase):
    def test_creation_mode_is_masked_by_provisioning_umask(self):
        with tempfile.TemporaryDirectory() as work:
            saved=os.umask(0o077)
            try:
                path=Path(work)/'helpers';path.mkdir(mode=0o755)
            finally:os.umask(saved)
            self.assertEqual(path.stat().st_mode&0o777,0o700)

    def test_client_distinguishes_authenticated_remote_failure_without_raw_debug(self):
        debug='Authenticated to vmi3456682.contaboserver.net ([address]:22) using "publickey".\ndebug1: Exit status 1\nsynthetic-sensitive'
        result=SimpleNamespace(returncode=1,stdout='synthetic-sensitive',stderr=debug)
        output=io.StringIO()
        with patch('staging_ssh.options',return_value=[]),patch.object(client.subprocess,'run',return_value=result) as invoked,redirect_stdout(output):
            client.ci_capabilities(Path('/synthetic/key'),Path('/synthetic/pin'))
        self.assertIn('PASS ci_publickey_authentication',output.getvalue())
        self.assertIn('remote_exit_marker=true',output.getvalue())
        self.assertNotIn('synthetic-sensitive',output.getvalue())
        self.assertEqual(invoked.call_args.args[0][-1],'nt-capabilities')

    def test_authentication_not_claimed_without_openssh_marker(self):
        result=SimpleNamespace(returncode=255,stdout='',stderr='Permission denied (publickey).')
        output=io.StringIO()
        with patch('staging_ssh.options',return_value=[]),patch.object(client.subprocess,'run',return_value=result),redirect_stdout(output):
            client.ci_capabilities(Path('/synthetic/key'),Path('/synthetic/pin'))
        self.assertIn('UNCONFIRMED ci_publickey_authentication',output.getvalue())
        self.assertNotIn('PASS ci_publickey_authentication',output.getvalue())

    def test_probe_sends_only_read_only_capabilities_request(self):
        reply={'identity':remote.USER,'artifact_deployment':True,'configuration_management':False,'shell':False}
        result=SimpleNamespace(returncode=0,stdout=json.dumps(reply),stderr='')
        args=['runuser','-u',remote.USER,'--','/usr/bin/sudo','-n',str(remote.INSTALL/'operate')]
        with patch.object(remote,'run',return_value=result) as invoked,redirect_stdout(io.StringIO()):
            self.assertTrue(remote.capability_probe('sudo_dispatcher_capabilities',args))
        self.assertEqual(invoked.call_args.args[0],args)
        self.assertEqual(json.loads(invoked.call_args.args[1]),{'command':'nt-capabilities'})

    def test_gateway_failure_reports_component_and_exit_without_arbitrary_output(self):
        result=SimpleNamespace(returncode=1,stdout='synthetic-sensitive',stderr='Permission denied synthetic-sensitive')
        output=io.StringIO()
        with patch.object(remote,'run',return_value=result),redirect_stdout(output):
            self.assertFalse(remote.capability_probe('unprivileged_gateway_capabilities',['fixed-read-only-probe']))
        self.assertIn('unprivileged_gateway_capabilities exit=1 permission denied',output.getvalue())
        self.assertNotIn('synthetic-sensitive',output.getvalue())


if __name__=='__main__':unittest.main()
