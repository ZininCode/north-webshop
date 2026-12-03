# Simplified manual native deployment

Implemented locally on feature/docker; not installed or verified on the VPS. The existing
[deployment framework](unified-staging-deployment.md) remains unchanged and usable through the
separately approved remote trial and successful acceptance. Do not mix the two deployment processes. Docker deployment and GHCR are separate.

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
resumable/paired recovery, configuration transactions, automatic run selection, custom Flyway CRC
validation, infrastructure policy/grant parsers and first-deployment diagnostics/repair commands.
Their old implementations remain only for the transition; they are not replacement requirements.
Specialized catalogue reinitialization is not part of routine deployment. Preserve existing catalogue
and the current Flyway locations; no reseeding or data restoration is authorized.

## Manual commands after approved installation

Local prerequisites: gh authentication with repository/Actions read access, operator AWS credentials
scoped to this bucket/distribution, and the two dedicated SSH aliases in
[ssh.config.example](../script/native/config/ssh.config.example). Keep artifacts outside Git, use
one artifact store/operator, and run unprivileged. No runtime credentials go into shell arguments,
artifacts or frontend files. The scripts do not build application binaries.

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

## VPS transition proposal — separate approval required

1. **Identify and retain the baseline.** Using existing administrative SSH access, record the current
   backend/frontend pair, retain both artifacts/checksums, and verify service user, current symlink,
   mandatory environment file, Flyway locations, schema target and health routes. Confirm no active
   legacy job/reservation; never abandon one automatically. Select a successful main CI run with a
   **different commit SHA** and unchanged packaged SQL/configuration for a genuine upgrade/rollback
   exercise. If a compatible pair/baseline is unavailable, stop rather than invent acceptance evidence.
2. **Stage the small replacement.** Transfer only reviewed release.sh/control.sh, two unit templates
   and relevant configuration examples via existing admin access; install them root-owned. Keep the
   existing application unit, /etc/northtrade/staging.env, MySQL schema/credentials, URLs, bucket and
   distribution unchanged. New directory modes: /opt/northtrade-simple and releases root:root 0755;
   state/backups root:root 0700; upload chroot root:root 0755, inbox northtrade-upload 0700; installed
   helper directory/scripts root:root 0755. This one-time administrative install is separate from the
   data-only routine upload. No database or local Docker data is transferred.
3. **Configure only the two restricted access roles.** Create northtrade-upload and northtrade-release
   if absent; review existing account names before creation. Reuse existing verified host pin and
   operator gh/AWS authentication. Reuse suitable dedicated role keys if already available, otherwise
   create only the upload/control keys; do not rotate existing app/OAuth/database/admin credentials.
   Existing legacy forced-command identities cannot directly run the new interface and remain intact.
   Root-manage authorized_keys, install only the scoped SSH/sudo rules and client aliases. Give sshd a
   valid executable account shell, while ForceCommand permits only internal-sftp or the fixed control
   wrapper. Check sshd -t, visudo -c and systemd-analyze verify before reload; retain an admin session.
4. **Validate access and freeze concurrent deployment.** Check SFTP confinement and harmless denied
   control commands using synthetic canaries, never real secrets/unrelated applications. Agree one
   operator/artifact store and pause old deployment usage without deleting/disabling its fallback.
   Neither framework may run concurrently; keep legacy code, keys and installed helpers through the
   trial. No AWS IAM, Caddy, DNS or existing service configuration changes are required.
5. **Deploy and verify the candidate.** Use the manual commands above with the selected CI pair.
   Confirm checksums, protected nonempty backup, active JAR identity, systemd result, local/public
   health, S3/CloudFront publication, public HTML and Google sign-in/basic catalogue operation. Record
   the actual CI run/SHA and outcomes; local test results are not remote acceptance.
6. **Exercise previous-pair rollback.** Run the rollback command with the retained baseline pair and
   verify both backend and frontend returned healthy. Never restore the database automatically.
   Migration/config/history changes block ordinary rollback; if encountered, stop for admin review.
   A failed pre-activation trial leaves the old route available. After activation, any fallback to the
   legacy framework must restore its expected layout/metadata under administrator review; do not
   simply rerun old helpers against the new release records.
7. **Accept before retiring.** Only after confinement, deployment and real previous-pair rollback pass
   remotely, approve the new process as the routine route. Retire only old deployment access and
   exclusive code/tests in a separately reviewed cleanup; preserve historical runbooks/Git history,
   backups, small admin helpers and unrelated apps. The expected 854-line footprint/89.3% reduction
   applies then. A main merge still needs explicit authorization. Native CD/OIDC remain deferred;
   subsequent learning is simple Docker CI/CD, then standard Kubernetes.
This is a plan, not an instruction to run any VPS command now. No Caddy, DNS, native MySQL setup,
Docker, SNPVars, AWS resource or running application changes were performed for local implementation.

## Local verification and inventory

Run `python3 -m unittest discover -s script/native/tests -p 'test_*.py' -v` and `bash -n` on each
new shell file. Tests use disposable filesystem trees and synthetic JAR/tar fixtures; real hashing,
archive checks, symlink activation and flock run locally. Only external service/privilege boundaries
are doubled. A disposable helper copy substitutes paths, UID and privileged tool calls; production
has no root-check bypass or environment-selectable deployment targets.

19 focused tests pass: trusted CI selection, integrity, unsafe archives/inputs/permissions, lock
exclusion, successful activation/rollback, failed-start recovery, migration/config/history guards,
no-op integrity, frontend ordering/cache/invalidation/public verification and transport failures.
They do not prove real SSH confinement, sudo/systemd execution, MySQL backups or AWS publication.
Those require the separately approved VPS acceptance above. No app build/tests were rerun: app and CI
source are unchanged. ShellCheck and sshd are unavailable locally; sshd -t remains a transition check.

Exact physical line inventory and configuration-validation results are in
[current status](implementation-status.md#simplified-native-deployment--local-replacement).
