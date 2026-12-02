"""Backend migration/recovery tests. Optional MySQL/Flyway test owns a temporary DB process."""
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'script'))
import backend_release as release


def fixture_jar(path,extra=False,repeat=b'INSERT INTO sample VALUES (1);\n'):
    with zipfile.ZipFile(path,'w') as archive:
        archive.writestr('BOOT-INF/classes/db/migration/V1__schema.sql',b'CREATE TABLE sample(id INT);\n')
        if extra:archive.writestr('BOOT-INF/classes/db/migration/V2__extra.sql',b'ALTER TABLE sample ADD COLUMN note INT;\n')
        archive.writestr('BOOT-INF/classes/db/local/R__sample.sql',repeat)


def rows_for(path):
    versions,repeats=release.migrations(path);rows=[]
    for key,value in versions.items():rows.append(dict(rank=len(rows)+1,version=key,type='SQL',success=1,**value))
    for script,checksum in repeats.items():rows.append(dict(rank=len(rows)+1,version=None,type='SQL',success=1,script=script,checksum=checksum))
    return rows


class ReleaseTests(unittest.TestCase):
    def test_checksum_is_line_ending_and_bom_independent(self):
        self.assertEqual(release.flyway_checksum(b'SELECT 1;\nSELECT 2;\n'),release.flyway_checksum(b'\xef\xbb\xbfSELECT 1;\r\nSELECT 2;\r\n'))

    def test_unchanged_pending_and_missing_migrations(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);old=base/'old.zip';new=base/'new.zip';fixture_jar(old);fixture_jar(new,extra=True)
            before=rows_for(old)
            self.assertFalse(release.migration_plan(old,before))
            self.assertTrue(release.migration_plan(new,before))
            with self.assertRaisesRegex(release.ReleaseError,'not fully'):release.migration_plan(new,before,after=True)
            with self.assertRaisesRegex(release.ReleaseError,'differ from target'):release.migration_plan(old,rows_for(new))

    def test_changed_versioned_checksum_rejected_but_repeatable_change_is_pending(self):
        with tempfile.TemporaryDirectory() as temporary:
            jar=Path(temporary)/'fixture.zip';fixture_jar(jar);rows=rows_for(jar)
            changed=copy.deepcopy(rows);changed[0]['checksum']+=1
            with self.assertRaises(release.ReleaseError):release.migration_plan(jar,changed)
            changed=copy.deepcopy(rows);changed[-1]['checksum']+=1
            self.assertTrue(release.migration_plan(jar,changed))
            with self.assertRaises(release.ReleaseError):release.migration_plan(jar,changed,after=True)

    def test_disabled_sample_seed_does_not_block_schema_only_rollback(self):
        with tempfile.TemporaryDirectory() as temporary:
            jar=Path(temporary)/'fixture.zip';fixture_jar(jar);rows=rows_for(jar)[:1]
            self.assertFalse(release.migration_plan(jar,rows,include_samples=False))

    def test_safe_rollback_requires_no_pending_migrations_same_history_same_configuration(self):
        record={'before_history':[{'fixture':1}],'migrations_pending':False,'environment_sha256':'safe'}
        release.rollback_allowed(record,record['before_history'],'safe')
        for field,value in [('migrations_pending',True),('environment_sha256','changed')]:
            changed=dict(record);changed[field]=value
            with self.assertRaises(release.ReleaseError):release.rollback_allowed(changed,record['before_history'],'safe')
        with self.assertRaises(release.ReleaseError):release.rollback_allowed(record,[{'fixture':2}],'safe')
        # Even with pending migrations, recovery is allowed if the candidate was never started.
        changed=dict(record,migrations_pending=True)
        release.rollback_allowed(changed,record['before_history'],'safe',candidate_started=False)

    def test_post_start_missing_enabled_repeatable_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            jar=Path(temporary)/'fixture.zip';fixture_jar(jar)
            with self.assertRaisesRegex(release.ReleaseError,'not fully'):
                release.migration_plan(jar,rows_for(jar)[:1],after=True)

    def test_successful_transaction_records_previous_release_and_manual_rollback_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);work=base/'work';work.mkdir();environment=base/'environment';environment.write_text('synthetic environment')
            old=base/'releases'/('a'*40);old.mkdir(parents=True);fixture_jar(old/'app.jar')
            target=base/'releases'/('b'*40);target.mkdir();fixture_jar(target/'app.jar');rows=rows_for(target/'app.jar')
            (base/'current').symlink_to(target)
            metadata={old.name:{'commit':old.name,'jar_sha256':'1'*64,'ci_run_id':'1'},target.name:{'commit':target.name,'jar_sha256':release.digest(target/'app.jar'),'ci_run_id':'2'}}
            with patch.object(release,'BASE',base),patch.object(release,'ENVIRONMENT',environment),patch.object(release,'history',return_value=rows),patch.object(release,'release_metadata',side_effect=lambda path:metadata[path.name]),patch.object(release,'sample_enabled',return_value=True),patch.object(release,'read_private',side_effect=lambda path:json.loads(path.read_text())),contextlib.redirect_stdout(io.StringIO()):
                transaction=release.prepare(work,old,target,release.digest(target/'app.jar'),'2')
                release.finish(work)
                self.assertEqual(release.rollback_target(),metadata[old.name])
                self.assertFalse(transaction['migrations_pending'])
                self.assertTrue((work/'verified.json').is_file())
                environment.write_text('changed synthetic environment')
                with self.assertRaisesRegex(release.ReleaseError,'configuration changed'):release.rollback_target()

    def test_failed_migration_blocks_validation(self):
        with tempfile.TemporaryDirectory() as temporary:
            jar=Path(temporary)/'fixture.zip';fixture_jar(jar);rows=rows_for(jar);rows[0]['success']=0
            with self.assertRaisesRegex(release.ReleaseError,'failed'):release.migration_plan(jar,rows)

    def test_atomic_state_does_not_expose_group_permissions(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'state.json';release.atomic_json(path,{'fixture':'one'})
            release.atomic_json(path,{'fixture':'two'})
            self.assertEqual(json.loads(path.read_text()),{'fixture':'two'})
            self.assertEqual(path.stat().st_mode & 0o777,0o600)

    def recovery(self,gate=True,start_ok=True):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);old=base/'previous';old.mkdir();new=base/'candidate';new.mkdir()
            (old/'app.jar').write_bytes(b'old synthetic');(new/'app.jar').write_bytes(b'new synthetic')
            current=base/'current';current.symlink_to(new);log=base/'commands'
            program=f'''source {shlex.quote(str(ROOT/'script/deploy-staging-backend-remote.sh'))}
base={shlex.quote(str(base))}
current={shlex.quote(str(current))}
previous_release={shlex.quote(str(old))}
release={shlex.quote(str(new))}
commit={'a'*40}
work={shlex.quote(str(base))}
release_helper=synthetic-helper
service=northtrade.service
candidate_start_attempted=1
timeout() {{
 printf '%s\\n' "$*" >> {shlex.quote(str(log))}
 if [[ $* == *rollback-check* ]]; then return {0 if gate else 1}; fi
 return 0
}}
systemctl() {{ case "$*" in *ActiveState*) echo inactive ;; *) echo 0 ;; esac; }}
reset_failed_if_needed() {{ return 0; }}
service_command() {{ return {0 if start_ok else 1}; }}
probe() {{ return 0; }}
check_reference_origin() {{ return 0; }}
if recover_upgrade; then exit 0; else exit 1; fi
'''
            result=subprocess.run(['bash','-c',program],capture_output=True,text=True)
            return result,os.readlink(current),str(old),str(new),log.read_text()

    def test_recovery_restores_previous_link_and_keeps_releases(self):
        result,current,old,new,log=self.recovery()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(current,old)
        self.assertIn('rollback-check',log)
        self.assertNotIn('restore',log)

    def test_unsafe_rollback_keeps_candidate_pointer_and_reports_block(self):
        result,current,old,new,log=self.recovery(gate=False)
        self.assertEqual(result.returncode,1)
        self.assertEqual(current,new)
        self.assertIn('Rollback blocked',result.stderr)

    def test_previous_service_start_failure_is_not_reported_as_success(self):
        result,*_=self.recovery(start_ok=False)
        self.assertEqual(result.returncode,1)
        self.assertNotIn('restored:',result.stderr)


@unittest.skipUnless(os.environ.get('NORTHTRADE_RELEASE_MYSQL_TEST')=='1','optional isolated MySQL/Flyway test')
class MySqlFlywayTests(unittest.TestCase):
    def test_actual_flyway_checksums_upgrade_and_data_preservation(self):
        jar=Path('/tmp/northtrade-ci2-66f8nt7y/backend/webshop-backend-0.1.0-SNAPSHOT.jar')
        self.assertTrue(jar.is_file(),'previously verified CI JAR required; do not rebuild')
        self.assertEqual(release.digest(jar),'9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f')
        with tempfile.TemporaryDirectory(prefix='northtrade-release-test-') as temporary:
            base=Path(temporary);db=base/'db';db.mkdir();migrations=base/'migration';migrations.mkdir();samples=base/'local';samples.mkdir();libs=base/'libs';libs.mkdir()
            with zipfile.ZipFile(jar) as archive:
                for name in archive.namelist():
                    if name.startswith('BOOT-INF/lib/') and name.endswith('.jar'):(libs/Path(name).name).write_bytes(archive.read(name))
                    if name.startswith('BOOT-INF/classes/db/migration/') and name.endswith('.sql'):(migrations/Path(name).name).write_bytes(archive.read(name))
                    if name.startswith('BOOT-INF/classes/db/local/') and name.endswith('.sql'):(samples/Path(name).name).write_bytes(archive.read(name))
            with socket.socket() as reservation:reservation.bind(('127.0.0.1',0));port=reservation.getsockname()[1]
            result=subprocess.run(['mysqld','--no-defaults','--initialize-insecure','--datadir='+str(db),'--log-error='+str(base/'init.log')],capture_output=True,timeout=60)
            self.assertEqual(result.returncode,0,'temporary MySQL initialization failed')
            server=subprocess.Popen(['mysqld','--no-defaults','--datadir='+str(db),'--socket='+str(base/'mysql.sock'),'--port='+str(port),
                '--bind-address=127.0.0.1','--mysqlx=0','--pid-file='+str(base/'mysql.pid'),'--log-error='+str(base/'server.log')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            mysql=['mysql','--no-defaults','--protocol=SOCKET','--socket='+str(base/'mysql.sock'),'--user=root','--batch','--raw','--skip-column-names']
            try:
                for _ in range(150):
                    if server.poll() is not None:self.fail('temporary MySQL exited; no application database used')
                    if subprocess.run(mysql+['--execute=SELECT 1'],capture_output=True).returncode==0:break
                    time.sleep(.1)
                else:self.fail('temporary MySQL startup timed out')
                def sql(statement):
                    result=subprocess.run(mysql,input=statement,capture_output=True,text=True,timeout=20)
                    self.assertEqual(result.returncode,0,'synthetic fixture SQL failed');return result.stdout
                sql('CREATE DATABASE northtrade_staging;')
                def migrate(expect_success=True):
                    program=base/'flyway.jsh'
                    program.write_text('import org.flywaydb.core.Flyway;\ntry { Flyway.configure().dataSource("jdbc:mysql://127.0.0.1:'+str(port)+'/northtrade_staging?sslMode=DISABLED&allowPublicKeyRetrieval=true", "root", "").locations("filesystem:'+str(migrations)+'", "filesystem:'+str(samples)+'").load().migrate(); System.out.println("FIXTURE_SUCCESS"); } catch (Throwable failure) { System.out.println("FIXTURE_FAILURE"); }\n/exit\n')
                    result=subprocess.run(['jshell','-J-Djava.util.prefs.userRoot='+str(base/'prefs'),'-R-Djava.util.prefs.userRoot='+str(base/'prefs'),'--class-path',':'.join(map(str,libs.glob('*.jar'))),str(program)],capture_output=True,text=True,timeout=60)
                    self.assertIn('FIXTURE_SUCCESS' if expect_success else 'FIXTURE_FAILURE',result.stdout,'isolated Flyway execution did not produce expected result')
                with patch.object(release,'MYSQL',mysql+['--database=northtrade_staging']):
                    migrate();before=release.history()
                    self.assertFalse(release.migration_plan(jar,before))  # Checks real Flyway CRC32 values.
                    sql("USE northtrade_staging; INSERT INTO customers(issuer,subject,email,display_name,role) VALUES('https://accounts.google.com','synthetic','synthetic@example.invalid','Synthetic','ADMIN'); UPDATE products SET stock=17 WHERE id=1; INSERT INTO shop_orders(customer_id,request_key,request_hash,recipient,address,total,currency) VALUES(1,'synthetic','synthetic','Synthetic','Synthetic',24.90,'NZD'); INSERT INTO order_lines(order_id,product_id,name,unit_price,quantity) VALUES(1,1,'Synthetic snapshot',24.90,1);")
                    migration=b'ALTER TABLE products ADD COLUMN fixture_note VARCHAR(50) NULL;\n'
                    (migrations/'V3__fixture.sql').write_bytes(migration)
                    target=base/'synthetic-target.zip'
                    with zipfile.ZipFile(target,'w') as archive:
                        for directory in (migrations,samples):
                            for source in directory.glob('*.sql'):archive.writestr('BOOT-INF/classes/db/'+directory.name+'/'+source.name,source.read_bytes())
                    self.assertTrue(release.migration_plan(target,before))
                    migrate();after=release.history();self.assertTrue(release.migration_plan(target,after,after=True) is False)
                    record={'before_history':before,'migrations_pending':True,'environment_sha256':'fixture'}
                    with self.assertRaises(release.ReleaseError):release.rollback_allowed(record,after,'fixture')
                    with self.assertRaises(release.ReleaseError):release.migration_plan(jar,after)
                    migrate()  # No reseeding/stock reset on another unchanged migration pass.
                    preserved=sql('USE northtrade_staging; SELECT COUNT(*) FROM customers; SELECT role FROM customers WHERE id=1; SELECT COUNT(*) FROM shop_orders; SELECT COUNT(*) FROM order_lines; SELECT stock FROM products WHERE id=1;')
                    self.assertEqual(preserved.splitlines(),['1','ADMIN','1','1','17'])
                    (migrations/'V4__failure.sql').write_text("ALTER TABLE products ADD COLUMN partial_fixture INT;\nSIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='synthetic failure';\n")
                    migrate(expect_success=False)
                    with self.assertRaisesRegex(release.ReleaseError,'failed'):release.history()
            finally:
                server.terminate()
                try:server.wait(timeout=15)
                except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=='__main__':unittest.main()
