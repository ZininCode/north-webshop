# Simplified manual native deployment

The simplified manual native route is accepted after Steps 1–6: installation, role confinement,
live trial, previous-pair rollback and final operator protected-file/Google/frontend sign-off passed.
Last verified baseline: 783546a / CI 46966168058. Step 7 retirement is complete: obsolete local files
and the exclusive VPS helpers, legacy keys and sudo rule are removed and access/health verified.
The [Step 7 record](#step-7-legacy-retirement--complete) owns scope and dated evidence.
Historical legacy runbooks remain for evidence only; do not invoke or reinstall their removed code.
Docker/Kubernetes delivery and GHCR publishing are separate completed tracks. Main is active;
feature/docker is retained. No remote check or operation in this documentation audit.
Source publication does not deploy or change the recorded native baseline.

## Architecture and scope

```text
successful main CI run -> gh download -> retained backend/frontend pair
                                           |
                         SFTP -> private upload -> systemd release job
                                           |          |
                                           |   versioned JAR -> current symlink
                                           |          |
                                           |   existing northtrade.service / MySQL
                                           |
                         AWS CLI -> existing S3 / CloudFront frontend
```

Keep the existing native application: https://trade.northgenetics.org, backend loopback 8082,
service user northtrade, database northtrade_staging, S3 northtrade-staging-frontend in eu-north-1,
and distribution E3B0X342PJH2DX. Neither Docker's databases/volumes nor SNPVars participate.
The existing service keeps /opt/northtrade/current/app.jar and /etc/northtrade/staging.env.
Candidate JARs live in /opt/northtrade-simple/releases/FULL_SHA; root-only records and backups live
in /var/lib/northtrade-simple and /var/backups/northtrade-simple. No database is created or reset.

The manual process uses Bash, gh, OpenSSH/SFTP, sha256sum, tar/unzip, curl, flock, systemd,
MySQL client tools and AWS CLI. There is no operational Python in the replacement. Existing small
admin-promotion helpers remain separate and require an explicitly identified account.

The replacement deliberately retires custom upload/SSH protocols, durable cross-system reservations,
resumable/paired recovery, configuration transactions, automatic "latest" run selection (the
single-command wrapper only maps an explicit SHA to its run), custom Flyway CRC
validation, infrastructure policy/grant parsers and first-deployment diagnostics/repair commands.
Their old implementations were retired in Step 7; historical runbooks/Git history preserve evidence.
They are not replacement requirements.
Specialized catalogue reinitialization is not part of routine deployment. Preserve existing catalogue
and the current Flyway locations; no reseeding or data restoration is authorized.

## Manual commands after approved installation

Installation and acceptance are complete. The commands below apply to separately authorized future
releases; do not repeat the completed trial or rollback as part of retirement.

### Single command (from 7 December 2026)

After the [CI run](ci.md) for the chosen commit has passed on main, from the repository root in WSL:

```bash
bash script/deploy-native.sh            # current Git HEAD
bash script/deploy-native.sh FULL_SHA   # a specific (older) version
```

The [wrapper](../script/deploy-native.sh) adds no deployment logic; it runs the steps below:

1. Uses the given full 40-character lowercase SHA, or the current Git HEAD when none is given,
   and prints it; there is no "latest successful run" selection.
2. If `artifacts/native/release-FULL_SHA` already exists, reuses it without GitHub: it requires
   `COMMIT` to equal the SHA and a numeric `RUN_ID`, verifies the backend checksum and runs the
   full frontend archive check. A mismatch stops before any upload. This covers retrying a
   partial deployment and redeploying after the 7-day CI artifact expiry.
3. Otherwise finds the newest successful `ci.yml` run on main for exactly that SHA with one
   `gh api` call, then calls `artifacts.sh` (which re-checks the run's repository, workflow,
   branch, event, result and SHA, and verifies checksums) into a temporary
   `artifacts/native/.download-FULL_SHA` folder, renamed only when complete.
4. Calls `deploy.sh deploy` on the folder (frontend check, backend checksum, upload, server
   release with backup/health/guarded rollback, AWS publication and public checks).

`AWS_PROFILE` defaults to `northtrade-staging`; set it to use another operator profile.
Rollback is unchanged and uses the retained previous folder (below).
Agent-run validation on 7 December 2026: Bash syntax, shellcheck, and synthetic runs with stubbed
gh/sftp/ssh/aws (bad SHA, no CI run, interrupted download, fresh download, reuse without gh,
tampered JAR, tampered frontend archive, folder for another commit, missing RUN_ID): every failure
stopped before any upload, and valid pairs reached the stubbed upload. The run lookup query,
checked against GitHub's public API, returns exactly run 47885157673 for e4946d7. Existing 19
native tests passed. No live deployment.

### Individual steps

Local prerequisites: gh authentication with repository/Actions read access, operator AWS credentials
scoped to this bucket/distribution, and the two dedicated SSH aliases in
[ssh.config.example](../script/native/config/ssh.config.example). Keep artifacts outside Git, use
one artifact store/operator, and run unprivileged. No runtime credentials go into shell arguments,
artifacts or frontend files. The scripts do not build application binaries.

The wrapper runs these; they remain usable on their own, for example for rollback.

```bash
# Explicit successful main CI run, new directory; replace RUN_ID with the reviewed numeric ID.
bash script/native/artifacts.sh RUN_ID artifacts/native/RELEASE
bash script/native/frontend.sh --check artifacts/native/RELEASE
bash script/native/deploy.sh deploy artifacts/native/RELEASE

# Select the retained pair matching the server's recorded previous release.
bash script/native/deploy.sh rollback artifacts/native/PREVIOUS_RELEASE
```

The artifact selector checks repository, workflow path, branch, event, successful completion and
full SHA through gh. Both artifacts come from that run and their manifests are checked. Checksums
identify downloaded bytes, not independent signatures. Keep the candidate and previous pair locally:
CI artifacts expire after seven days. The backend upload contains only app.jar, SHA256SUMS and RUN_ID;
no environment, database data or executable deployment script is transferred.

Deployment preflights the frontend archive before SSH. The server verifies the backend checksum,
retains a protected database backup, atomically replaces the current symlink on its own filesystem,
restarts only northtrade.service, and checks local/public JSON status UP. Assets upload before HTML;
HTML gets no-cache, Vite-hashed assets immutable caching, other files a short cache. No S3 deletion.
CloudFront invalidation is awaited; the public HTML must match and public backend health must pass.

## Security and rollback boundaries

- Separate new upload/control accounts: SFTP chroot for uploads; forced, root-owned control command
  for deploy/rollback FULL_SHA only. No shell, forwarding, arbitrary paths or arbitrary sudo commands.
- Root-owned installed code is independent of the upload area. The release helper reads upload data
  as the upload user, snapshots it privately, verifies checksums, and installs the JAR root:northtrade
  read-only. The app still executes as northtrade, never root. No archive is extracted as root.
- Root-owned runtime configuration is unchanged. Deployment does not parse/source it, print it,
  transfer it or manage credential rotation. Configuration changes are separate admin maintenance.
- systemd supervises the release job across SSH disconnects; a server flock serializes backend changes.
  The operator-store flock does not serialize different machines or direct AWS CLI writes. Use one
  routine operator/store; no concurrent manual/frontend publishers or old framework operations.
- Rollback is only to the recorded previous JAR/pair, with its checksum verified. Automatic backend
  recovery is allowed only for identical packaged SQL migration contents, unchanged runtime env and
  unchanged Flyway history. SQL file SHA comparisons do not reimplement Flyway checksums; Spring's
  existing Flyway integration validates/migrates on startup. Include all packaged db SQL in comparison.
- Any migration-content/config/history change blocks automatic recovery and ordinary rollback.
  A changed-migration release can be deployed, but failure requires administrator review/forward fix.
  MySQL DDL may persist even when migration fails; never automatically restore a dump or run repair.
- A failed frontend publication leaves an explicit partial deployment. Retry deploy with the same
  healthy current backend to republish frontend, or roll back to the recorded previous pair if eligible.
  An already-active rollback target is a health-checked no-op so frontend rollback can be retried.

There is no distributed transaction, automatic database rollback or automatic crash recovery. A job
interrupted during activation, a stale /opt/northtrade/current.native-new link, a failed migration, or
an already-attempted unsuccessful release needs inspection rather than blind replay. Retain backups
and releases; cleanup is deliberate administrator maintenance, not a new retention subsystem.
After SSH failure, do not immediately publish frontend or start another release. On the VPS inspect:

```bash
systemctl status northtrade-release@FULL_SHA.service
journalctl -u northtrade-release@FULL_SHA.service
# For rollback, use northtrade-rollback@FULL_SHA.service instead.
```

These are operator/admin diagnostics, not extra capabilities granted to deployment keys. Keep private
journal output private. Successful backups do not establish restore-tested recovery. Application
rollback cannot recover customer writes or reverse schema changes.

<details>
<summary>Completed Steps 1–7: installation, acceptance and retirement evidence (do not replay)</summary>

## Verified baseline — Step 1 complete

Historical acceptance record below: setup/trial/rollback commands are retained for provenance,
not instructions to repeat them. Current operation uses the manual commands above.

Recorded 4 December 2026. **Steps 1–7 complete.**
The following table describes the Step 1 baseline before subsequent installation/trial/rollback.

The operator supplied the privileged read-only results below. The agent compared them with retained
artifacts and earlier agent-run SSH/AWS/public HTTP checks; no new privileged remote execution is implied.

| Baseline item | Verified value |
| --- | --- |
| Baseline release at Step 1 | `/opt/northtrade/releases/783546ae3a05ccc97179287615b441801e80bcc8` |
| Baseline CI | [46966168058](https://github.com/ZininCode/north-webshop/actions/runs/46966168058), commit `783546ae3a05ccc97179287615b441801e80bcc8` |
| Live and retained baseline JAR SHA-256 | `4a13f2564703ddf3741edef595e393e37a34ffa816395935cfc494988ea33b11` |
| Existing environment file SHA-256 | `690b7f66b817bad46c53c1dda90fb550ae4cda9bdec72040f80a9cac3a4b3fff` |
| Release directory permissions | `/opt/northtrade/releases` root:northtrade 0750 |
| Active JAR permissions | root:northtrade 0440 |
| Environment permissions | `/etc/northtrade/staging.env` root:root 0600; preserve unchanged |

The environment fingerprint records file identity only; no credential values were inspected or recorded.
The successful `northtrade_staging` Flyway history supplied by the operator is:

| Rank | Version | Script | Flyway checksum | Success |
| ---: | --- | --- | ---: | ---: |
| 1 | 1 | V1__catalogue.sql | 1192406079 | 1 |
| 2 | 2 | V2__accounts_orders.sql | 1338865167 | 1 |
| 3 | NULL | R__synthetic_catalogue.sql | -2131198566 | 1 |

Retain `artifacts/ci-46966168058-attempt-1/` as the rollback baseline and
`artifacts/ci-46494995206-attempt-1/` as the trial pair. Both backend/frontend ZIPs and internal
payload checksums passed; ZIP hashes match GitHub's artifact digests. Fresh read-only GitHub REST
queries using curl confirmed both runs completed successfully on main from `.github/workflows/ci.yml`,
with push events and source repository ZininCode/north-webshop. All four artifacts were unexpired
at inspection; trial artifacts expire 7 December and baseline artifacts 9 December. Keep local copies.

The selected trial is [CI run 46494995206](https://github.com/ZininCode/north-webshop/actions/runs/46494995206),
commit `2b6783b5761420cd810bc0103a3209fc15ada3f8`. Its JAR SHA-256 is
`9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f`.
Packaged SQL migrations and application properties are byte-identical between the two releases;
backend source is unchanged. Combined with the matching active baseline JAR and successful history,
this establishes migration compatibility for the trial without recreating Flyway's checksum algorithm.
The trial temporarily restores older frontend UI; rollback returns the current baseline UI. It is
a controlled distinct-release trial, not a feature upgrade or a completed rollback exercise.

Agent-run read-only checks confirmed baseline frontend metadata in both legacy state and S3, and
public HTML matched its artifact. Local/public health returned UP; northtrade.service is enabled,
running as northtrade:northtrade with working directory /var/lib/northtrade and the mandatory env
file. MySQL is active. Legacy status returned `active: null` while acquiring its shared lock;
no conflicting legacy operation was active at that check. Recheck before the future live trial.

Reuse administrator SSH access and the verified host pin, northtrade user/group, existing runtime
credentials/configuration, MySQL, application service, Caddy, S3 and CloudFront. Use the existing
`northtrade-staging` AWS profile: metadata reads succeeded, whereas the default profile returned 403.
Deployment write permissions were not exercised. Legacy helper/identity directories remain intact;
the identity parent is already root:root 0711, so do not repeat its historical repair.

All new replacement namespaces and upload/control accounts were absent at Step 1 inspection.
Step 2 subsequently installed unzip/directories; Step 3 configured the restricted accounts as recorded below.
Existing Bash/curl/flock/MySQL/systemd/install/tar tools are available. Local gh is unavailable;
curl resolved CI provenance, and gh setup is needed before
using artifacts.sh for future downloads, not for Step 2 installation using reviewed local files.
Real restricted access, deployment, backup and rollback acceptance still belong to later steps.

## Step 2 installation — complete

Step 2 is approved. The agent created `/tmp/northtrade-simple-stage.7GjaVC30` (nz:nz 0700) via
the existing pinned administrative SSH access and transferred only release.sh, control.sh and the
two systemd templates. Remote SHA-256 values match the reviewed local files; Bash syntax checks
passed for both helpers. All installation destinations were absent during preflight. The native
application remained active/running with MainPID 1391559 before and after transfer.

Interactive sudo required operator execution. The operator supplied successful output for package
installation, root-owned helpers/directories/templates, systemd verification, daemon-reload and cmp
checks. Unzip 6.0-28ubuntu4.1 was installed; zero existing packages were upgraded. Needrestart reported
service restarts deferred; its pending-kernel notice did not trigger a reboot or maintenance action.

The agent then independently checked installed hashes/modes, unzip availability, both templates as
static, zero loaded release/rollback instances, and the unchanged app PID 1391559 (active/running).
A non-root systemd-analyze verify returned zero with a read-permission warning for an unrelated
protected timer; no permissions were changed. The operator's privileged verification showed no
error. Step 2 is complete. Inbox remains root:root 0700. No jobs, application restarts, SSH/access
changes, database/AWS operations or legacy disablement were part of this installation.

The commands below are the completed installation record, **not pending work to repeat**. Step 3
requires separate approval. Temporary staging may be cleaned later; installed files are authoritative.

From WSL, open the established administrative connection:

```bash
ssh -t -i "$HOME/.ssh/id_ed25519" \
  -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes \
  -o "UserKnownHostsFile=$HOME/.ssh/northtrade-staging-known_hosts" \
  -o GlobalKnownHostsFile=/dev/null -o HostKeyAlgorithms=ssh-ed25519 \
  nz@vmi3456682.contaboserver.net
```

The following block was executed by the operator. It installed inactive templates without starting jobs.
NEEDRESTART_MODE=l is documented by the installed needrestart manual as list-only, preventing
automatic service restarts during package installation.

```bash
(
set -e
cd /tmp/northtrade-simple-stage.7GjaVC30
sha256sum --check <<'SHA256'
1b17c698d06e6270a34d04ab34e80a9162cbbaa48bb3ade6b3a2df407dbf9193  release.sh
07b791cab5c230ba170b6d7188835572188e27471caaf2802e59f0aa8fedbf88  control.sh
96e72d717c04078292c70fd062c84400b099ff0a7ae8f2b10161e5feeb2c2ecb  northtrade-release@.service
159d7f3f051488d04079c82e70c56f4faf72031787727b3417ee7811148e680e  northtrade-rollback@.service
SHA256
sudo -v
sudo apt-get update
sudo env NEEDRESTART_MODE=l apt-get install --no-install-recommends unzip
sudo install -d -o root -g root -m 0755 \
  /usr/local/libexec/northtrade-simple /opt/northtrade-simple \
  /opt/northtrade-simple/releases /var/lib/northtrade-simple-upload
sudo install -d -o root -g root -m 0700 \
  /var/lib/northtrade-simple /var/backups/northtrade-simple \
  /var/lib/northtrade-simple-upload/inbox
sudo install -o root -g root -m 0755 \
  release.sh control.sh /usr/local/libexec/northtrade-simple/
sudo install -o root -g root -m 0644 \
  northtrade-release@.service northtrade-rollback@.service /etc/systemd/system/
sudo systemd-analyze verify \
  /etc/systemd/system/northtrade-release@.service \
  /etc/systemd/system/northtrade-rollback@.service
sudo systemctl daemon-reload
sudo stat -c '%n %U:%G %a' \
  /usr/local/libexec/northtrade-simple /usr/local/libexec/northtrade-simple/*.sh \
  /opt/northtrade-simple /opt/northtrade-simple/releases \
  /var/lib/northtrade-simple /var/backups/northtrade-simple \
  /var/lib/northtrade-simple-upload /var/lib/northtrade-simple-upload/inbox \
  /etc/systemd/system/northtrade-release@.service \
  /etc/systemd/system/northtrade-rollback@.service
command -v unzip
systemctl show northtrade.service -p ActiveState -p SubState -p MainPID
systemctl list-units --all --no-pager 'northtrade-release@*.service' 'northtrade-rollback@*.service'
)
```

Verified owners are root:root; directories/scripts are 0755 except private state/backups/inbox
0700 and unit files 0644. The native app stayed active/running with the same PID. Step 3 subsequently
configured the restricted roles and assigned only inbox ownership, as recorded below. Legacy access
and runtime credentials stayed unchanged. No release/rollback jobs were started.

## Step 3 access — complete

Step 3 is installed/verified. Operator execution validated the SSH/sudo candidate, preserved
identical effective policies for nz/northtrade-ci/northtrade-config, installed the scoped rules and
reloaded SSH. Both passwords are locked and each account has only its primary group:

| Account | UID:GID | Access |
| --- | --- | --- |
| northtrade-upload | 994:984 | SFTP chroot; inbox owner; no sudo grant |
| northtrade-release | 993:983 | Fixed control command; only the two NOPASSWD/NOSETENV systemctl-start grants |

Operator output confirms root-owned SSH/public-key files 0644, public-key directory 0755, sudo
snippet 0440, unchanged root:root 0755 chroot and only inbox owned by northtrade-upload (0700).
Agent read-only checks independently confirm fresh administrator login, account IDs, installed SSH
hash/public fingerprints, visible ownership/modes, unchanged native PID 1391559 (active/running),
SSH PID 1391453 active, and zero loaded release/rollback instances. No role-key confinement probes,
deployment jobs, app restarts, database/AWS changes or legacy disablement occurred during Step 3.

The initial unrelated sudoers mode blocker was corrected by the operator (/etc/sudoers.d/zinin,
0640 to 0440); all files then passed validation. On successful resumption, the final STOP was a
false positive in the agent-provided check: a bare `sudo -l -U northtrade-upload` returned success
while explicitly stating that the user is not allowed to run sudo. Listing status alone is not a
permission test. The complete effective listing denied upload sudo and showed only the two expected
control grants. No permission repair, rollback or installation rerun is needed. The documented
procedure below removes that faulty conditional rather than adding a custom policy parser.

The agent created dedicated passphrase-free Ed25519 keys under the local ~/.ssh directory (0600,
no existing key overwritten), because these roles use BatchMode without an agent. Private keys
remain local; only public keys were uploaded. Local aliases are in ~/.ssh/northtrade-native.conf,
included by the newly created 0600 ~/.ssh/config. Before/after ssh -G output for administrator nz
was identical. The alias configuration parsed successfully.

| Role | Local private key | Public fingerprint |
| --- | --- | --- |
| Upload | ~/.ssh/northtrade-native-upload | SHA256:eNZrj/InLfi3GoO1StTAlSsUilTYOFJ6bWuECed4Mxs |
| Control | ~/.ssh/northtrade-native-control | SHA256:yq76CCrodpJfK2WulUAxHkwQdbmQqcRBZBaptoXTnXg |

Only public authorized-key files (with restrict) and two configuration snippets were staged at
/tmp/northtrade-simple-access.VmegpX3g, nz:nz 0700; installed files are now authoritative.
Remote hashes/fingerprints match local inputs.
The SSH example explicitly requires plain Ed25519 public-key authentication, disables external
key commands/user RC hooks and constrains each role. Sudo grants have NOSETENV. These are ten
additional SSH configuration lines, not new deployment functionality; repository footprint is now
724 replacement lines plus 140 retained helpers = 864, still within the approved budget.

Preparation validation: 19 focused native tests passed and the sudo snippet parsed locally (known
sandbox owner warning). Root server validation and activation subsequently passed per operator
output, with agent read-only confirmation as above. No application deployment has occurred.

### Completed Step 3 procedure — do not rerun

The block below records the installation with the faulty final conditional corrected. Existing-account
checks will now stop it; it is not pending work. Step 4 was subsequently verified as recorded below.

Use the existing administrator VPS terminal and **keep it open after reload**. The block below
creates only the two new accounts, changes only inbox ownership, validates an SSH candidate and
compares nz plus both legacy identities before activation. It adds a scoped Include at the end
of the main SSH configuration; it does not replace existing Match rules. Root-managed public-key
files are 0644 so sshd can read them as the target user; only root can modify them. The control
account's home is / (root-owned); upload's home /inbox is inside its SFTP chroot. No extra homes or
privileged groups are needed.

```bash
(
set -e
umask 077
cd /tmp/northtrade-simple-access.VmegpX3g
sha256sum --check <<'SHA256'
69787b2dbc6554890b5d51ce048ed062e92a5fffa6b567bbd30d79414fa7fe74  northtrade-simple.conf
a6117dc4dd8e19251130d17f3d89c6c5d5cc345a64a07755d013a765e72c2a22  northtrade-simple.sudoers
8a62ec045c682539009c4f24631e0a0a43d2261bbf0b4d309543cfac8ca4624a  northtrade-upload
fff562dd1e83ffc167d857d73858b42cda40d8b93ce607b29684aac0d177c3c9  northtrade-release
SHA256
sudo -v
client_addr=${SSH_CONNECTION%% *}
test -n "$client_addr"
test -z "$(getent passwd northtrade-upload)"
test -z "$(getent passwd northtrade-release)"
for path in /etc/ssh/northtrade-simple.conf /etc/sudoers.d/northtrade-simple /etc/ssh/authorized_keys; do
  test ! -e "$path"
  test ! -L "$path"
done
sudo /usr/sbin/sshd -t
sudo visudo -c
sudo cp -p /etc/ssh/sshd_config sshd_config.before
sudo cp -p /etc/ssh/sshd_config sshd_config.candidate
printf '\nMatch all\nInclude /etc/ssh/northtrade-simple.conf\n' | sudo tee -a sshd_config.candidate >/dev/null
sudo useradd --system --user-group --no-create-home --home-dir /inbox --shell /bin/sh northtrade-upload
sudo useradd --system --user-group --no-create-home --home-dir / --shell /bin/sh northtrade-release
sudo chown northtrade-upload:northtrade-upload /var/lib/northtrade-simple-upload/inbox
sudo chmod 0700 /var/lib/northtrade-simple-upload/inbox
sudo install -d -o root -g root -m 0755 /etc/ssh/authorized_keys
sudo install -o root -g root -m 0644 northtrade-upload northtrade-release /etc/ssh/authorized_keys/
sudo install -o root -g root -m 0644 northtrade-simple.conf /etc/ssh/northtrade-simple.conf
sudo install -o root -g root -m 0440 northtrade-simple.sudoers "$PWD/sudoers.candidate"
sudo visudo -c -f "$PWD/sudoers.candidate"
sudo /usr/sbin/sshd -t -f "$PWD/sshd_config.candidate"
for user in nz northtrade-ci northtrade-config; do
  sudo /usr/sbin/sshd -T -C "user=$user,host=localhost,addr=$client_addr" > "$user.before"
  sudo /usr/sbin/sshd -T -f "$PWD/sshd_config.candidate" -C "user=$user,host=localhost,addr=$client_addr" > "$user.after"
  cmp "$user.before" "$user.after"
  echo "Existing SSH policy preserved: $user"
done
for user in northtrade-upload northtrade-release; do
  sudo /usr/sbin/sshd -T -f "$PWD/sshd_config.candidate" -C "user=$user,host=localhost,addr=$client_addr" > "$user.effective"
  grep -Fxq 'authenticationmethods publickey' "$user.effective"
  grep -Fxq 'pubkeyauthentication yes' "$user.effective"
  grep -Fxq 'passwordauthentication no' "$user.effective"
  grep -Fxq 'kbdinteractiveauthentication no' "$user.effective"
  grep -Fxq 'pubkeyacceptedalgorithms ssh-ed25519' "$user.effective"
  grep -Fxq 'authorizedkeyscommand none' "$user.effective"
  grep -Fxq 'authorizedkeysfile /etc/ssh/authorized_keys/%u' "$user.effective"
  grep -Fxq 'disableforwarding yes' "$user.effective"
  grep -Fxq 'permittty no' "$user.effective"
  grep -Fxq 'permituserrc no' "$user.effective"
done
grep -Fxq 'forcecommand internal-sftp -d /inbox' northtrade-upload.effective
grep -Fxq 'chrootdirectory /var/lib/northtrade-simple-upload' northtrade-upload.effective
grep -Fxq 'forcecommand /usr/local/libexec/northtrade-simple/control.sh' northtrade-release.effective
sudo cmp /etc/ssh/sshd_config sshd_config.before
sudo install -o root -g root -m 0440 sudoers.candidate /etc/sudoers.d/northtrade-simple
sudo visudo -c
sudo install -o root -g root -m 0644 sshd_config.candidate /etc/ssh/sshd_config
sudo /usr/sbin/sshd -t
sudo systemctl reload ssh.service
id northtrade-upload
id northtrade-release
sudo passwd -S northtrade-upload
sudo passwd -S northtrade-release
sudo stat -c '%n %U:%G %a' /etc/ssh/northtrade-simple.conf /etc/sudoers.d/northtrade-simple /etc/ssh/authorized_keys /etc/ssh/authorized_keys/northtrade-upload /etc/ssh/authorized_keys/northtrade-release /var/lib/northtrade-simple-upload /var/lib/northtrade-simple-upload/inbox
sudo -l -U northtrade-release
sudo -l -U northtrade-upload
# Inspect its explicit no-sudo listing; do not infer privileges from listing exit status.
systemctl show northtrade.service -p ActiveState -p SubState -p MainPID
echo 'Keep this administrator terminal open; verify a fresh administrator login separately.'
)
```

Fresh administrator access is verified; the original session need not be held for recovery now.
Do not rerun installation or restore the saved SSH backup because of the false STOP. Preserve the
backup for separately reviewed administrative recovery only.

## Step 4 access and isolation — verified

Completed by the agent on 4 December 2026 using standard ssh/sftp, curl, systemctl, cmp and
sha256sum. No diagnostic script was created. Only a synthetic canary was written to the designated
upload inbox, downloaded and removed; the final jail/inbox listings were clean. Local canary files
were also removed. No deploy/rollback command was sent, and no deployment instance was loaded.

| Live check | Result |
| --- | --- |
| Upload role authentication | sftp batch succeeded with its dedicated key; starts in /inbox |
| Control role authentication | Unsupported status action with a valid-shaped SHA reached the fixed wrapper; rejected with 126 |
| SFTP upload/download/delete | Synthetic step4-access-78CWjeYO.txt round-trip matched byte-for-byte; removed |
| Jail confinement | Root lists only inbox; cd /../../.. stays at jail root; return to /inbox succeeds |
| Write outside inbox | Attempt to create that synthetic filename at jail root denied, exit 1; no file created |
| Upload command/shell access | Harmless printf and empty shell requests rejected: SFTP-only, exit 1 |
| Control command/shell access | Harmless printf, sh request and empty shell rejected, exit 126 |
| Arbitrary privileged request | sudo -n /usr/bin/true rejected by the forced control wrapper, exit 126; sudo itself was not executed |
| Control SFTP request | Read-only pwd batch rejected/connection closed, exit 255 |
| PTY, both roles | PTY allocation denied, exit 255 |
| Direct/local TCP forwarding, both roles | ssh -W loopback:9 rejected as administratively prohibited, exit 255 |
| Remote TCP forwarding, both roles | Loopback ephemeral-port request rejected, exit 255; no listener retained |

Negative exit codes above are expected denials, not installation failures. The prior Step 3 full
sudo listing independently confirmed only two control grants and no upload grant; Step 4 did not
bypass the forced wrapper to execute sudo. TCP forwarding was tested in both directions. Agent/X11
forwarding were not separately exercised; the validated DisableForwarding/key restrictions disable
them. No test targeted another application's services or credential contents.

Before/after administrator connections succeeded; northtrade.service stayed active/running with
MainPID 1391559. Local/public health returned UP. Public index SHA-256 remained
`9bb34e7350d85d394c611be87ec6117b1d0c64e14317033cd2d382182aab9b56`, matching the retained baseline.
Legacy nt-pipeline inspect returned `active: null` after the tests; existing legacy access remains
available. Inbox stays northtrade-upload:northtrade-upload 0700 and the chroot remains root-owned.
No application configuration, database or AWS resource was changed.

## Step 5 controlled trial — deployed

Approved trial deployment was executed by the agent on 4 December 2026 using only the existing
simplified workflow. It returned exit 0 and reported native deployment complete for CI 46494995206,
commit `2b6783b5761420cd810bc0103a3209fc15ada3f8`. No retry or improvised recovery was performed.
Step 5 is complete. Operator read-only sudo output confirms the live trial/baseline JAR hashes,
unchanged environment, protected nonempty backup, previous pointer, code-only marker and unchanged
Flyway history. Operator browser checks confirm Google login/basic functionality and expected older
trial design. These complement the agent-run workflow/HTTP/isolation checks, not agent browser or
privileged-file reads. Step 6 subsequently restored the baseline; see the rollback record below.

| Pair | Retained local directory | Identity |
| --- | --- | --- |
| Preserved baseline / rollback | artifacts/native/baseline-783546a | CI 46966168058 / 783546ae3a05ccc97179287615b441801e80bcc8 |
| Deployed trial | artifacts/native/trial-2b6783b | CI 46494995206 / 2b6783b5761420cd810bc0103a3209fc15ada3f8 |

Both pairs' backend/frontend checksums passed again before deployment; original CI ZIPs and normalized
pairs remain Git-ignored and retained. The actual-CI frontend preflight passed. Preflight found legacy
`active: null` and zero simplified job instances, baseline S3/index identity, and all three sites healthy.
The baseline JAR/environment fingerprints are the operator-verified Step 1 values; fresh independent
protected-file reads were supplied by the operator through interactive sudo, not claimed as agent-run checks.

Executed command:

```bash
AWS_PROFILE=northtrade-staging bash script/native/deploy.sh deploy artifacts/native/trial-2b6783b
```

SFTP transferred only the trial JAR/checksum/run ID. The root-owned release engine verified the
uploaded JAR, successful Flyway history and private directory permissions, created/checked a nonempty
backup before activation, retained previous-release/config/history guards and activated the backend.
Its success permits frontend publication; no raw database dump/configuration was transferred or printed.
The backup resides under /var/backups/northtrade-simple, with root-only directory/0600 creation rules;
operator confirmation records the exact backup below. Live JAR hashes and permissions match the
expected trial/baseline. Backup metadata verification is not a restore drill.

The native backend PID changed from 1391559 to 1668090 as expected; local/public health is UP.
The frontend published to the existing native bucket and CloudFront invalidation waiter completed.
S3 metadata identifies the trial SHA with HTML no-cache. Public HTML matches the trial artifact
(SHA-256 `df340617ed14c6cc56a72e606b9effeb957d360da13fd9b488dd5cc22d6f76a4`), and both linked
JS/CSS bundles match retained artifact bytes. Catalogue reads passed: 8 categories, 14 products and
product ID 10 details. /api/auth/me reports loginAvailable true; Google authorization redirects HTTP
302 to accounts.google.com. Client ID, cookie and OAuth state values were not logged. The operator
subsequently confirmed real Google login and basic webshop functionality, with expected older design.
No broader checkout/admin acceptance or test order/stock change is implied by that report.

### Other applications — before/after checks passed

| Target | Observed unchanged state |
| --- | --- |
| Docker webshop: https://docker-trade.northgenetics.org | Local/public UP health, 14 products, homepage SHA-256 9bb34e7350d85d394c611be87ec6117b1d0c64e14317033cd2d382182aab9b56 |
| North Genetics: https://north-genetics.com | Public/origin health status ok, homepage SHA-256 cba50a273b4ff4481e8fa965555350e9eecc26ac6b8e352d4fb16e5ccbb86d21, snpvars PID 1391563 |
| Shared runtime | Caddy PID 867 and Docker daemon PID 1398753 stayed active/running |

These are HTTP/process observations, not full browser acceptance or a container-uptime audit. No
Docker images/containers, North Genetics files, application environment, Caddy/DNS, IAM or other AWS
resource configuration was changed. Only the approved native backend and S3 objects/invalidation
were deployed. The legacy framework/access remains intact but must not publish against the trial's
new layout. Keep one operator/artifact store and no concurrent publishers; status snapshots do not
provide distributed fencing.

### Protected verification — completed

Operator read-only output confirms:

| Item | Result |
| --- | --- |
| Current release | /opt/northtrade-simple/releases/2b6783b5761420cd810bc0103a3209fc15ada3f8 |
| Trial/baseline/environment checksums | All three known SHA-256 checks report OK |
| Protected backup | /var/backups/northtrade-simple/pre-2b6783b5761420cd810bc0103a3209fc15ada3f8-20261204T002322Z.KrtgC3.sql |
| Backup metadata | root:root 0600, 12,454 bytes, nonempty |
| Backup and trial-state directories | root:root 0700 |
| Previous pointer | /opt/northtrade/releases/783546ae3a05ccc97179287615b441801e80bcc8 |
| Code-only marker | Present |
| Flyway history | Exact comparison to pre-deployment history passed |

The following is the completed verification record; do not rerun deployment to repeat it. No dump
or environment contents were printed.

```bash
(
set -euo pipefail
trial_record=/var/lib/northtrade-simple/2b6783b5761420cd810bc0103a3209fc15ada3f8
sudo -v
sudo readlink -f /opt/northtrade/current
sudo sha256sum --check <<'SHA256'
9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f  /opt/northtrade/current/app.jar
4a13f2564703ddf3741edef595e393e37a34ffa816395935cfc494988ea33b11  /opt/northtrade/releases/783546ae3a05ccc97179287615b441801e80bcc8/app.jar
690b7f66b817bad46c53c1dda90fb550ae4cda9bdec72040f80a9cac3a4b3fff  /etc/northtrade/staging.env
SHA256
backup_file=$(sudo find /var/backups/northtrade-simple -maxdepth 1 -type f -name 'pre-2b6783b5761420cd810bc0103a3209fc15ada3f8-*.sql' -print -quit)
test -n "$backup_file"
sudo test -s "$backup_file"
sudo stat -c '%n %U:%G %a %s bytes' "$backup_file" /var/backups/northtrade-simple "$trial_record"
sudo cat "$trial_record/previous"
sudo test -f "$trial_record/code-only"
echo 'Code-only rollback marker present'
sudo mysql --no-defaults --protocol=SOCKET --socket=/run/mysqld/mysqld.sock --user=root --batch --skip-column-names northtrade_staging --execute='SELECT installed_rank,version,script,checksum,success FROM flyway_schema_history ORDER BY installed_rank;' |
  sudo cmp - "$trial_record/history.before"
echo 'Flyway history unchanged since deployment'
)
```

Verified: current points to /opt/northtrade-simple/releases/2b6783b5761420cd810bc0103a3209fc15ada3f8;
JAR hashes are trial 9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f and baseline
4a13f2564703ddf3741edef595e393e37a34ffa816395935cfc494988ea33b11; environment fingerprint remains
690b7f66b817bad46c53c1dda90fb550ae4cda9bdec72040f80a9cac3a4b3fff. Backup is nonempty
root:root 0600; previous points to the original /opt/northtrade/releases/783546ae3a05ccc97179287615b441801e80bcc8
and code-only marker exists. The final pipeline compared only Flyway metadata, without printing
customer rows or running migrations. Step 5 sign-off includes actual backup metadata, not command
exit alone. Google login/basic UI are operator-confirmed. Recheck guards before any later approved
rollback; stop on drift rather than modifying markers/history.

### Step 6 rollback — complete

On 4 December 2026 the agent executed the approved existing command (exit 0):

```bash
AWS_PROFILE=northtrade-staging bash script/native/deploy.sh rollback artifacts/native/baseline-783546a
```

Preflight confirmed no loaded deployment jobs, legacy active operation null, healthy trial and
unchanged other-app fingerprints/PIDs. The root workflow checked the recorded previous JAR checksum,
environment fingerprint and exact Flyway history before activation; it restarted only northtrade.service.
No database dump was restored. Baseline 783546a / CI 46966168058 is active again; native PID 1684134
is active/running and local/public health is UP. Existing AWS CLI publication and CloudFront waiter
completed; S3 index metadata is the full baseline SHA with no-cache.

Agent-run public comparisons matched retained baseline HTML, JS index-1hd7rguR.js,
CSS index-BvO1-_Sc.css and the referenced font byte-for-byte. HTML SHA-256 is
9bb34e7350d85d394c611be87ec6117b1d0c64e14317033cd2d382182aab9b56.
Catalogue returned 8 categories/14 products and product 10. Anonymous auth reports loginAvailable true;
Google initiation returns HTTP 302 to accounts.google.com. This verifies publication of the newer
design artifact, not visual/browser acceptance. The operator subsequently confirmed the newer design, manual Google login and basic frontend
verification passed.

Docker webshop and North Genetics public health/page hashes match preflight and Step 5. Their service
PIDs remain docker 1398753 and snpvars 1391563; shared Caddy remains 867. Fresh administrator SSH works.
Both retained pairs/CI ZIPs, the trial state and protected pre-trial database backup are preserved.
No application/configuration source changes, extra scripts, recovery, Git publication or legacy retirement.

Independent post-rollback protected-file verification passed by operator-supplied terminal output:
current baseline path matched; JAR and environment checksums OK; Flyway history unchanged; backup
root:root 0600 / 12,454 bytes. Manual Google login/frontend verification also passed. Step 6 is complete.

The already-executed read-only block is retained below as historical verification provenance;
do not repeat it for retirement. It compares with protected pre-trial history without printing
configuration values or database contents:

```bash
(
set -euo pipefail
sudo -v
baseline=/opt/northtrade/releases/783546ae3a05ccc97179287615b441801e80bcc8
record=/var/lib/northtrade-simple/2b6783b5761420cd810bc0103a3209fc15ada3f8
actual=$(sudo readlink -f /opt/northtrade/current)
test "$actual" = "$baseline"
printf 'Current release: %s\n' "$actual"
sudo sha256sum --check <<'SHA256'
4a13f2564703ddf3741edef595e393e37a34ffa816395935cfc494988ea33b11  /opt/northtrade/current/app.jar
690b7f66b817bad46c53c1dda90fb550ae4cda9bdec72040f80a9cac3a4b3fff  /etc/northtrade/staging.env
SHA256
sudo mysql --no-defaults --protocol=SOCKET --socket=/run/mysqld/mysqld.sock --user=root \
  --batch --skip-column-names northtrade_staging \
  --execute='SELECT installed_rank,version,script,checksum,success FROM flyway_schema_history ORDER BY installed_rank;' |
  sudo cmp - "$record/history.before"
echo 'Flyway history unchanged'
sudo stat -c '%n %U:%G %a %s bytes' \
  /var/backups/northtrade-simple/pre-2b6783b5761420cd810bc0103a3209fc15ada3f8-20261204T002322Z.KrtgC3.sql
echo 'Step 6 protected verification passed'
)
```

### Step 7 legacy retirement — complete

The operator explicitly approved the reviewed scope after passing Step 6 protected-file and manual
Google/frontend results. Local removal and privileged VPS cleanup are complete. Operator terminal
output confirms SSH/sudo validation, removal assertions and unchanged application activity/PIDs.
Protected retirement backup: /var/backups/northtrade/legacy-retirement.sJA2XGk6. No application
restart or SSH reload occurred. Do not repeat the successful cleanup block.

**Local scope:** exactly 58 obsolete tracked top-level script files removed. Preserve all of
script/native plus check-local.sh, grant-staging-admin.sh, grant_staging_admin.py,
test_staging_admin.py and staging.env.example. Both Actions workflows and retained code have no
references to removed filenames. The admin helper uses standard-library imports only; native deploy
references retained frontend.sh and its own configuration. No workflow/app/Docker source changes.

<details>
<summary>Exact removed local manifest</summary>

```text
script/backend_release.py
script/configure-staging-credentials.sh
script/deploy-staging-backend-remote.sh
script/deploy-staging-backend.sh
script/deploy-staging-frontend.sh
script/deploy-staging.sh
script/deploy_staging.py
script/deploy_staging_frontend.py
script/diagnose-staging-access.sh
script/diagnose-staging-backend.sh
script/diagnose_staging_access.py
script/diagnose_staging_access_remote.py
script/diagnose_staging_completion_remote.py
script/diagnose_staging_gateway_remote.py
script/initialize-staging-catalogue.sh
script/initialize_staging_catalogue.py
script/inspect-staging-deployment.sh
script/inspect_staging_failure.py
script/manage-staging-config.sh
script/manage_staging_config.py
script/northtrade-gateway.sh
script/northtrade-operate.sh
script/northtrade_protocol.py
script/privileged_deployment.py
script/provision-staging-access.sh
script/provision_staging_access.py
script/provision_staging_access_remote.py
script/repair_staging_helper_permissions.py
script/repair_staging_identity_parent.py
script/resolve-staging-artifacts.sh
script/resolve_staging_artifacts.py
script/resume-staging-backend.sh
script/ssh_gateway.py
script/staging-config-privileged.sh
script/staging-deployment-auth.example.json
script/staging_backend_checks.py
script/staging_config.py
script/staging_identity_permissions.py
script/staging_operation.py
script/staging_pipeline_client.py
script/staging_ssh.py
script/test_backend_releases.py
script/test_ci_artifacts.py
script/test_staging_access.py
script/test_staging_access_diagnostic.py
script/test_staging_access_verification.py
script/test_staging_catalogue.py
script/test_staging_completion.py
script/test_staging_config.py
script/test_staging_deployment.py
script/test_staging_frontend.py
script/test_staging_gateway_diagnostic.py
script/test_staging_helper_permissions.py
script/test_staging_identity_permissions.py
script/test_staging_pipeline.py
script/test_staging_provisioning.py
script/verify-staging-access.sh
script/verify_staging_access.py
```

</details>

**Approved VPS scope:** revoke only /etc/ssh/northtrade-keys/northtrade-ci and
/etc/ssh/northtrade-keys/northtrade-config; remove /etc/sudoers.d/northtrade-deployment; remove
/usr/local/libexec/northtrade only after its exclusive installed contents match the list below.
The supplied block takes the existing legacy lock, requires no active legacy reservation/new job,
checks the baseline pointer and JAR-based app unit, retains a root-only retirement backup of these
paths, removes only those paths, validates SSH/sudo and compares app/other-app/Caddy activity/PIDs.
No SSH reload is needed: new authentication reads the changed authorized-key files.

Expected installed legacy files, confirmed by agent preflight directory listing:
backend_release.py, deploy-staging-backend-remote.sh, deploy-staging-backend.sh,
deploy_staging_frontend.py, gateway, gateway-shell, inspect_staging_failure.py, manage-config,
northtrade_protocol.py, operate, privileged_deployment.py, ssh_gateway.py,
staging_backend_checks.py, staging_config.py, staging_identity_permissions.py, staging_operation.py.
Remote northtrade.service starts Java with /opt/northtrade/current/app.jar; it does not depend on
these helpers. Preserve locked northtrade-ci/northtrade-config accounts/homes and their restrictive
SSH block; removing source does not authorize broader access changes.

**Preserve:** /usr/local/libexec/northtrade-simple, new role keys/SSH/sudo rules and systemd templates;
all /opt/northtrade/releases (the active baseline is there), /opt/northtrade-simple/releases,
/opt/northtrade/current; all retained artifacts/ZIP pairs, protected backups/state and runtime
configuration/credentials; administrator access; Docker, North Genetics, Caddy, MySQL and AWS.
No application restart, provisioning replay, key regeneration, DB restore or deployment/rollback.

**Fresh local verification:** 19 native tests and five admin-helper tests passed. Shell syntax
passed for seven retained Shell files. No tests added, application builds or live deployment/rollback
repeated. [Current measurements](implementation-status.md#measured-retirement-reduction--4-december-2026):
Python 7,429 → 490 lines; Shell 1,190 → 306; configuration 92 → 87; total 8,711 → 883 (89.9%).
The earlier 864 estimate omitted the retained 19-line environment example.

**Post-cleanup agent verification:** fresh administrator SSH succeeds. New upload role lists its
SFTP inbox (exit 0); new control role authenticates and rejects the harmless unsupported command
with exit 126. Both former legacy CI/management keys receive Permission denied (publickey), exit
255, when attempting only their former read-only nt-status command. No deployment job ran.

Public health returns UP for native/Docker and ok for North Genetics. Native/Docker homepage hashes
both remain 9bb34e7350d85d394c611be87ec6117b1d0c64e14317033cd2d382182aab9b56; North Genetics remains
cba50a273b4ff4481e8fa965555350e9eecc26ac6b8e352d4fb16e5ccbb86d21. Service PIDs remain native 1684134,
snpvars 1391563, Caddy 867 and Docker 1398753, all active. Operator privileged removal output and
these independent post-cleanup checks complete Step 7. Earlier broad unprivileged unit/container
inspection was permission limited; this does not claim a complete host/schedule/container audit.
Documentation validation passed: 163 local links/anchors, nine Bash blocks and git diff --check.

The user accepted completion and approved fast-forward integration into main; active development
continues on main and feature/docker is retained. Native commands/security boundaries are unchanged. Native CD/OIDC remain deferred. Docker delivery and Kubernetes training are now complete;
see [current plan](devops-plan.md).

</details>

## Historical VPS transition plan

Steps 1–7 are complete, as recorded above.
The original staged gates below are historical; they are not instructions to repeat operations.

<details>
<summary>Original transition gates (historical)</summary>

1. **Identify and retain the baseline — complete.** The verified baseline above satisfies this gate.
   Keep both pairs and recheck operation/release/configuration state before the live trial. Never
   abandon a legacy reservation automatically; stop if the recorded baseline no longer matches.
2. **Stage the small replacement — complete.** The installation record above confirms unzip,
   two helpers/templates, dedicated directories, validation and daemon-reload. No jobs or access
   changes were performed. Preserve the verified installation; do not repeat it. Keep the application
   unit, environment, database/credentials and AWS resources unchanged. The inbox stays root-owned
   until Step 3. No database or local Docker data is transferred.
3. **Configure only the two restricted access roles — complete.** The record above confirms
   accounts/keys, scoped SSH/sudo rules, only inbox ownership changed, preserved admin/legacy policies
   and a fresh administrator login. Do not replay installation. Runtime credentials and existing
   administrator/legacy access remain intact. Role-key and confinement acceptance is Step 4.
4. **Validate access — complete.** The live results above confirm role authentication, inbox/jail
   boundaries, command/shell/PTY/TCP forwarding denials and unchanged admin/app access. Keep one
   operator/artifact store and no concurrent publishers as a prerequisite to the Step 5 trial;
   legacy access remains available. No AWS IAM, Caddy, DNS or service configuration changes needed.
5. **Deploy trial — complete.** The record above confirms CI 46494995206,
   trial 2b6783b, public asset/catalogue/OAuth checks and other-app isolation. Protected
   metadata and operator Google/basic UI verification passed. Step 5 is complete; do not rerun deployment.
6. **Original gate: previous-pair rollback/sign-off (subsequently complete).** The record above confirms
   restored baseline artifact/HTTP checks. Complete the protected-file and browser sign-off. Never restore the database automatically.
   Migration/config/history changes block ordinary rollback; if encountered, stop for admin review.
   A failed pre-activation trial leaves the old route available. After activation, any fallback to the
   legacy framework must restore its expected layout/metadata under administrator review; do not
   simply rerun old helpers against the new release records.
7. **Original acceptance/retirement gate (subsequently complete).** Only after confinement, deployment and real previous-pair rollback pass
   remotely, approve the new process as the routine route. Retire only old deployment access and
   exclusive code/tests in a separately reviewed cleanup; preserve historical runbooks/Git history,
   backups, small admin helpers and unrelated apps. The expected 864-line footprint/89.1% reduction
   applies then. A main merge still needs explicit authorization. Native CD/OIDC remain deferred;
   subsequent learning is simple Docker CI/CD, then standard Kubernetes.
Steps 1–7 are complete; no deployment/rollback or legacy cleanup needs to be repeated.
No Caddy, DNS, native MySQL setup, Docker, SNPVars, AWS resource or running application changes
are part of this installation.

</details>

## Local verification and inventory

Run `python3 -m unittest discover -s script/native/tests -p 'test_*.py' -v` and `bash -n` on each
retained shell file when those scripts change. Tests use disposable filesystem trees and synthetic JAR/tar fixtures; real hashing,
archive checks, symlink activation and flock run locally. Only external service/privilege boundaries
are doubled. A disposable helper copy substitutes paths, UID and privileged tool calls; production
has no root-check bypass or environment-selectable deployment targets.

Historical retirement validation: 19 focused tests passed: trusted CI selection, integrity, unsafe archives/inputs/permissions, lock
exclusion, successful activation/rollback, failed-start recovery, migration/config/history guards,
no-op integrity, frontend ordering/cache/invalidation/public verification and transport failures.
They do not prove real SSH confinement, sudo/systemd execution, MySQL backups or AWS publication.
Those are supported separately by the recorded VPS acceptance above. No app build/tests were rerun: app and CI
source are unchanged. ShellCheck/sshd were unavailable in that local run; live sshd validation passed separately
during the completed transition. No new test or SSH check in this documentation audit.

Exact physical line inventory and configuration-validation results are in
[current status](implementation-status.md#simplified-native-deployment--local-replacement).
