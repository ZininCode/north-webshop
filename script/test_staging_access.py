"""Local authorization tests; synthetic keys, no VPS or actual credential access."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import northtrade_protocol as protocol
import privileged_deployment as privileged
import provision_staging_access_remote as provisioning
import provision_staging_access as client
import ssh_gateway as gateway
import staging_ssh


def key(byte=1):
    blob=struct.pack('>I',11)+b'ssh-ed25519'+struct.pack('>I',32)+bytes([byte])*32
    return 'ssh-ed25519 '+base64.b64encode(blob).decode()


class AccessTests(unittest.TestCase):
    def test_allowed_deployment_protocol_for_both_roles(self):
        commands=['nt-status','nt-capabilities','nt-rollback','nt-upload '+'a'*40+' '+'b'*64+' 46494995206 100','nt-deploy '+'c'*32]
        for actor in protocol.USERS:
            for command in commands:
                with self.subTest(actor=actor,command=command):self.assertIn('action',protocol.parse(command,actor))

    def test_local_configuration_operations(self):
        for command in ['nt-config apply','nt-config prepare','nt-config cleanup','nt-config abort --transaction '+'a'*32,
                        'nt-config rollback --transaction '+'a'*32+' --previous-oauth-valid','nt-deploy '+'a'*32+' '+'b'*32]:
            protocol.parse(command,protocol.LOCAL_USER)
            with self.assertRaises(protocol.Denied):protocol.parse(command,protocol.CI_USER)

    def test_shell_injection_paths_services_and_invalid_metadata_rejected(self):
        forbidden=['','sh','id','sudo /bin/sh','scp -t /tmp/x','internal-sftp','nt-status; id','nt-status $(id)',
                   'nt-status\ncat /etc/northtrade/staging.env','nt-deploy ../anything','systemctl stop snpvars',
                   'nt-config apply --env-file /tmp/x','nt-config abort --transaction '+'a'*32+' --previous-oauth-valid',
                   'nt-upload '+'a'*40+' '+'b'*64+' 1 0','nt-upload '+'a'*40+' '+'b'*64+' 1 '+str(protocol.MAX_JAR+1)]
        for actor in (*protocol.USERS,'northtrade','nz','root'):
            for command in forbidden:
                with self.subTest(actor=actor,command=command),self.assertRaises(protocol.Denied):protocol.parse(command,actor)
        for actor in ('root','nz','northtrade'):
            with self.assertRaises(protocol.Denied):protocol.parse('nt-status',actor)

    def test_public_keys_cannot_supply_options_or_multiple_keys(self):
        self.assertEqual(protocol.public_key(key()+' ignored-comment'),key())
        self.assertIn('restrict,command="/usr/local/libexec/northtrade/gateway"',protocol.authorized_key(key()))
        for value in (key()+'\n'+key(2),'command="sh" '+key(),'ssh-rsa AAAA','ssh-ed25519 !!!'):
            with self.assertRaises(protocol.Denied):protocol.public_key(value)

    def test_exact_zero_argument_sudoers_validates_with_visudo(self):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/'sudoers';path.write_text(protocol.sudoers());path.chmod(0o440)
            result=subprocess.run(['visudo','-cf',str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
        for line in protocol.sudoers().splitlines():
            self.assertTrue(line.endswith('/operate ""'));self.assertNotIn('ALL)',line);self.assertNotIn('*',line)

    def test_ssh_managed_block_preserves_admin_config_and_is_repeatable(self):
        original='Port 22\nPasswordAuthentication no\nMatch User existing\n    PermitTTY yes\n'
        changed=provisioning.managed_ssh(original)
        self.assertTrue(changed.startswith(original.rstrip()))
        self.assertEqual(provisioning.managed_ssh(changed),changed)
        for directive in ('ForceCommand','DisableForwarding yes','PermitTTY no','PermitUserRC no','AuthorizedKeysCommand none'):
            self.assertIn(directive,changed)
        with self.assertRaises(RuntimeError):provisioning.managed_ssh(provisioning.BEGIN)

    def test_effective_ssh_policy_mismatch_fails_closed(self):
        with patch.object(provisioning,'ssh_effective',return_value={}):
            with self.assertRaisesRegex(RuntimeError,'policy mismatch'):provisioning.validate_ssh(protocol.CI_USER)

    def test_gateway_denies_before_any_sudo_process(self):
        with patch.object(gateway.pwd,'getpwuid',return_value=SimpleNamespace(pw_name=protocol.CI_USER)),patch.dict(os.environ,SSH_ORIGINAL_COMMAND='nt-config apply'),patch.object(gateway.subprocess,'Popen') as process:
            with self.assertRaises(protocol.Denied):gateway.main()
            process.assert_not_called()

    def test_gateway_invokes_only_fixed_zero_argument_sudo_with_framed_data(self):
        class Buffer(io.BytesIO):
            def close(self):self.saved=self.getvalue();super().close()
        sink=Buffer();process=SimpleNamespace(stdin=sink,wait=lambda:0)
        command='nt-upload '+'a'*40+' '+'b'*64+' 1 3'
        with patch.object(gateway.pwd,'getpwuid',return_value=SimpleNamespace(pw_name=protocol.CI_USER)),patch.dict(os.environ,SSH_ORIGINAL_COMMAND=command),patch.object(gateway.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(b'jar'))),patch.object(gateway.subprocess,'Popen',return_value=process) as invoked:
            self.assertEqual(gateway.main(),0)
        self.assertEqual(invoked.call_args.args[0],['/usr/bin/sudo','-n','/usr/local/libexec/northtrade/operate'])
        header,data=sink.saved.split(b'\n',1);self.assertEqual(json.loads(header),{'command':command});self.assertEqual(data,b'jar')

    def test_root_dispatcher_independently_denies_ci_configuration(self):
        for command in ('nt-config apply','nt-deploy '+'a'*32+' '+'b'*32,'sudo /bin/sh'):
            with patch.object(privileged,'trusted'),patch.object(privileged,'authorize'),patch.dict(os.environ,SUDO_USER=protocol.CI_USER),patch.object(privileged.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(json.dumps({'command':command}).encode()+b'\n'))),patch.object(privileged.subprocess,'run') as executed:
                with self.assertRaises(protocol.Denied):privileged.execute()
                executed.assert_not_called()

    def test_root_dispatcher_refuses_source_tree_as_trusted_install(self):
        with self.assertRaises(protocol.Denied):privileged.trusted()

    def test_upload_checksum_failure_cleans_data_without_execution(self):
        # Path regex is a production safety guard; temporary fixture has the same approved name.
        directory=privileged.new_upload()
        try:
            request={'size':3,'sha256':'0'*64,'commit':'a'*40,'ci_run_id':'1'}
            with patch.object(privileged,'new_upload',return_value=directory),patch.object(privileged.subprocess,'run') as executed:
                with self.assertRaises(protocol.Denied):privileged.upload(request,protocol.CI_USER,io.BytesIO(b'jar'))
                executed.assert_not_called()
            self.assertFalse(directory.exists())
        finally:
            if directory.exists():directory.rmdir()

    def test_tickets_are_identity_bound_expiring_and_single_use(self):
        record={'owner':protocol.CI_USER,'expires':0,'status':'uploaded'}
        for changes in ({'owner':protocol.LOCAL_USER},{'expires':0},{'expires':10**12,'status':'consumed'}):
            value=dict(record,**changes)
            with patch.object(privileged,'read_private',return_value=value),self.assertRaises(protocol.Denied):privileged.ticket('a'*32,protocol.CI_USER)

    def test_private_ssh_files_permissions_and_pinning_options(self):
        with tempfile.TemporaryDirectory() as work:
            private=Path(work)/'key';pin=Path(work)/'pin'
            for path in (private,pin):path.write_text('synthetic');path.chmod(0o600)
            # Transport validation checks metadata only; never reads private key contents.
            with patch.object(Path,'read_bytes',side_effect=AssertionError('unexpected key read')):
                options=staging_ssh.options(private,pin)
            self.assertIn('StrictHostKeyChecking=yes',options);self.assertIn('IdentitiesOnly=yes',options)
            self.assertIn('HostKeyAlgorithms=ssh-ed25519',options)
            private.chmod(0o644)
            with self.assertRaises(ValueError):staging_ssh.options(private,pin)

    def test_host_fingerprint_mismatch_never_writes_pin(self):
        with tempfile.TemporaryDirectory() as work:
            pin=Path(work)/'pin'
            responses=[SimpleNamespace(stdout=client.HOST+' '+key()+'\n'),SimpleNamespace(stdout='256 SHA256:'+'B'*43+' host (ED25519)')]
            with patch.object(client,'command',side_effect=responses),self.assertRaisesRegex(RuntimeError,'identity mismatch'):client.pin_host('SHA256:'+'A'*43,pin)
            self.assertFalse(pin.exists())

    def test_root_deploy_uses_only_installed_engine_and_consumes_ticket(self):
        with tempfile.TemporaryDirectory() as work:
            store=Path(work);identifier='a'*32;state=store/(identifier+'.json');state.write_text('{}')
            record={'commit':'b'*40,'sha256':'c'*64,'ci_run_id':'123','status':'uploaded'}
            directory=Path('/tmp/northtrade-upload.ABCDEFGH')
            with patch.object(privileged,'STORE',store),patch.object(privileged,'ticket',return_value=(directory,record)),patch.object(privileged,'atomic_json') as save,patch.object(privileged.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as invoked:
                self.assertEqual(privileged.deploy(identifier,protocol.CI_USER),0)
            self.assertEqual(save.call_args.args[1]['status'],'consumed')
            command=invoked.call_args.args[0]
            self.assertEqual(command[1],'/usr/local/libexec/northtrade/deploy-staging-backend-remote.sh')
            self.assertEqual(len(command),7)

    def test_root_deploy_refuses_ci_configuration_before_ticket_or_engine(self):
        with patch.object(privileged,'ticket') as ticket,patch.object(privileged.subprocess,'run') as invoked:
            with self.assertRaises(protocol.Denied):privileged.deploy('a'*32,protocol.CI_USER,'b'*32)
            ticket.assert_not_called();invoked.assert_not_called()

    def test_successful_upload_records_only_verified_data(self):
        directory=privileged.new_upload()
        data=b'synthetic JAR';request={'size':len(data),'sha256':hashlib.sha256(data).hexdigest(),'commit':'a'*40,'ci_run_id':'123'}
        try:
            with patch.object(privileged,'new_upload',return_value=directory),patch.object(privileged.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as invoked,patch.object(privileged,'atomic_json') as saved:
                result=privileged.upload(request,protocol.CI_USER,io.BytesIO(data))
            self.assertEqual(result['status'],'uploaded')
            self.assertEqual((directory/'app.jar').read_bytes(),data)
            self.assertEqual(saved.call_args.args[1]['owner'],protocol.CI_USER)
            self.assertIn('--check-only',invoked.call_args.args[0])
            self.assertEqual(invoked.call_args.args[0][1],'/usr/local/libexec/northtrade/deploy-staging-backend.sh')
        finally:
            (directory/'app.jar').unlink(missing_ok=True);directory.rmdir()

    def test_provisioning_enables_without_starting_application(self):
        source=Path(provisioning.__file__).read_text()
        self.assertIn("['systemctl','enable','northtrade.service']",source)
        self.assertNotIn("['systemctl','restart','northtrade.service']",source)
        self.assertIn('LOCK_EX|fcntl.LOCK_NB',source)


if __name__=='__main__':unittest.main()
