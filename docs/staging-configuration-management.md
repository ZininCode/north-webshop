# Private staging configuration management

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



Phase 3 configuration transactions are implemented. The operator confirms phase 4 restricted SSH
helpers and forbidden-operation checks passed live. Phase 5's [unified entry](unified-staging-deployment.md)
completed its first normal live deployment per operator report. That entry supplies the whole-
operation reservation; combined-env and config-only live scenarios remain unconfirmed. Follow the
logging/home-parent repair status in the unified guide rather than repeating initial provisioning.
No actual credentials were inspected or remote configuration changed in the phase 5 task.

## Local private configuration

The complete public template is [script/staging.env.example](../script/staging.env.example). It
contains the confirmed staging target/security settings, Google-only profile, synthetic catalogue
Flyway locations, schema validation and three **empty** credential fields. It is not a copy of the
private VPS file. Fill credentials privately from your own records; the agent does not retrieve them.

Create the actual file outside the repository, for example `/home/q/.config/northtrade/staging.env`,
and edit that external WSL file in IntelliJ IDEA. Use Linux-owned storage with mode 0600; the client
rejects group/world-readable files, symlinks, custom ACLs and files inside this repository. A Linux
home path avoids Windows-mounted filesystem permission differences. Save as UTF-8 without BOM.
Do not put the private file in artifacts/, a workflow artifact, Git, chat or application resources.
The staging.env filename is additionally Git-ignored as an accidental-copy safeguard; the example
is tracked separately and contains no credentials.

EnvironmentFile syntax is not shell syntax: no `export`, command substitution or variable expansion.
Use literal values and appropriate quoting/escaping; credentials containing special characters stay
private. Shared parsing/policy validation and native systemd validation are reused. Unknown variables,
loader/runtime injection, wrong DB targets, non-Google profiles, insecure cookies and disabling or
removing the synthetic/schema migration locations are rejected without printing values.

## Unified interfaces

The common [deploy-staging.sh entry point](unified-staging-deployment.md) is now implemented
locally. Its three modes reuse these interfaces; the new root helpers still require installation:

| Future mode | Phase 3 component |
| --- | --- |
| Normal deployment, no --env-file | Existing backend flow; no configuration helper/read/transfer/backup. `prepare_optional(None)` is a no-op. |
| Deployment with --env-file | Backend --upgrade --env-file integration; prepare configuration, then one coordinated stop/start with the application upgrade. |
| --env-file with --config-only | Standalone configuration manager; no artifact resolver, GitHub token, JAR upload or AWS access. |

Local validation only, once you have independently filled your private file:

```bash
bash script/manage-staging-config.sh --env-file /home/q/.config/northtrade/staging.env --config-only --check-only
```

After phase 4 provisioning and explicit execution approval, configuration-only operation will be:

```bash
bash script/manage-staging-config.sh --env-file /home/q/.config/northtrade/staging.env --config-only --yes
```

The default configuration identity is the future `northtrade-config` account on the known VPS.
--ssh-target can choose an administratively authorized identity. No personal sudo password is piped,
stored or requested: SSH uses the forced-command protocol, no PTY and independently pinned host keys.
The installed gateway invokes only its zero-argument sudo -n dispatcher. If authorization
or installed helpers are absent it stops. There is no fallback to executing client-uploaded root code.

For combined updates the backend entry point requires --restricted-ssh with --env-file and
--upgrade. The [phase 4 provisioning](staging-access-provisioning.md) implementation now supplies
the closed nt-config SSH protocol and fixed privileged dispatcher; it has not been installed remotely.
The legacy artifact transport retains personal sudo, without any new NOPASSWD grant. A configuration-authorized local identity must execute both components in a combined run;
the future CI identity is never allowed to replace configuration. Bootstrap/resume/explicit artifact
rollback retain their original scope; --env-file is accepted only with upgrade mode.

## Privileged boundary and files

Source remains in script/:

- manage-staging-config.sh / manage_staging_config.py: local policy validation and stdin-only transfer.
- staging-config-privileged.sh: future fixed-path `manage-config` executable, never run from an upload.
- staging_config.py: privileged transactions and configuration-only service coordination.
- staging-deployment-auth.example.json: illustrative roles only, not a permission grant.
- staging_backend_checks.py and backend_release.py: reused policy, native checks and migration state.

Later administrative provisioning must install trusted root-owned code under
`/usr/local/libexec/northtrade/`, including manage-config, staging_config.py and its two shared Python
modules. Its Python invocation uses -I/-B; the helper verifies the fixed installation path, root-owned
non-writable code and protected ancestors before accessing configuration. It accepts a closed action
set and fixed service/environment/backup targets, not arbitrary shell commands or file destinations.

A root-owned 0600 `/etc/northtrade/deployment-auth.json` identifies configuration_users and ci_users.
Configuration operations require the actual sudo caller to be allowed and not in ci_users, even if
someone accidentally lists the CI user in both roles. There is no implicit authorization for nz,
root or deployment users. The example allows northtrade-config to deploy/manage configuration and
northtrade-ci to deploy artifacts only. Actual accounts, keys, forced commands, sudoers installation
and permission-denial integration checks passed live per operator report in phase 4.
No new provisioning is part of phase 5; see the helper-only update requirement in the unified guide.

## Transaction behavior

1. The client reads only the explicitly supplied external private file, validates it locally and
   checks for concurrent edits. It sends a SHA-256-framed byte stream through SSH stdin, not SCP,
   arguments, shell environment or a local temporary copy. Neither the checksum nor values are logged.
2. The installed helper authorizes the caller before reading stdin. It verifies transfer integrity,
   validates candidate policy and native systemd EnvironmentFile interpretation, and tests application
   MySQL credentials/grant isolation through the existing bounded native probe. Readiness/OAuth
   credential presence are not proof that Google's provider accepts a new secret.
3. It verifies the current active release/migration baseline, then creates a root-only backup
   transaction at `/var/backups/northtrade/configurations/<id>/`: previous.env (0600), state.json
   (0600) and temporarily candidate.env (0600). Directories are 0700. Backup checksums and migration/
   release fingerprints stay inside protected state, never public logs. Existing backup bytes are
   retained; no private VPS configuration is copied back to the local computer.
4. Configuration-only operation holds the shared North Trade deployment/configuration locks across
   stop, installation, startup, readiness and recovery. It stops only northtrade.service and refuses
   replacement if the release, migration history or source environment changed during preparation.
5. It writes/fsyncs a temporary file beside staging.env and atomically replaces the target, setting
   root:root 0600. It always keeps SPRING_PROFILES_ACTIVE=google, both Flyway locations and the
   dedicated staging DB/account. No schema reset, seed re-import, credential rotation or account/order/
   stock update is performed. Byte-identical files already root:root 0600 are a no-op.
6. It starts North Trade, verifies bounded local/public status-only UP/no-store readiness and target
   Flyway compatibility, then commits the private configuration transaction. Unexpected migrations
   in a config-only operation fail verification. A successful config-only update has one stop/start.

For combined updates, preparation does not stop/start or replace the live configuration. The backend
transaction backs up the DB and stops the application, invokes activation before changing the current
release, then performs its existing single normal startup/health checks. It records startup/commit
and binds the configuration ID/fingerprints into its protected backend transaction. The configuration
child shares the parent's inherited locked fd 9 rather than unlocking/reacquiring the deployment lock;
standalone callers must acquire that lock normally. Arbitrary SSH callers cannot supply that root-only
inherited descriptor. A private backend transaction baseline is required for combined operations.

## Guarded rollback and cleanup

An update failure first stops North Trade. It restores previous.env only if the release, exact Flyway
history and current environment checksum match the transaction, no potentially started migrations
make rollback unsafe, and the previous MySQL credentials still pass the private native check. It
then restarts/verifies the previous configuration. Combined failure recovery restores configuration
before the backend helper attempts the previous release. Recovery success still returns failure for
the requested update. Unknown/unsafe recovery leaves the service stopped/unverified and retains the
protected backup/state; no database restore/repair or unverified secret rollback occurs.

If Google client credentials changed, automatic rollback is blocked because the helper cannot prove
old provider credentials remain valid without a real OAuth flow. After separately verifying that the
old Google credentials remain active, an authorized local operator can request guarded configuration
rollback with --rollback TRANSACTION_ID --previous-oauth-valid --yes. This assertion never skips DB,
release or migration safety checks. Configuration rollback does not itself roll back application
code; a combined failure involving changed provider credentials may require coordinated exceptional
maintenance. A later unrelated release/migration can make a stored configuration rollback unsafe.

Configuration-only changes can invalidate the phase 2 backend rollback environment fingerprint.
That is intentional: it must not silently combine an old deployment record with an independently
changed configuration. Restore/review the matching configuration first; whole-deployment recovery
coordination is implemented in the common entry point and durable VPS reservation. Explicit artifact rollback preserves current
configuration, and CI does not gain permission to restore historical secret files.

Transient files beside staging.env are removed in finally blocks, and prepared candidate copies are
removed on commit, abort, activation failure and handled update/recovery failures. The maintained
local file and intentional root-only previous.env backups are never deleted. An interrupted prepared
transaction can be explicitly aborted by ID. Prepared copies older than one hour, abandoned copies
from interrupted preparation, and redundant copies from applied/aborted transactions are cleaned on
the next authorized configuration operation or explicit --cleanup --yes. Cleanup never restores a
configuration or deletes a backup. SIGKILL/power loss cannot execute finally blocks; candidates remain
root-only until that cleanup. No cleanup timer or remote deletion was provisioned in this phase.

## Rotating real credentials is a separate operation

Changing staging.env does not change MySQL or Google credentials. Provision/rotate credentials at
the actual provider/database first, then deploy the corresponding private file, verify application
behavior (including Google login), and retire previous credentials only after the rollback window.
MySQL 8 supports controlled dual-password rotation where available and authorized; this script
neither changes passwords nor grants privileges. Keep the staging user's isolation unchanged.
Google client/secret changes require provider-side configuration and real login verification;
health checks alone are insufficient. If previous credentials were revoked, recovery must stop
rather than restoring a file that cannot work. Protect retained historical backups accordingly.

References: [systemd execution/EnvironmentFile semantics](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)
and [MySQL password management](https://dev.mysql.com/doc/refman/8.0/en/password-management.html).

## Local verification and remaining blockers

25 new tests passed using synthetic credentials only, actual temporary files/permissions/atomic replacement,
and mocked systemd/SSH/native database probes. They cover configuration-only and combined paths,
credential-preserving backups, one normal restart, rollback denial, CI authorization, lock inheritance,
transport redaction, candidate cleanup and stricter root:root 0600 native candidates over legacy 0640
sources. Existing backend deployment and migration-state tests cover unchanged no-env behavior.
80 deployment regressions and 12 backend release unit tests also passed. The previous optional
MySQL/Flyway integration test was not rerun: phase 3 adds no new SQL and uses mocked native/service
probes. No live credentials, configuration files, authentication tokens, VPS or AWS were accessed.

Live privileged/native validation, actual installed-helper authorization and staging update/rollback
exercises still need explicit execution approval; the operator confirms phase 4 authorization passed.
The unified deploy-staging.sh is implemented locally; the Actions workflow remains phase 6. These are its
reusable configuration interface, not either orchestration layer. Application artifacts were not
rebuilt, downloaded or deployed, and nothing was committed.

</details>
