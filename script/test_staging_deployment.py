"""Offline artifact/confirmation/recovery tests. Never invokes a real SSH or systemctl."""
import hashlib
import io
import importlib.util
import contextlib
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "script/deploy-staging-backend.sh"
REMOTE = ROOT / "script/deploy-staging-backend-remote.sh"
COMMIT = "a" * 40


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="northtrade-deploy-test-")
        self.directory = Path(self.tmp.name)
        self.sentinel = self.directory / "network-was-used"
        commands = self.directory / "bin"
        commands.mkdir()
        for name in ("ssh", "scp"):
            stub = commands / name
            stub.write_text('#!/bin/sh\ntouch "$NORTHTRADE_TEST_SENTINEL"\nexit 91\n')
            stub.chmod(0o700)
        self.env = dict(os.environ, PATH=str(commands) + ":" + os.environ["PATH"],
                        NORTHTRADE_TEST_SENTINEL=str(self.sentinel))
        jar = io.BytesIO()
        with zipfile.ZipFile(jar, "w") as z:
            z.writestr("META-INF/MANIFEST.MF", "Main-Class: org.springframework.boot.loader.launch.JarLauncher\nStart-Class: nz.webshop.WebshopApplication\n")
            z.writestr("BOOT-INF/classes/nz/webshop/health/HealthController.class", b"synthetic fixture")
        self.jar_bytes = jar.getvalue()
        self.digest = hashlib.sha256(self.jar_bytes).hexdigest()
        self.artifact = self.directory / f"backend-{COMMIT}.zip"
        self.write_zip()

    def tearDown(self):
        self.tmp.cleanup()

    def write_zip(self, manifest=None, extra=None):
        with zipfile.ZipFile(self.artifact, "w") as z:
            z.writestr("app.jar", self.jar_bytes)
            z.writestr("SHA256SUMS", manifest or f"{self.digest}  app.jar\n")
            if extra:
                z.writestr(extra, "unexpected")

    def invoke(self, *args):
        result = subprocess.run(["bash", str(LOCAL), *map(str, args)], env=self.env,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
        self.assertFalse(self.sentinel.exists(), "local validation must never use the network")
        return result

    def test_valid_zip_check_only_never_connects(self):
        result = self.invoke("--check-only", self.artifact)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(self.digest, result.stdout)

    def test_supplied_trusted_digest_must_match(self):
        self.assertNotEqual(self.invoke("--check-only", "--sha256", "0" * 64, self.artifact).returncode, 0)

    def test_manifest_digest_must_match_payload(self):
        self.write_zip(manifest=f'{"0" * 64}  app.jar\n')
        self.assertNotEqual(self.invoke("--check-only", self.artifact).returncode, 0)

    def test_manifest_path_traversal_is_rejected(self):
        self.write_zip(manifest=f"{self.digest}  ../app.jar\n")
        self.assertNotEqual(self.invoke("--check-only", self.artifact).returncode, 0)

    def test_unexpected_archive_files_are_rejected(self):
        self.write_zip(extra="../unexpected")
        self.assertNotEqual(self.invoke("--check-only", self.artifact).returncode, 0)

    def test_commit_mismatch_is_rejected(self):
        self.assertNotEqual(self.invoke("--check-only", "--commit", "b" * 40, self.artifact).returncode, 0)

    def test_remote_shell_injection_input_is_rejected(self):
        self.assertNotEqual(self.invoke("--check-only", "--ssh-target", "nz@host;touch marker", self.artifact).returncode, 0)
        self.assertNotEqual(self.invoke("--check-only", "--ci-run-id", "1;id", self.artifact).returncode, 0)

    def test_interactive_mode_requires_terminal_before_ssh(self):
        self.assertNotEqual(self.invoke(self.artifact).returncode, 0)

    def test_noninteractive_mode_requires_yes_authorization(self):
        self.assertNotEqual(self.invoke("--non-interactive", self.artifact).returncode, 0)
        self.assertEqual(self.invoke("--check-only", "--non-interactive", "--yes", self.artifact).returncode, 0)

    def test_yes_needs_no_commit_phrase(self):
        result = self.invoke("--check-only", "--yes", self.artifact)
        self.assertEqual(result.returncode, 0)
        self.assertNotIn('Type "deploy', result.stdout)

    def test_yes_noninteractive_transport_has_no_confirmation_or_tty(self):
        # Simulate the transport only. No real SSH, sudo, upload or deployment is executed.
        commands = self.directory/'bin'
        log = self.directory/'transport-log'
        ssh = commands/'ssh'
        ssh.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\ncase "$*" in *mktemp*) echo /tmp/northtrade-upload.ABCDEFGH ;; esac\nexit 0\n')
        (commands/'scp').write_text('#!/bin/sh\nexit 0\n')
        environment = dict(self.env, NORTHTRADE_TRANSPORT_LOG=str(log))
        result = subprocess.run(['bash',str(LOCAL),'--yes','--non-interactive',str(self.artifact)],
                                env=environment,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Target:',result.stdout)
        self.assertIn(COMMIT,result.stdout)
        self.assertIn(self.digest,result.stdout)
        self.assertNotIn('confirm:',result.stdout)
        transport = log.read_text()
        self.assertIn('sudo -n /usr/bin/bash',transport)
        self.assertIn('-T ',transport)
        self.assertNotIn('sudo -S',transport)

    def test_resume_requires_yes_before_any_network_operation(self):
        result=subprocess.run(['bash',str(ROOT/'script/resume-staging-backend.sh'),'--non-interactive'],env=self.env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse(self.sentinel.exists())

    def test_resume_yes_check_only_performs_no_network_operation(self):
        result=subprocess.run(['bash',str(ROOT/'script/resume-staging-backend.sh'),'--yes','--check-only'],env=self.env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(self.sentinel.exists())

    def test_resume_transport_uploads_code_only(self):
        commands=self.directory/'bin';log=self.directory/'resume-transport'
        (commands/'ssh').write_text('#!/bin/sh\nprintf "ssh %s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\ncase "$*" in *mktemp*) echo /tmp/northtrade-upload.ABCDEFGH ;; esac\nexit 0\n')
        (commands/'scp').write_text('#!/bin/sh\nprintf "scp %s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\nexit 0\n')
        result=subprocess.run(['bash',str(ROOT/'script/resume-staging-backend.sh'),'--yes','--non-interactive'],env=dict(self.env,NORTHTRADE_TRANSPORT_LOG=str(log)),capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        transport=log.read_text()
        transfers=[line for line in transport.splitlines() if line.startswith('scp ')]
        self.assertEqual(len(transfers),4)
        self.assertTrue(all('app.jar' not in line and '.zip' not in line for line in transfers))
        self.assertIn('--approved-resume',transport)
        self.assertIn('sudo -n',transport)
        self.assertIn('StrictHostKeyChecking=yes',transport)

    def test_upgrade_and_rollback_transport_modes(self):
        commands=self.directory/'bin';log=self.directory/'mode-transport'
        (commands/'ssh').write_text('#!/bin/sh\nprintf "ssh %s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\ncase "$*" in *mktemp*) echo /tmp/northtrade-upload.ABCDEFGH ;; esac\nexit 0\n')
        (commands/'scp').write_text('#!/bin/sh\nprintf "scp %s\\n" "$*" >> "$NORTHTRADE_TRANSPORT_LOG"\nexit 0\n')
        for mode in ('upgrade','rollback'):
            log.write_text('')
            args=['bash',str(LOCAL),'--'+mode,'--yes','--non-interactive']
            if mode=='upgrade':args += ['--ci-run-id','123',str(self.artifact)]
            result=subprocess.run(args,env=dict(self.env,NORTHTRADE_TRANSPORT_LOG=str(log)),capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            transport=log.read_text()
            self.assertIn('--approved-'+mode,transport)
            self.assertIn('backend_release.py',transport)
            if mode=='rollback':self.assertNotIn('app.jar',transport)

    def test_conflicting_modes_and_rollback_artifact_are_rejected_locally(self):
        self.assertNotEqual(self.invoke('--upgrade','--rollback','--check-only',self.artifact).returncode,0)
        self.assertNotEqual(self.invoke('--rollback','--check-only',self.artifact).returncode,0)

    def test_raw_jar_requires_independent_checksum(self):
        jar = self.directory / "app.jar"
        jar.write_bytes(self.jar_bytes)
        self.assertNotEqual(self.invoke("--check-only", "--commit", COMMIT, jar).returncode, 0)
        result = self.invoke("--check-only", "--commit", COMMIT, "--sha256", self.digest, jar)
        self.assertEqual(result.returncode, 0, result.stderr)

    def invoke_validator(self, function, value):
        # Source definitions only. The validator must not execute Java, SSH or service commands.
        program = f"source {shlex.quote(str(REMOTE))}\n{function} {shlex.quote(value)}\n"
        return subprocess.run(["bash", "-c", program], env=self.env,
                              capture_output=True, text=True, timeout=5)

    @staticmethod
    def exec_definition(path, arguments=None, ignore_errors="no"):
        argv = arguments or f"{path} -jar /opt/northtrade/current/app.jar"
        return f"{{ path={path} ; argv[]={argv} ; ignore_errors={ignore_errors} ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }}"

    def test_explicit_java21_executable_is_accepted(self):
        path = "/usr/lib/jvm/java-21-openjdk-amd64/bin/java"
        result = self.invoke_validator("select_java_executable", self.exec_definition(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), path)

    def test_original_java_alias_is_accepted(self):
        path = "/usr/bin/java"
        result = self.invoke_validator("select_java_executable", self.exec_definition(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), path)

    def test_other_executable_paths_are_rejected(self):
        for path in ["/bin/sh", "/tmp/java", "/usr/lib/jvm/java-17-openjdk-amd64/bin/java"]:
            result = self.invoke_validator("select_java_executable", self.exec_definition(path))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_extra_java_and_application_arguments_are_rejected(self):
        path = "/usr/lib/jvm/java-21-openjdk-amd64/bin/java"
        for arguments in [f"{path} -Xmx512m -jar /opt/northtrade/current/app.jar",
                          f"{path} -jar /opt/northtrade/current/app.jar --spring.profiles.active=local",
                          f"{path} -jar /opt/northtrade/current/app.jar ; /bin/true"]:
            self.assertNotEqual(self.invoke_validator("select_java_executable", self.exec_definition(path, arguments)).returncode, 0)

    def test_wrong_jar_and_mismatched_executable_argv_are_rejected(self):
        path = "/usr/lib/jvm/java-21-openjdk-amd64/bin/java"
        for arguments in [f"{path} -jar /opt/snpvars/current/app.jar",
                          f"{path} -jar /tmp/app.jar",
                          "/usr/bin/java -jar /opt/northtrade/current/app.jar"]:
            self.assertNotEqual(self.invoke_validator("select_java_executable", self.exec_definition(path, arguments)).returncode, 0)

    def test_multiple_exec_blocks_and_ignored_errors_are_rejected(self):
        definition = self.exec_definition("/usr/bin/java")
        self.assertNotEqual(self.invoke_validator("select_java_executable", definition + " " + definition).returncode, 0)
        self.assertNotEqual(self.invoke_validator("select_java_executable", self.exec_definition("/usr/bin/java", ignore_errors="yes")).returncode, 0)

    def test_reviewed_working_directories_are_accepted(self):
        for path in ["/var/lib/northtrade", "/opt/northtrade", "/opt/northtrade/current"]:
            self.assertEqual(self.invoke_validator("validate_working_directory", path).returncode, 0)

    def test_other_working_directories_are_rejected(self):
        for path in ["/tmp", "/opt/snpvars", "/var/lib/northtrade/../snpvars", "/var/lib/northtrade/", "northtrade"]:
            self.assertNotEqual(self.invoke_validator("validate_working_directory", path).returncode, 0)

    def run_recovery(self, *, stop_ok=True, different_release=False, successful=False, running=False):
        release = self.directory / "release"
        release.mkdir()
        (release / "app.jar").write_bytes(b"retained synthetic artifact")
        current = self.directory / "current"
        current.symlink_to(self.directory / "other" if different_release else release)
        marker = self.directory / "stop-was-requested"
        # Source only function definitions. Stub every service operation; use real unlink only
        # on this test's newly created symlink, never any deployment path or database.
        q = shlex.quote
        program = f"""
source {q(str(REMOTE))}
successful={int(successful)}
current={q(str(current))}
release={q(str(release))}
link={q(str(self.directory / 'unused-link'))}
service=northtrade.service
timeout() {{ printf called > {q(str(marker))}; return {0 if stop_ok else 1}; }}
systemctl() {{
  case "$*" in
    *MainPID*) printf '%s\\n' {123 if running else 0} ;;
    *ActiveState*) printf '%s\\n' {'active' if running else 'inactive'} ;;
    *) return 99 ;;
  esac
}}
trap cleanup EXIT
exit {0 if successful else 1}
"""
        result = subprocess.run(["bash", "-c", program], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0 if successful else 1)
        self.assertTrue((release / "app.jar").exists(), "recovery must preserve the artifact")
        return current, marker

    def test_failed_first_deployment_stops_and_unlinks(self):
        current, marker = self.run_recovery()
        self.assertFalse(current.is_symlink())
        self.assertTrue(marker.exists())

    def test_failed_stop_preserves_active_symlink(self):
        current, _ = self.run_recovery(stop_ok=False)
        self.assertTrue(current.is_symlink())

    def test_live_pid_preserves_active_symlink(self):
        current, _ = self.run_recovery(running=True)
        self.assertTrue(current.is_symlink())

    def test_recovery_does_not_touch_changed_symlink(self):
        current, marker = self.run_recovery(different_release=True)
        self.assertTrue(current.is_symlink())
        self.assertFalse(marker.exists())

    def test_successful_deployment_is_not_stopped(self):
        current, marker = self.run_recovery(successful=True)
        self.assertTrue(current.is_symlink())
        self.assertFalse(marker.exists())


spec = importlib.util.spec_from_file_location('staging_checks',ROOT/'script/staging_backend_checks.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)


class RuntimeChecksTests(unittest.TestCase):
    def settings(self):
        return {
            'SPRING_PROFILES_ACTIVE':'google','WEBSHOP_PORT':'8082',
            'WEBSHOP_FRONTEND_URL':'https://trade.northgenetics.org','WEBSHOP_SECURE_COOKIE':'true',
            'WEBSHOP_DB_URL':'jdbc:mysql://127.0.0.1:3306/northtrade_staging?connectionTimeZone=UTC',
            'WEBSHOP_DB_USERNAME':'northtrade_staging',
            'WEBSHOP_GOOGLE_REDIRECT_URI':'https://trade.northgenetics.org/login/oauth2/code/google',
            'SERVER_FORWARD_HEADERS_STRATEGY':'framework','WEBSHOP_DB_PASSWORD':'synthetic-private-value',
            'WEBSHOP_GOOGLE_CLIENT_ID':'synthetic-id','WEBSHOP_GOOGLE_CLIENT_SECRET':'synthetic-secret'}

    def test_reviewed_environment_is_accepted(self):
        self.assertEqual(checks.runtime_failures(self.settings()),[])

    def test_explicit_staging_catalogue_locations_are_accepted(self):
        settings=self.settings();settings['SPRING_FLYWAY_LOCATIONS']='classpath:db/migration,classpath:db/local'
        self.assertEqual(checks.runtime_failures(settings),[])

    def test_unreviewed_migration_location_is_rejected(self):
        settings=self.settings();settings['SPRING_FLYWAY_LOCATIONS']='classpath:db/migration,filesystem:/tmp/other'
        self.assertTrue(any('SPRING_FLYWAY_LOCATIONS' in p for p in checks.runtime_failures(settings)))

    def test_semantically_safe_jdbc_variants_and_metadata_are_accepted(self):
        settings=self.settings()
        settings.update(WEBSHOP_DB_URL='jdbc:mysql://localhost/northtrade_staging?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC',
                        JAVA_HOME='/usr/lib/jvm/java-21-openjdk-amd64',SPRING_PROFILES_ACTIVE='staging,google')
        self.assertEqual(checks.runtime_failures(settings),[])

    def test_legacy_rejection_causes_are_reported_without_values(self):
        settings=self.settings();settings.update(JAVA_HOME='/usr/lib/jvm/java-21-openjdk-amd64',
            WEBSHOP_DB_URL='jdbc:mysql://localhost/northtrade_staging?useSSL=false')
        result=checks.previous_validator_failures(settings)
        self.assertIn(('JAVA_HOME','blanket prefix rejection'),result)
        self.assertIn(('WEBSHOP_DB_URL','exact-string or missing-setting rule'),result)
        self.assertNotIn(settings['WEBSHOP_DB_URL'],str(result))
        self.assertNotIn('synthetic-private-value',str(result))

    def test_standard_spring_overrides_are_validated_as_effective_values(self):
        settings=self.settings()
        for key in ['WEBSHOP_PORT','WEBSHOP_SECURE_COOKIE','WEBSHOP_DB_URL','WEBSHOP_DB_USERNAME','WEBSHOP_DB_PASSWORD']:
            del settings[key]
        settings.update(SERVER_PORT='8082',SERVER_SERVLET_SESSION_COOKIE_SECURE='true',
            SPRING_DATASOURCE_URL='jdbc:mysql://127.0.0.1/northtrade_staging?serverTimezone=UTC',
            SPRING_DATASOURCE_USERNAME='northtrade_staging',SPRING_DATASOURCE_PASSWORD='synthetic-private-value')
        self.assertEqual(checks.runtime_failures(settings),[])

    def test_unsafe_effective_override_reports_its_name(self):
        settings=self.settings();settings['SERVER_SERVLET_SESSION_COOKIE_SECURE']='false'
        result='\n'.join(checks.runtime_failures(settings))
        self.assertIn('SERVER_SERVLET_SESSION_COOKIE_SECURE',result)
        self.assertNotIn('synthetic-private-value',result)

    def test_other_database_targets_or_unsafe_query_parameters_are_rejected(self):
        for value in ['jdbc:mysql://example.org/northtrade_staging',
                      'jdbc:mysql://127.0.0.1/snpvars','jdbc:mysql://127.0.0.1:3307/northtrade_staging',
                      'jdbc:mysql://user:synthetic-secret@127.0.0.1/northtrade_staging',
                      'jdbc:mysql://127.0.0.1/northtrade_staging?socketFactory=unsafe',
                      'jdbc:mysql://127.0.0.1/northtrade_staging?password=synthetic-secret']:
            settings=self.settings();settings['WEBSHOP_DB_URL']=value
            result=checks.runtime_failures(settings)
            self.assertTrue(any('WEBSHOP_DB_URL' in p for p in result))
            self.assertNotIn(value,'\n'.join(result))

    def test_all_failures_are_reported_without_private_values(self):
        settings=self.settings();settings.update(WEBSHOP_PORT='12345',WEBSHOP_SECURE_COOKIE='false',
                                                JAVA_TOOL_OPTIONS='-Dprivate=synthetic-do-not-echo')
        del settings['WEBSHOP_DB_PASSWORD']
        result='\n'.join(checks.runtime_failures(settings))
        for name in ['WEBSHOP_PORT','WEBSHOP_SECURE_COOKIE','WEBSHOP_DB_PASSWORD','JAVA_TOOL_OPTIONS']:
            self.assertIn(name,result)
        self.assertNotIn('12345',result)
        self.assertNotIn('synthetic-do-not-echo',result)

    def test_unsafe_security_and_migration_overrides_still_fail(self):
        settings=self.settings();settings.update(SERVER_ADDRESS='0.0.0.0',SPRING_FLYWAY_ENABLED='false',
            SPRING_JPA_HIBERNATE_DDL_AUTO='update',SPRING_FLYWAY_LOCATIONS='classpath:db/local')
        self.assertEqual(len(checks.runtime_failures(settings)),4)

    def test_environment_parser_does_not_evaluate_shell_expressions(self):
        text='A="literal$HOME#value"\nB=hello\\ world\nC=\'$(touch /tmp/not-executed)\'\n'
        self.assertEqual(checks.parse_environment_file(text),{'A':'literal$HOME#value','B':'hello world','C':'$(touch /tmp/not-executed)'})

    def test_environment_parser_handles_multiline_and_double_quote_escapes(self):
        text='A="line1\nline2"\nB=value\\\ncontinued\nC="literal\\$and\\\\slash"\n'
        self.assertEqual(checks.parse_environment_file(text),{'A':'line1\nline2','B':'valuecontinued','C':'literal$and\\slash'})

    def test_parser_errors_do_not_echo_secret_lines(self):
        for text in ['export PASSWORD=synthetic-sensitive','PASSWORD="synthetic-sensitive',
                     'PASSWORD="synthetic-sensitive" #comment']:
            with self.assertRaises(ValueError) as error:
                checks.parse_environment_file(text)
            self.assertNotIn('synthetic-sensitive',str(error.exception))

    def test_runtime_report_filters_private_native_tool_output(self):
        response=subprocess.run(['python3',str(ROOT/'script/staging_backend_checks.py'),'--redact-runtime-report'],
            input='native tool: synthetic-sensitive\nFAIL WEBSHOP_DB_PASSWORD: required private setting is missing or empty; value suppressed\nFAIL RANDOM: synthetic-sensitive\n',
            capture_output=True,text=True,timeout=5)
        self.assertEqual(response.returncode,0)
        self.assertIn('WEBSHOP_DB_PASSWORD',response.stdout)
        self.assertNotIn('synthetic-sensitive',response.stdout)

    def test_missing_native_report_is_an_execution_error(self):
        response=subprocess.run(['python3',str(ROOT/'script/staging_backend_checks.py'),'--redact-runtime-report'],
            input='private native tool failure: synthetic-sensitive\n',capture_output=True,text=True,timeout=5)
        self.assertNotEqual(response.returncode,0)
        self.assertIn('runtime_probe_execution',response.stdout)
        self.assertNotIn('synthetic-sensitive',response.stdout)

    def test_native_presence_protocol_contains_no_secret_values(self):
        settings=self.settings()
        payload=checks.native_payload(settings,False)
        self.assertTrue(checks.validate_native_payload(payload))
        self.assertTrue(all(payload['presence'].values()))
        rendered=__import__('json').dumps(payload)
        for value in ('synthetic-private-value','synthetic-id','synthetic-secret'):
            self.assertNotIn(value,rendered)
        self.assertEqual(checks.missing_fields(payload),{})

    def test_native_report_cannot_carry_values_or_extra_fields(self):
        payload=checks.native_payload(self.settings(),False)
        payload['password']='synthetic-private-value'
        self.assertFalse(checks.validate_native_payload(payload))
        del payload['password']
        payload['presence']['WEBSHOP_DB_PASSWORD']='synthetic-private-value'
        self.assertFalse(checks.validate_native_payload(payload))

    def test_only_native_missing_fields_are_planned(self):
        settings=self.settings();settings['WEBSHOP_GOOGLE_CLIENT_SECRET']=''
        result=checks.missing_fields(checks.native_payload(settings,False))
        self.assertEqual(result,{'WEBSHOP_GOOGLE_CLIENT_SECRET':'WEBSHOP_GOOGLE_CLIENT_SECRET'})

    def test_candidate_preserves_all_existing_settings_and_credentials(self):
        original=b'# private fixture\nWEBSHOP_DB_PASSWORD="synthetic-existing"\nWEBSHOP_PORT=8082\nWEBSHOP_GOOGLE_CLIENT_SECRET=""\n'
        updated=checks.candidate_bytes(original,{'WEBSHOP_GOOGLE_CLIENT_SECRET':'new "quoted" $dollar \\ slash `tick`'})
        self.assertTrue(updated.startswith(original))
        parsed=checks.parse_environment_file(updated.decode())
        self.assertEqual(parsed['WEBSHOP_DB_PASSWORD'],'synthetic-existing')
        self.assertEqual(parsed['WEBSHOP_PORT'],'8082')
        self.assertEqual(parsed['WEBSHOP_GOOGLE_CLIENT_SECRET'],'new "quoted" $dollar \\ slash `tick`')

    def test_candidate_refuses_overwriting_nonempty_fields_and_unrelated_keys(self):
        original=b'WEBSHOP_DB_PASSWORD="synthetic-existing"\n'
        for values in [{'WEBSHOP_DB_PASSWORD':'replacement'}, {'SERVER_PORT':'8099'}]:
            with self.assertRaises(ValueError):
                checks.candidate_bytes(original,values)

    def test_hidden_values_cannot_inject_environment_lines(self):
        for value in ['', 'synthetic\nSERVER_PORT=8099','synthetic\x00value','synthetic\rvalue']:
            with self.assertRaises(ValueError) as raised:
                checks.encode_environment_value(value)
            self.assertNotIn('synthetic',str(raised.exception))

    def test_already_present_native_credentials_do_not_prompt_or_write(self):
        payload=checks.native_payload(self.settings(),False)
        output=io.StringIO()
        with patch.object(checks.os,'geteuid',return_value=0), \
             patch.object(checks,'protected_environment_info',return_value=SimpleNamespace()), \
             patch.object(checks,'native_probe',return_value=payload), \
             patch.object(checks.sys.stdin,'isatty',return_value=True), \
             contextlib.redirect_stdout(output), \
             patch.object(output,'isatty',return_value=True), \
             patch.object(checks.getpass,'getpass',side_effect=AssertionError('must not prompt')), \
             patch.object(checks.os,'open',side_effect=AssertionError('must not write')):
            result=checks.configure_missing()
        self.assertEqual(result,0)
        self.assertIn('no configuration write',output.getvalue())

    def test_no_authoritative_probe_means_no_secret_prompt_or_edit(self):
        output=io.StringIO()
        with patch.object(checks.os,'geteuid',return_value=0), \
             patch.object(checks,'protected_environment_info',return_value=SimpleNamespace()), \
             patch.object(checks,'native_probe',return_value=None), \
             patch.object(checks.sys.stdin,'isatty',return_value=True), \
             contextlib.redirect_stdout(output), \
             patch.object(output,'isatty',return_value=True), \
             patch.object(checks.getpass,'getpass',side_effect=AssertionError('must not prompt')), \
             patch.object(checks.os,'open',side_effect=AssertionError('must not write')):
            result=checks.configure_missing()
        self.assertNotEqual(result,0)
        self.assertIn('nothing changed',output.getvalue())

    def test_backup_error_classification_never_echoes_raw_errors(self):
        error="mysqldump: [ERROR] unknown variable 'connect-timeout=5' synthetic-private-value"
        self.assertEqual(checks.mysql_error_category(error),'unsupported_client_option')
        response=subprocess.run(['python3',str(ROOT/'script/staging_backend_checks.py'),'--classify-backup-error'],
            input=error,capture_output=True,text=True,timeout=5)
        self.assertIn('unsupported_client_option',response.stdout)
        self.assertNotIn('synthetic-private-value',response.stdout)

    @staticmethod
    def staging_grants():
        return ["GRANT USAGE ON *.* TO `northtrade_staging`@`localhost`",
                r"GRANT ALL PRIVILEGES ON `northtrade\_staging`.* TO `northtrade_staging`@`localhost`"]

    def test_raw_escaped_underscore_grant_is_exactly_staging(self):
        flags,reasons=checks.assess_grants(self.staging_grants(),False)
        self.assertTrue(all(flags.values()))
        self.assertEqual(set(reasons.values()),{'ok'})

    def test_batch_escaping_reproduces_both_failures_without_guessing_scope(self):
        grants=[line.replace('\\','\\\\') for line in self.staging_grants()]
        flags,reasons=checks.assess_grants(grants,False)
        self.assertFalse(flags['schema_grants'])
        self.assertFalse(flags['schema_scope'])
        self.assertTrue(flags['global_scope'])
        self.assertEqual(reasons['schema_grants'],'batch_escaped_output')
        self.assertEqual(reasons['schema_scope'],'batch_escaped_output')

    def test_mysql_client_requests_raw_output_and_checks_actual_wildcard_mode(self):
        output='1\n0\n'+'\n'.join(self.staging_grants())+'\n'
        with patch.object(checks,'run',return_value=subprocess.CompletedProcess([],0,output,'')) as client:
            report=checks.application_database_report(self.settings())
        command=client.call_args.args[0]
        self.assertIn('--raw',command)
        self.assertIn('SELECT @@GLOBAL.partial_revokes',command[-1])
        self.assertTrue(all(report[name] for name in checks.DATABASE_FLAGS))
        self.assertNotIn('synthetic-private-value',' '.join(command))

    def test_unescaped_underscore_is_literal_only_with_partial_revokes(self):
        grants=[line.replace('\\_','_') for line in self.staging_grants()]
        flags,reasons=checks.assess_grants(grants,False)
        self.assertFalse(flags['schema_scope'])
        self.assertEqual(reasons['schema_scope'],'unescaped_schema_wildcard')
        self.assertTrue(all(checks.assess_grants(grants,True)[0].values()))

    def test_extra_schema_grants_remain_rejected(self):
        for scope in ['snpvars','northtrade%','northtradeXstaging']:
            flags,reasons=checks.assess_grants(self.staging_grants()+[f'GRANT SELECT ON `{scope}`.* TO `northtrade_staging`@`localhost`'])
            self.assertFalse(flags['schema_scope'])
            self.assertEqual(reasons['schema_scope'],'outside_staging_schema')

    def test_global_privileges_and_role_statements_remain_rejected(self):
        flags,reasons=checks.assess_grants(self.staging_grants()+['GRANT SELECT ON *.* TO `northtrade_staging`@`localhost`'])
        self.assertFalse(flags['global_scope']);self.assertFalse(flags['schema_scope'])
        self.assertEqual(reasons['global_scope'],'global_privileges_present')
        flags,reasons=checks.assess_grants(self.staging_grants()+['GRANT `unreviewed_role` TO `northtrade_staging`@`localhost`'])
        self.assertFalse(flags['schema_scope'])
        self.assertEqual(reasons['schema_scope'],'unrecognized_grant_statement')

    def test_actual_missing_privileges_are_distinguished_from_escaping(self):
        grants=[line.replace('ALL PRIVILEGES','SELECT') for line in self.staging_grants()]
        flags,reasons=checks.assess_grants(grants)
        self.assertFalse(flags['schema_grants']);self.assertTrue(flags['schema_scope'])
        self.assertEqual(reasons['schema_grants'],'missing_required_schema_privileges')

    def test_grant_diagnostic_protocol_only_accepts_allowlisted_reasons(self):
        payload=checks.native_payload(self.settings(),False)
        flags,reasons=checks.assess_grants(self.staging_grants())
        payload['database']={name:True for name in checks.DATABASE_FLAGS}
        payload['database'].update(error='none',grant_reasons=reasons)
        self.assertTrue(checks.validate_native_payload(payload))
        payload['database']['grant_reasons']['schema_scope']='synthetic-private-output'
        self.assertFalse(checks.validate_native_payload(payload))

    def test_backup_arguments_keep_full_dump_safeguards_without_mysql_only_option(self):
        command=checks.backup_command()
        for option in ['--single-transaction','--routines','--events','--triggers','--no-tablespaces','--set-gtid-purged=OFF']:
            self.assertIn(option,command)
        self.assertNotIn('--no-data',command)
        self.assertFalse(any(value.startswith('--connect-timeout') for value in command))
        self.assertIn('--no-data',checks.backup_command(True))

    @unittest.skipUnless(shutil.which('mysqldump'),'local client unavailable for option-parser regression')
    def test_real_mysqldump_accepts_backup_options_without_connecting(self):
        # --help parses every option and exits before DB connection; no database or backup used.
        response=subprocess.run(checks.backup_command()+['--help'],capture_output=True,text=True,timeout=10)
        self.assertEqual(response.returncode,0,checks.mysql_error_category(response.stderr))

    def run_configuration_transaction(self, failure=None):
        # Exercise actual temp-file/atomic-save orchestration using ONLY synthetic local fixtures.
        with tempfile.TemporaryDirectory(prefix='northtrade-config-test-') as temporary:
            path=Path(temporary)/'staging.env'
            settings=self.settings();settings.pop('WEBSHOP_GOOGLE_CLIENT_ID');settings.pop('WEBSHOP_GOOGLE_CLIENT_SECRET')
            original=''.join(name+'='+checks.encode_environment_value(value)+'\n' for name,value in settings.items()).encode()
            path.write_bytes(original);path.chmod(0o600)
            before=checks.native_payload(settings,False)
            completed=self.settings()
            completed['WEBSHOP_GOOGLE_CLIENT_ID']='synthetic-new-id'
            completed['WEBSHOP_GOOGLE_CLIENT_SECRET']='synthetic-new-$secret"\\'
            good=checks.native_payload(completed,False)
            good['database']={name:True for name in checks.DATABASE_FLAGS};good['database']['error']='none'
            calls=[]
            def probe(include_database=False, environment_file=None):
                calls.append((include_database,environment_file))
                if environment_file is not None:
                    candidate=checks.parse_environment_file(Path(environment_file).read_text())
                    self.assertEqual(candidate['WEBSHOP_DB_PASSWORD'],'synthetic-private-value')
                    self.assertEqual(candidate['WEBSHOP_GOOGLE_CLIENT_SECRET'],completed['WEBSHOP_GOOGLE_CLIENT_SECRET'])
                    if failure=='concurrent':path.write_bytes(original+b'# concurrent operation\n')
                    if failure=='candidate':
                        bad=__import__('copy').deepcopy(good);bad['database']['connected']=False
                        bad['database']['error']='authentication_rejected';return bad
                    return good
                return good if include_database else before
            actual_fstat=os.fstat
            def lock_stat(descriptor):
                info=actual_fstat(descriptor)
                if Path(os.readlink('/proc/self/fd/'+str(descriptor))).name=='.staging-env.lock':
                    return SimpleNamespace(st_uid=0,st_mode=stat.S_IFREG|0o600)
                return info
            output=io.StringIO()
            with patch.object(checks,'ENVIRONMENT',path), \
                 patch.object(checks.os,'geteuid',return_value=0), \
                 patch.object(checks,'protected_environment_info',side_effect=lambda:path.stat()), \
                 patch.object(checks,'native_probe',side_effect=probe), \
                 patch.object(checks.sys.stdin,'isatty',return_value=True), \
                 contextlib.redirect_stdout(output),patch.object(output,'isatty',return_value=True), \
                 patch.object(checks.getpass,'getpass',side_effect=['synthetic-new-id',completed['WEBSHOP_GOOGLE_CLIENT_SECRET']]) as prompts, \
                 patch.object(checks.os,'fstat',side_effect=lock_stat):
                result=checks.configure_missing()
            self.assertEqual(prompts.call_count,2,'existing DB credential must never be prompted for')
            text=output.getvalue()
            for value in ('synthetic-private-value','synthetic-new-id',completed['WEBSHOP_GOOGLE_CLIENT_SECRET']):
                self.assertNotIn(value,text)
            self.assertFalse(list(Path(temporary).glob('.staging.env.*')),'private candidate must be cleaned')
            self.assertEqual(stat.S_IMODE(path.stat().st_mode),0o600)
            if failure=='candidate':self.assertEqual(path.read_bytes(),original)
            elif failure=='concurrent':self.assertEqual(path.read_bytes(),original+b'# concurrent operation\n')
            else:
                self.assertTrue(path.read_bytes().startswith(original))
                parsed=checks.parse_environment_file(path.read_text())
                self.assertEqual(parsed['WEBSHOP_DB_PASSWORD'],settings['WEBSHOP_DB_PASSWORD'])
                self.assertEqual(parsed['WEBSHOP_GOOGLE_CLIENT_ID'],'synthetic-new-id')
                self.assertTrue(calls[-1][0],'saved file must be verified natively again')
            return result

    def test_secure_configuration_atomic_save_preserves_existing_credentials(self):
        self.assertEqual(self.run_configuration_transaction(),0)

    def test_failed_candidate_validation_leaves_original_untouched(self):
        self.assertNotEqual(self.run_configuration_transaction('candidate'),0)

    def test_concurrent_file_change_is_not_overwritten(self):
        self.assertNotEqual(self.run_configuration_transaction('concurrent'),0)

    def test_aggregate_diagnostic_continues_after_multiple_missing_prerequisites(self):
        output=io.StringIO()
        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(checks,'run',return_value=None), \
             patch.object(checks.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','synthetic-sensitive')), \
             patch.object(checks,'ENVIRONMENT',Path(temporary)/'missing.env'), \
             contextlib.redirect_stdout(output):
            result=checks.diagnose(COMMIT,None,REMOTE)
        self.assertEqual(result,1)
        report=output.getvalue()
        self.assertIn('systemd_ExecStart',report)
        self.assertIn('EnvironmentFile_syntax',report)
        self.assertIn('mysql_root_socket_access',report)
        self.assertIn('staging_public_HTTPS',report)
        self.assertIn('SUMMARY:',report)
        self.assertNotIn('synthetic-sensitive',report)


class FailureInspectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('failure_inspector', ROOT/'script/inspect_staging_failure.py')
        cls.inspector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.inspector)

    def test_inactive_never_started_service_skips_reset(self):
        program = f"""source {shlex.quote(str(REMOTE))}
service=northtrade.service
systemctl() {{ echo inactive; }}
service_command() {{ echo 'UNEXPECTED RESET' >&2; return 91; }}
reset_failed_if_needed
"""
        result=subprocess.run(['bash','-c',program],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('skipped',result.stdout)
        self.assertNotIn('UNEXPECTED RESET',result.stderr)

    def test_failed_service_reset_error_is_not_silently_discarded(self):
        program = f"""source {shlex.quote(str(REMOTE))}
service=northtrade.service
systemctl() {{ echo failed; }}
service_command() {{ echo sanitized-reset-failure >&2; return 73; }}
reset_failed_if_needed
"""
        result=subprocess.run(['bash','-c',program],capture_output=True,text=True)
        self.assertEqual(result.returncode,73)
        self.assertIn('sanitized-reset-failure',result.stderr)

    def test_reset_refuses_concurrent_service_activation(self):
        program = f"""source {shlex.quote(str(REMOTE))}
service=northtrade.service
systemctl() {{ echo activating; }}
reset_failed_if_needed
"""
        result=subprocess.run(['bash','-c',program],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('changed state',result.stderr)

    def resume_fixture(self, fault=None):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary)
            release=base/'release'; release.mkdir(mode=0o750)
            jar=release/'app.jar';jar.write_bytes(b'synthetic CI jar');jar.chmod(0o440)
            checksum=hashlib.sha256(jar.read_bytes()).hexdigest()
            manifest=release/'SHA256SUMS';manifest.write_text(checksum+'  app.jar\n');manifest.chmod(0o440)
            metadata=release/'DEPLOYMENT.txt';metadata.write_text(f'commit={COMMIT}\nci_run_id=123\njar_sha256={checksum}\n');metadata.chmod(0o440)
            backups=base/'backups';backups.mkdir(mode=0o700)
            backup=backups/f'pre-first-{COMMIT}-20261201T120000Z.sql'
            backup.write_bytes(b'-- MySQL dump synthetic\n-- Dump completed on synthetic\n');backup.chmod(0o600)
            backup_manifest=Path(str(backup)+'.sha256')
            backup_manifest.write_text(self.inspector.digest(backup)+'  '+str(backup)+'\n');backup_manifest.chmod(0o600)
            if fault == 'backup': backup.write_bytes(b'corrupted')
            if fault == 'jar': jar.chmod(0o640); jar.write_bytes(b'corrupted'); jar.chmod(0o440)
            if fault == 'CI': metadata.chmod(0o640); metadata.write_text(metadata.read_text().replace('ci_run_id=123','ci_run_id=124')); metadata.chmod(0o440)
            if fault == 'extra': (release/'unexpected').write_text('unexpected')
            # Test fixtures are owned by the test user; production ownership enforcement is
            # separately exercised by protected-file tests. Preserve type/mode checks here.
            def fixture_protected(path,mode,group=0,directory=False):
                try:
                    info=path.lstat()
                    valid=stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
                    return valid and stat.S_IMODE(info.st_mode)==mode
                except OSError: return False
            with patch.object(self.inspector,'protected',side_effect=fixture_protected):
                return self.inspector.resume_state_error(release,backups,COMMIT,checksum,'123',0)

    def test_resume_reuses_matching_release_and_backup(self):
        self.assertIsNone(self.resume_fixture())

    def test_resume_blocks_corrupt_backup(self):
        self.assertEqual(self.resume_fixture('backup'),'backup_checksum_mismatch')

    def test_resume_blocks_corrupt_jar(self):
        self.assertEqual(self.resume_fixture('jar'),'jar_checksum_mismatch')

    def test_resume_blocks_wrong_CI_metadata(self):
        self.assertEqual(self.resume_fixture('CI'),'release_commit_or_CI_metadata_mismatch')

    def test_resume_blocks_unexpected_release_files(self):
        self.assertEqual(self.resume_fixture('extra'),'unexpected_release_files')

    def test_journal_reports_categories_without_private_messages(self):
        raw = '\n'.join([json_line for json_line in (
            '{"MESSAGE":"Application run failed secret-token-example"}',
            '{"MESSAGE":"Access denied for user sensitive-user"}',
            '{"MESSAGE":"Started WebshopApplication private-infrastructure"}',
            'invalid-json-secret')])
        report = self.inspector.journal_signals(raw)
        self.assertEqual(report['application_start_failed'], 1)
        self.assertEqual(report['database_authentication_failure'], 1)
        self.assertEqual(report['spring_started'], 1)
        self.assertNotIn('secret', str(report))
        self.assertNotIn('sensitive', str(report))

    def test_protected_file_rejects_symlink_and_incorrect_mode(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'file'
            path.write_bytes(b'synthetic backup')
            path.chmod(0o644)
            self.assertFalse(self.inspector.protected(path,0o600))
            link = Path(temporary)/'link'
            link.symlink_to(path)
            self.assertFalse(self.inspector.protected(link,0o644))
            self.assertEqual(self.inspector.digest(path),hashlib.sha256(path.read_bytes()).hexdigest())

    def test_systemctl_failure_preserves_exit_and_redacts_stderr(self):
        with tempfile.TemporaryDirectory() as temporary:
            program = f"""source {shlex.quote(str(REMOTE))}
work={shlex.quote(temporary)}
service=northtrade.service
stage systemd_reset_failed
timeout() {{ echo 'Failed to reset failed state: Unit northtrade.service not loaded. private-token' >&2; return 1; }}
service_command reset-failed
"""
            result = subprocess.run(['bash','-c',program],capture_output=True,text=True)
            self.assertEqual(result.returncode,1)
            self.assertIn('reason=unit_not_loaded_or_found',result.stderr)
            self.assertIn('stage=systemd_reset_failed',result.stderr)
            self.assertNotIn('private-token',result.stderr+result.stdout)
            self.assertIn('private-token',(Path(temporary)/'systemctl-reset-failed').read_text())

    def test_error_report_never_prints_failing_command(self):
        program = f"""source {shlex.quote(str(REMOTE))}
trap 'report_error \"$?\" \"$LINENO\"' ERR
stage atomic_activation
false
"""
        result = subprocess.run(['bash','-c',program],capture_output=True,text=True)
        self.assertEqual(result.returncode,1)
        self.assertIn('stage=atomic_activation exit=1',result.stderr)


if __name__ == "__main__":
    unittest.main()
