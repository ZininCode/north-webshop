"""Offline single-account role-assignment guards; no real database/SSH calls."""
import contextlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import grant_staging_admin as admin


class AdminTests(unittest.TestCase):
    def run_helper(self,outcome=None,error=None):
        output=io.StringIO()
        result=SimpleNamespace(returncode=1 if error else 0,stdout=json.dumps(outcome),stderr=error or '')
        with patch('sys.argv',['grant','--yes','synthetic@example.invalid']),patch.object(admin.os,'geteuid',return_value=0),patch.dict(admin.os.environ,{'SUDO_USER':'operator'}),patch.object(admin.subprocess,'run',return_value=result) as database,contextlib.redirect_stdout(output),contextlib.redirect_stderr(output):
            code=admin.main()
        return code,output.getvalue(),database.call_args

    def test_exact_identity_transaction_and_staging_scope(self):
        code,output,call=self.run_helper({'found':1,'eligible':1,'admin':1,'changed':1})
        self.assertEqual(code,0)
        self.assertIn('--database=northtrade_staging',call.args[0])
        statement=call.kwargs['input']
        self.assertIn('FOR UPDATE',statement)
        self.assertIn('subject=BINARY @account_subject',statement)
        self.assertIn('id=@account_id',statement)
        self.assertIn("AND role='CUSTOMER'",statement)
        self.assertNotIn('synthetic@example.invalid',statement)
        self.assertEqual(statement.count('UPDATE customers SET'),1)

    def test_existing_admin_is_idempotent(self):
        code,output,_=self.run_helper({'found':1,'eligible':1,'admin':1,'changed':0})
        self.assertEqual(code,0);self.assertIn('already assigned',output)

    def test_missing_account_does_not_claim_success(self):
        code,output,_=self.run_helper({'found':0,'eligible':0,'admin':0,'changed':0})
        self.assertEqual(code,1);self.assertIn('sign in',output)

    def test_non_google_identity_is_rejected(self):
        code,output,_=self.run_helper({'found':1,'eligible':0,'admin':0,'changed':0})
        self.assertEqual(code,1);self.assertIn('not an eligible',output)

    def test_ambiguous_match_and_database_errors_are_redacted(self):
        for error in ('ERROR 1172: multiple accounts private-detail','ERROR 1045: private-detail'):
            code,output,_=self.run_helper(error=error)
            self.assertEqual(code,1);self.assertNotIn('private-detail',output)


if __name__=='__main__':unittest.main()
