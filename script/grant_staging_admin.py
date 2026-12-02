"""Explicit staging-only role change, resolving email to one persisted Google issuer/subject."""
import argparse
import json
import os
import re
import subprocess
import sys


def promotion_sql(email):
    # Hex encodes a value, not SQL syntax. Identity never leaves the server/mysql connection.
    literal='CONVERT(0x'+email.encode('utf-8').hex()+' USING utf8mb4)'
    return f"""SET SESSION innodb_lock_wait_timeout=5;
START TRANSACTION;
SET @account_id=NULL,@account_issuer=NULL,@account_subject=NULL,@account_role=NULL;
SELECT id,issuer,subject,role INTO @account_id,@account_issuer,@account_subject,@account_role
FROM customers WHERE BINARY email=BINARY {literal} FOR UPDATE;
SET @eligible=IF(@account_id IS NOT NULL AND BINARY @account_issuer=BINARY 'https://accounts.google.com'
 AND CHAR_LENGTH(@account_subject)>0 AND @account_role IN ('CUSTOMER','ADMIN'),1,0);
UPDATE customers SET role='ADMIN'
WHERE @eligible=1 AND id=@account_id AND BINARY issuer=BINARY @account_issuer
 AND BINARY subject=BINARY @account_subject AND BINARY email=BINARY {literal} AND role='CUSTOMER';
SET @changed=ROW_COUNT();
SET @outcome=JSON_OBJECT('found',@account_id IS NOT NULL,'eligible',@eligible,
 'admin',COALESCE((SELECT role='ADMIN' FROM customers WHERE id=@account_id),0),'changed',@changed);
COMMIT;
SELECT @outcome;
"""


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yes',action='store_true');parser.add_argument('email')
    args=parser.parse_args()
    if not args.yes or not re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',args.email):
        print('FAIL explicit --yes and valid account email required',file=sys.stderr);return 1
    if os.geteuid()!=0 or os.environ.get('SUDO_USER') in (None,'','root','northtrade'):
        print('FAIL run via sudo from the authorized deployment account',file=sys.stderr);return 1
    result=subprocess.run(['mysql','--no-defaults','--protocol=SOCKET','--socket=/run/mysqld/mysqld.sock',
        '--user=root','--connect-timeout=5','--batch','--raw','--skip-column-names','--database=northtrade_staging'],
        input=promotion_sql(args.email),capture_output=True,text=True,timeout=20)
    if result.returncode:
        code=re.search(r'ERROR ([0-9]+)',result.stderr)
        reason='ambiguous account: multiple matching rows; nothing promoted' if code and code[1]=='1172' else 'database operation failed; verify state before retry'
        print('FAIL '+reason+'; private database output suppressed',file=sys.stderr);return 1
    outcome=json.loads(result.stdout)
    if not outcome.get('found'):
        print('FAIL account not found; sign in to staging with that Google account first',file=sys.stderr);return 1
    if not outcome.get('eligible'):
        print('FAIL account is not an eligible persisted Google identity; no role change',file=sys.stderr);return 1
    if outcome.get('admin')!=1 or outcome.get('changed') not in (0,1):
        print('FAIL unexpected role verification result; review staging account state',file=sys.stderr);return 1
    print('PASS: selected Google account is ADMIN'+(' (already assigned).' if outcome['changed']==0 else ' (one account updated).'))
    print('Refresh the staging account page; no service restart required.')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,subprocess.TimeoutExpired):
        print('FAIL database inspection/update unavailable or interrupted; private output suppressed. Verify account state before retry.',file=sys.stderr)
        sys.exit(1)
