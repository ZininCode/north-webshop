"""Focused verifier diagnostics. Synthetic SSH responses only; no key/VPS access."""
from contextlib import redirect_stdout
import io
import json
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import verify_staging_access as verifier
from northtrade_protocol import CI_USER,LOCAL_USER


def response(code=0,value=None,stderr=''):
    return SimpleNamespace(returncode=code,stdout=json.dumps(value),stderr=stderr)


def capabilities(user):
    return {'identity':user,'artifact_deployment':True,'configuration_management':user==LOCAL_USER,'shell':False}


class VerificationTests(unittest.TestCase):
    def run_verify(self,user,responses):
        with patch.object(verifier,'options',return_value=['-o','BatchMode=yes','-o','IdentitiesOnly=yes']),patch.object(verifier.subprocess,'run',side_effect=responses) as invoked,redirect_stdout(io.StringIO()):
            verifier.verify(user,'synthetic-key','synthetic-pin')
        return invoked

    def test_both_identities_can_pass_without_any_agent_precondition(self):
        for user in (CI_USER,LOCAL_USER):
            denials=len(verifier.DENIED)+(2 if user==CI_USER else 0)
            invoked=self.run_verify(user,[response(value=capabilities(user)),response(value={'UnitFileState':'enabled'})]+[response(126) for _ in range(denials)])
            for call in invoked.call_args_list:
                self.assertEqual(call.args[0][0],'ssh');self.assertIn('BatchMode=yes',call.args[0])
                self.assertEqual(call.kwargs['stdin'],subprocess.DEVNULL)

    def test_management_authentication_failure_identifies_agent_requirement(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(LOCAL_USER,[response(255,stderr='Permission denied (publickey). synthetic-sensitive')])
        message=str(error.exception)
        for text in (LOCAL_USER,'capabilities/authentication','ssh-add','BatchMode=yes'):self.assertIn(text,message)
        self.assertNotIn('synthetic-sensitive',message)

    def test_ci_failure_does_not_incorrectly_require_agent(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(CI_USER,[response(255,stderr='Permission denied (publickey).')])
        self.assertIn('does not require ssh-agent',str(error.exception))

    def test_bad_local_file_metadata_is_distinguished_from_remote_failure(self):
        with patch.object(verifier,'options',side_effect=FileNotFoundError('synthetic-sensitive')),self.assertRaises(verifier.VerificationError) as error:
            verifier.verify(CI_USER,'key','pin')
        self.assertIn('local-ssh-files',str(error.exception));self.assertNotIn('synthetic-sensitive',str(error.exception))

    def test_host_key_mismatch_does_not_suggest_bypassing_verification(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(CI_USER,[response(255,stderr='Host key verification failed.')])
        self.assertIn('do not bypass',str(error.exception))

    def test_agent_signing_refusal_is_classified(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(LOCAL_USER,[response(255,stderr='sign_and_send_pubkey: signing failed: agent refused operation')])
        self.assertIn('agent could not sign',str(error.exception))

    def test_status_stage_and_unexpected_json_do_not_echo_response(self):
        for bad in (response(value={'UnitFileState':'disabled'}),response(value='synthetic-sensitive'),SimpleNamespace(returncode=0,stdout='synthetic-sensitive',stderr='')):
            with self.assertRaises(verifier.VerificationError) as error:
                self.run_verify(CI_USER,[response(value=capabilities(CI_USER)),bad])
            self.assertIn('status/boot-enablement',str(error.exception));self.assertNotIn('synthetic-sensitive',str(error.exception))

    def test_remote_sudo_failure_is_distinguished_from_ssh_authentication(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(CI_USER,[response(1,stderr='sudo: a password is required')])
        self.assertIn('fixed-dispatcher sudo authorization',str(error.exception))

    def test_forbidden_operation_failure_names_check_and_hides_output(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(CI_USER,[response(value=capabilities(CI_USER)),response(value={'UnitFileState':'enabled'}),response(0,value='synthetic-sensitive')])
        self.assertIn('forbidden-operation-1/id',str(error.exception));self.assertIn('accepted',str(error.exception));self.assertNotIn('synthetic-sensitive',str(error.exception))

    def test_transport_timeout_is_stage_specific(self):
        with self.assertRaises(verifier.VerificationError) as error:
            self.run_verify(CI_USER,[subprocess.TimeoutExpired('ssh',20)])
        self.assertIn('capabilities/authentication',str(error.exception));self.assertIn('20 seconds',str(error.exception))


if __name__=='__main__':unittest.main()
