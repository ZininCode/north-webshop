# Restricted staging SSH access

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



The operator confirms both restricted identities passed live authorization/forbidden-operation
verification, boot enablement succeeded and the helper-directory bug is repaired. Phase 4 is complete.
The first phase 5 [unified deployment](unified-staging-deployment.md) also completed per operator
report. Logging and home-parent follow-up repairs are prepared but not yet confirmed executed;
no new VPS changes are authorized by documentation upkeep. This is administrative setup, not an application deployment or workflow.

Identity-home parent follow-up: the operator confirms the parent is root:root 0700 while both homes
are root:root 0755. A [targeted0711 repair](unified-staging-deployment.md#targeted-logging-and-home-parent-repair)
is prepared; execution is unconfirmed. Mode 0711 supports known-path traversal without parent listing/writes; existing
forced commands, root-managed keys and sudo policy remain unchanged. Provisioning now sets 0711
explicitly despite umask 077. Helper-only installation still preserves directory modes; the separate
repair changes only this parent after strict metadata/contents/no-symlink checks.

## Historical gateway directory-mode repair (completed per operator report)

At the earlier failed initial attempt, the operator confirmed libexec/helper directories were
root:root 0700 and blocked traversal; CI authentication/root capabilities worked. That specific
helper-directory repair and subsequent authorization verification are now operator-confirmed
complete. The commands in this historical section are not a pending instruction to repeat it.

Provisioning now explicitly fchmods the two helper directories to 0755 after checking ownership,
file type and absence of group/world write access. Directory descriptors use O_DIRECTORY and
O_NOFOLLOW; root:root ownership is required and unchanged. Other ancestors are validated without
changing their modes. Six focused tests cover umask077, retained0700 modes, symlinks, ownership,
writable directories and shared-parent contents. No unrelated tests were repeated.

From the WSL project directory, repair only these two existing paths:

```bash
python3 script/repair_staging_helper_permissions.py
```

This uses the existing pinned host identity and nz SSH with personal interactive sudo. It validates
ancestors and opens both targets without following symlinks, checks both are root:root directories
currently0700 or0755 **before changing either**, then sets only their modes to0755, child first.
There is no recursive chmod/chown, policy edit, key regeneration, provisioning, service restart,
application deployment, configuration/database access or remote script upload. The agent has not
executed the repair. After success, rerun the existing authorization verifier.

Changing a private shared parent to0755 permits traversal/listing and could expose unrelated
world-readable entries even though their own modes remain unchanged. Both provisioning and repair
therefore refuse to expand a private libexec parent if it contains entries other than northtrade.
That case requires a targeted review of those entries before any shared-parent mode change; no
contents are inspected, printed or altered automatically. An already0755 shared parent is retained
without changing any unrelated entry.

## Local key usage (does not explain the CI failure)

The operator reported the generic verification failure after successful provisioning. The old
catch-all concealed which identity/stage failed, so it cannot establish that the local key caused
that particular run. SSH uses BatchMode=yes and IdentitiesOnly=yes: the matching selected encrypted
local key can be used through ssh-agent, but SSH cannot prompt to unlock it. The unencrypted CI key
does not require an agent. These authentication restrictions are unchanged.

In the same WSL terminal, with an agent running, load the existing local key:

```bash
ssh-add ~/.ssh/northtrade-staging-local
```

If ssh-add reports that no agent is available, first run `eval "$(ssh-agent -s)"`, then ssh-add.
Enter the passphrase directly at ssh-add's hidden prompt; do not put it in arguments or scripts.
Rerun the same verification command from step 3. It now reports the identity, verification stage
and a sanitized reason, without echoing remote stdout/stderr. A failure before the local-identity
stage is not explained by that key's passphrase. Host pinning, BatchMode, forced commands, sudo
rules and server permissions are unchanged. Ten focused synthetic verifier tests pass; no live
SSH/agent inspection, provisioning, VPS mutation or unrelated tests were performed for this fix.

## Authorization boundary

| Identity | Approved operations | Forbidden operations |
| --- | --- | --- |
| northtrade-ci | Upload checked JAR data, deploy/rollback North Trade using existing migration safeguards, read minimal status | Configuration replacement/rollback, shell, arbitrary sudo, SCP/SFTP, forwarding, PTY |
| northtrade-config | Same deployment operations plus validated configuration transactions | Shell, arbitrary sudo, arbitrary paths/services, SCP/SFTP, forwarding, PTY |

Both accounts have separate Ed25519 keys, unusable password hashes, no supplementary groups and
root-owned homes. They do not share ownership with root or the application user. Their login shell
and both SSH ForceCommand and authorized-key command point to a root-owned closed gateway.
Only plain Ed25519 user keys are accepted; inherited certificate authorities cannot authorize a
certificate instead. Managed authorized keys are outside user homes and writable only by root.

The gateway parses SSH_ORIGINAL_COMMAND without shell evaluation. The only NOPASSWD command is
`/usr/local/libexec/northtrade/operate` **with zero arguments**, NOSETENV, as root. The root dispatcher
independently authenticates SUDO_USER and parses the same closed protocol. It runs with a clean
environment and isolated Python imports. There are no sudo grants for bash, Python, systemctl,
install, uploaded scripts or manage-config itself. Fixed helpers and ancestors must be root-owned
and not writable by either identity. CI configuration requests are rejected at both boundaries.

Binary JAR data travels over pinned SSH stdin with size and SHA-256 verification. A root-only,
identity-bound, expiring, single-use ticket selects the upload; clients cannot choose privileged
paths. Executable Spring Boot JAR validation and existing release/checksum/backup/Flyway/health/
rollback logic are reused. The installed backend engine loads **installed** validators and release
helpers, never helper code from an upload. JAR application code runs under northtrade, not root.
The deployment identity is trusted to publish application code: that code necessarily has the
application's runtime privileges, including access to its own database. This is not a sandbox for
untrusted application releases. GitHub provenance is verified by the existing artifact resolver;
the VPS checks the supplied artifact digest, not a new independent GitHub attestation.

Configuration travels as the existing checksum-framed stdin payload, only for northtrade-config.
No configuration is returned to the caller. Protected backups, native systemd validation, narrow
variable policy, cleanup and guarded rollback remain unchanged. Omitting --env-file preserves VPS
configuration. Existing deployment/configuration locking also applies across both SSH identities;
provisioning takes the same lock. No SNPVars paths, database or service operations are authorized.
AWS credentials and frontend permissions are separate later work, not granted by these accounts.

## Confirmed sudo-format fix and safe retry

The operator's sudo 1.9.15p5 diagnostic confirmed native `NOSETENV: NOPASSWD:` ordering,
wrapped commands and the exact empty-argument restriction. SSH bytes and sudo-fragment absence
matched the backup; both restored syntax checks passed. SSH reload and boot enablement had not
been reached. These are operator-reported VPS observations, not a new agent remote inspection.

The validator now normalizes wrapping and compares the entire C-locale command section against
one exact permission rule. Either order of the two required tags is accepted; root is the only
execution identity, `/usr/local/libexec/northtrade/operate` the only command, and `""` the required
argument restriction. Missing/duplicate/weaker tags, extra commands or grants, alternate paths,
arguments and run-as users/groups are rejected. The generated sudoers security rules are unchanged.
Unknown listing structures still fail closed with sanitized errors.

A retry no longer requires the final completion marker for retained accounts. Before replacing
installed helper code, it checks each retained account's exact shell/home, distinct root/application
ownership, dedicated primary group, absence of supplementary groups and locked-password status
(no password hashes read). Root-owned protected homes, gateway shell, exact authorization policy
and canonical forced-command public-key files must match the intended setup. Existing valid keys
and authorization policy are not rewritten; existing account passwords are not reset. Mismatches
stop before helper replacement rather than taking over accounts or rotating keys.

Use the same existing public keys and independently verified host fingerprint as the first attempt:

```bash
bash script/provision-staging-access.sh --ci-public-key ~/.ssh/northtrade-staging-ci.pub --local-public-key ~/.ssh/northtrade-staging-local.pub --host-key-sha256 'SHA256:YOUR_PREVIOUSLY_VERIFIED_FINGERPRINT' --yes
```

17 focused regression tests passed, including both native tag orders, native cvtsudoers wrapping,
extra-grant and argument rejection, both retained identities without a completion marker, wrong
keys/roles/ownership, symlinks, unlocked passwords and supplemental groups. No unrelated tests or
remote diagnostics were repeated. The corrected provisioning has not been executed remotely.
After operator provisioning, run the read-only verification in step 3 below before closing admin
recovery access. No key regeneration, application restart/deployment or credential changes are
part of this fix. The targeted diagnose-staging-access.sh remains available, but its investigations
are complete for this confirmed failure and do not need repeating before this retry.

## Initial operator steps

Do not run these until you intend to provision the VPS. Keep your existing administrative access
available throughout setup and until the read-only verification succeeds.

1. Generate two keys **outside the repository**, in your WSL terminal:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/northtrade-staging-ci -N '' -C northtrade-staging-ci
ssh-keygen -t ed25519 -f ~/.ssh/northtrade-staging-local -C northtrade-staging-local
ssh-add ~/.ssh/northtrade-staging-local
```

The local key can have a passphrase; load it into your SSH agent for BatchMode clients. The CI key
is dedicated to future GitHub Actions; retain it privately until that workflow is implemented.
Do not overwrite existing keys. Never paste private keys into chat or put them in the repository.
The scripts inspect private-key file metadata only; SSH itself uses the key. Keys and the dedicated
known_hosts file must be owned by your WSL user, mode 0600. No application secrets are needed.

2. Independently verify the VPS **Ed25519 host fingerprint** using the provider console or an
already authenticated trusted channel. On that console the public-key command is:

```bash
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub -E sha256
```

Do not accept an unverified ssh-keyscan result as proof of host identity. Substitute that verified
`SHA256:...` fingerprint in the single provisioning command below, from the project directory:

```bash
bash script/provision-staging-access.sh --ci-public-key ~/.ssh/northtrade-staging-ci.pub --local-public-key ~/.ssh/northtrade-staging-local.pub --host-key-sha256 'SHA256:YOUR_VERIFIED_FINGERPRINT' --yes
```

The existing nz administrative SSH authentication must already work. The script compares a scanned
key to the independent fingerprint, creates `~/.ssh/northtrade-staging-known_hosts` (0600), pins SSH
and SCP to it, transfers only reviewed helper code/public keys, verifies transferred checksums,
and invokes one administrative provisioning program with your **interactive sudo** in the SSH
terminal. There is no password collection or sudo bypass. Optional --check-only validates arguments
and public keys locally without network or file changes. --known-hosts supports another external path.

Provisioning installs fixed helpers under `/usr/local/libexec/northtrade`, a root-only authorization
policy at `/etc/northtrade/deployment-auth.json`, root-only ticket state, managed public keys,
two dedicated accounts, `/etc/sudoers.d/northtrade-deployment`, and a scoped managed Match block at
the end of sshd_config. It validates complete sudoers with visudo, rejects broader effective sudo
rights, runs server sshd -t and per-user sshd -T, checks administrator effective SSH settings remain
unchanged, then **reloads ssh.service**. It does not weaken inherited rules to make authentication
work. Existing incompatible SSH rules cause a stop for administrative review.

It runs `systemctl enable northtrade.service` **without --now**, verifies enablement and unchanged
ActiveState, and does not start/restart the app. Actual startup after reboot requires a later
operator-controlled reboot; none is performed here. Administrative backups are retained under
`/var/backups/northtrade/access-<UTC timestamp>/`. SSH/sudo files are restored if their validation or
reload fails. Account/helper installation is not an all-or-nothing transaction: a failure can leave
those new files/accounts for review. Do not delete/recreate accounts or broadly grant sudo to force
success. A same-second repeat or mismatched retained account is deliberately rejected. Initial
administrative bundle files contain code/public keys only; the reported remote temporary directory
may be retained for review. No runtime configuration or database is read by provisioning.

3. Before closing administrative recovery access, run read-only authorization checks:

```bash
bash script/verify-staging-access.sh --ci-key ~/.ssh/northtrade-staging-ci --local-key ~/.ssh/northtrade-staging-local --known-hosts ~/.ssh/northtrade-staging-known_hosts
```

This checks both actual key logins, role capabilities, enabled boot status and explicit denials for
shell/sudo/SCP/SFTP/path injection/unrelated-service commands and CI configuration requests. It
never deploys or modifies configuration. Positive deployment/configuration transactions are covered
locally with synthetic tests; live mutation is a later separately authorized step. If these checks
fail, retain nz access and review rather than weakening SSH or sudo rules.

## Routine usage after provisioning

The existing backend script opts into the restricted protocol with --restricted-ssh; the legacy
personal-sudo first-deployment path is preserved, without any new passwordless grant to that path.
For a verified CI ZIP and its run ID:

```bash
bash script/deploy-staging-backend.sh --restricted-ssh --upgrade --ci-run-id 46494995206 --yes temp/backend-2b6783b5761420cd810bc0103a3209fc15ada3f8.zip
```

Default restricted identity/key/pin: northtrade-config@vmi3456682.contaboserver.net,
~/.ssh/northtrade-staging-local, ~/.ssh/northtrade-staging-known_hosts. Override with --ssh-target,
--ssh-key and --known-hosts (or NORTHTRADE_SSH_KEY / NORTHTRADE_KNOWN_HOSTS). CI will select
northtrade-ci and its separate key explicitly. --rollback retains migration-compatibility gates.
Add --env-file to restricted --upgrade for one coordinated backend restart; CI cannot do this.
For configuration only:

```bash
bash script/manage-staging-config.sh --env-file ~/.config/northtrade/staging.env --config-only --yes
```

The unified entry point is implemented locally in phase 5; workflow_dispatch CD remains phase 6. Initial setup, key rotation
and trusted-helper updates require the existing administrator; neither deployment account can
update its own authorization or trusted helpers.

## Local verification and remaining live checks

Original phase 4 verification (historical, not repeated for the sudo fix): 19 restricted
authorization/transport tests, 25 configuration tests, 80 deployment regressions and
12 backend release unit tests pass. The opt-in actual MySQL/Flyway test was skipped: no database
logic changed. Local visudo accepted the exact two zero-argument rules. Shell syntax and Python
compilation checks pass. This environment has no sshd binary; actual sshd syntax/effective-policy
checks are therefore built into provisioning and still need execution on the VPS. The operator subsequently confirmed restricted-key login/denials, corrected provisioning and
boot enablement. Only the later logging/home-parent follow-ups remain awaiting execution reports. The operator-reported interrupted provisioning/rollback is recorded above. Existing
application artifacts were not rebuilt.

</details>
