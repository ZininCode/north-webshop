"""Catalogue initialization checks; optional MySQL uses its own temporary, socket-only server."""
import copy
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'script'))
import initialize_staging_catalogue as catalogue
import staging_backend_checks as checks


def state():
    categories=[{'id':i,'name':'Category '+str(i)} for i in range(1,9)]
    products=[{'id':i,'name':'Product '+str(i),'description':'Synthetic','price':'12.90','currency':'NZD',
               'stock':5,'image':'/assets/synthetic.svg','category':categories[(i-1)%8]['name']} for i in range(1,15)]
    return {'expected_category':categories,'expected_product':products,'actual_category':[],'actual_product':[], 'history':[]}


class CatalogueTests(unittest.TestCase):
    def test_empty_catalogue_is_eligible(self):
        self.assertFalse(catalogue.validate_catalogue(state()))

    def test_conflicting_reserved_category_stops(self):
        data=state();data['actual_category']=[{'id':1,'name':'Private existing value'}]
        with self.assertRaisesRegex(catalogue.InitializationError,'reserved category ID 1') as error:
            catalogue.validate_catalogue(data)
        self.assertNotIn('Private existing value',str(error.exception))

    def test_conflicting_reserved_product_stops(self):
        data=state();data['actual_product']=[dict(data['expected_product'][0],price='99.00')]
        with self.assertRaisesRegex(catalogue.InitializationError,'ID 1, field=price'):
            catalogue.validate_catalogue(data)

    def test_duplicate_synthetic_name_at_another_id_stops(self):
        data=state();data['actual_product']=[dict(data['expected_product'][0],id=99)]
        with self.assertRaisesRegex(catalogue.InitializationError,'name exists under another ID'):
            catalogue.validate_catalogue(data)

    def test_database_collation_name_conflict_stops(self):
        data=state();data['category_name_conflict']=[{'id':4}]
        with self.assertRaisesRegex(catalogue.InitializationError,'category_name_conflict'):
            catalogue.validate_catalogue(data)

    def test_existing_stock_and_unrelated_catalogue_are_preserved(self):
        data=state();data['actual_category']=copy.deepcopy(data['expected_category'])
        data['actual_product']=copy.deepcopy(data['expected_product']);data['actual_product'][0]['stock']=0
        data['actual_category'].append({'id':100,'name':'Other category'})
        data['actual_product'].append(dict(data['expected_product'][0],id=100,name='Unrelated product'))
        data['history']=[{'success':1}]
        self.assertTrue(catalogue.validate_catalogue(data,require_complete=True))
        self.assertEqual(data['actual_product'][0]['stock'],0)

    def test_applied_seed_with_deleted_product_does_not_silently_pass(self):
        data=state();data['history']=[{'success':1}]
        with self.assertRaisesRegex(catalogue.InitializationError,'incomplete'):
            catalogue.validate_catalogue(data)

    def test_failed_migration_requires_review(self):
        data=state();data['history']=[{'success':0}]
        with self.assertRaisesRegex(catalogue.InitializationError,'failed'):
            catalogue.validate_catalogue(data)

    def test_append_preserves_every_original_byte_and_effective_credentials(self):
        original=b'SPRING_PROFILES_ACTIVE=google\nWEBSHOP_DB_PASSWORD="synthetic$#value"\nWEBSHOP_GOOGLE_CLIENT_SECRET="synthetic\\\\secret"\nSPRING_FLYWAY_LOCATIONS=classpath:db/migration'
        changed=catalogue.candidate_bytes(original)
        self.assertTrue(changed.startswith(original))
        before=checks.parse_environment_file(original.decode());after=checks.parse_environment_file(changed.decode())
        for name,value in before.items():
            if name!='SPRING_FLYWAY_LOCATIONS':self.assertEqual(after[name],value)
        self.assertEqual(after['SPRING_FLYWAY_LOCATIONS'],catalogue.LOCATIONS)
        self.assertEqual(catalogue.candidate_bytes(changed),changed)

    def test_local_profile_and_unreviewed_migration_location_are_rejected(self):
        for text in ('SPRING_PROFILES_ACTIVE=local,google\n','SPRING_PROFILES_ACTIVE=google\nSPRING_FLYWAY_LOCATIONS=filesystem:/tmp/other\n'):
            with self.assertRaises(catalogue.InitializationError):catalogue.candidate_bytes(text.encode())

    def test_sql_preflight_changes_only_connection_temporary_tables(self):
        seed=(ROOT/'backend/src/main/resources/db/local/R__synthetic_catalogue.sql').read_text()
        with patch.object(catalogue,'sql',return_value='') as execute:
            catalogue.catalogue_state(seed)
        statement=execute.call_args.args[0]
        self.assertIn('CREATE TEMPORARY TABLE nt_seed_categories',statement)
        self.assertIn('INSERT INTO nt_seed_products',statement)
        self.assertNotIn('INSERT INTO products ',statement)
        self.assertNotIn('INSERT INTO categories ',statement)
        self.assertNotIn('INSERT INTO customers',statement)

    def test_remote_changes_require_yes_before_transport(self):
        # If authorization accidentally passes, this non-TTY process still cannot request sudo.
        result=subprocess.run(['bash',str(ROOT/'script/initialize-staging-catalogue.sh')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('--yes required',result.stderr)


@unittest.skipUnless(os.environ.get('NORTHTRADE_CATALOGUE_MYSQL_TEST')=='1','optional isolated MySQL test')
class IsolatedMySqlTest(unittest.TestCase):
    def test_real_seed_preflight_repeatability_and_existing_records(self):
        with tempfile.TemporaryDirectory(prefix='northtrade-catalogue-test-') as temporary:
            base=Path(temporary);data=base/'db';data.mkdir();socket=base/'mysql.sock'
            init=subprocess.run(['mysqld','--no-defaults','--initialize-insecure','--datadir='+str(data),'--log-error='+str(base/'init.log')],capture_output=True,timeout=60)
            self.assertEqual(init.returncode,0,'isolated MySQL initialization failed')
            server=subprocess.Popen(['mysqld','--no-defaults','--datadir='+str(data),'--socket='+str(socket),'--pid-file='+str(base/'mysql.pid'),
                '--skip-networking','--mysqlx=0','--log-error='+str(base/'server.log')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            arguments=['mysql','--no-defaults','--protocol=SOCKET','--socket='+str(socket),'--user=root','--batch','--raw','--skip-column-names']
            try:
                for attempt in range(100):
                    if server.poll() is not None:self.fail('isolated MySQL exited; no application database used')
                    ping=subprocess.run(arguments+['--execute=SELECT 1'],capture_output=True)
                    if ping.returncode==0:break
                    time.sleep(.1)
                else:self.fail('isolated MySQL startup timed out')
                def execute(text):
                    result=subprocess.run(arguments,input=text,capture_output=True,text=True,timeout=20)
                    self.assertEqual(result.returncode,0,'isolated fixture SQL failed: '+result.stderr)
                    return result.stdout
                schema='CREATE DATABASE northtrade_staging; USE northtrade_staging;\n'
                for migration in sorted((ROOT/'backend/src/main/resources/db/migration').glob('*.sql')):schema+=migration.read_text()+'\n'
                schema+="CREATE TABLE flyway_schema_history(installed_rank INT,script VARCHAR(200),success BOOLEAN);\nINSERT INTO customers(issuer,subject,email,display_name) VALUES('synthetic','synthetic','synthetic@example.invalid','Synthetic');\n"
                schema+="INSERT INTO categories(id,name) VALUES(100,'Unrelated category'); INSERT INTO products(id,name,description,price,currency,stock,image_path,category_id) VALUES(100,'Unrelated product','Synthetic',1,'NZD',2,'/assets/mug.svg',100);\n"
                schema+="INSERT INTO shop_orders(customer_id,request_key,request_hash,recipient,address,total,currency) VALUES(1,'synthetic','synthetic','Synthetic','Synthetic',1,'NZD'); INSERT INTO order_lines(order_id,product_id,name,unit_price,quantity) VALUES(1,100,'Unrelated product',1,1);\n"
                execute(schema)
                seed=(ROOT/'backend/src/main/resources/db/local/R__synthetic_catalogue.sql').read_text()
                with patch.object(catalogue,'MYSQL',arguments+['--database=northtrade_staging']):
                    self.assertFalse(catalogue.validate_catalogue(catalogue.catalogue_state(seed)))
                    execute('USE northtrade_staging;\n'+seed)
                    execute("USE northtrade_staging; INSERT INTO flyway_schema_history VALUES(1,'R__synthetic_catalogue.sql',1); UPDATE products SET stock=0 WHERE id=1;")
                    self.assertTrue(catalogue.validate_catalogue(catalogue.catalogue_state(seed),require_complete=True))
                    execute('USE northtrade_staging;\n'+seed)
                    result=execute('USE northtrade_staging; SELECT COUNT(*) FROM categories; SELECT COUNT(*) FROM products; SELECT stock FROM products WHERE id=1; SELECT COUNT(*) FROM customers; SELECT COUNT(*) FROM shop_orders; SELECT COUNT(*) FROM order_lines;')
                    self.assertEqual(result.splitlines(),['9','15','0','1','1','1'])
                    execute("USE northtrade_staging; UPDATE products SET name='Conflicting synthetic fixture' WHERE id=1;")
                    with self.assertRaisesRegex(catalogue.InitializationError,'reserved product ID 1'):
                        catalogue.validate_catalogue(catalogue.catalogue_state(seed))
            finally:
                server.terminate()
                try:server.wait(timeout=15)
                except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=='__main__':unittest.main()
