# Manual staging backend deployment

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



For subsequent releases, see [release delivery](staging-release-delivery.md). The default invocation
remains first-deployment-only; --upgrade and --rollback are explicit new modes, locally tested only.


Run the local wrapper from WSL. It uses an existing CI backend ZIP or JAR and never builds code:

```bash
bash script/deploy-staging-backend.sh --yes --ci-run-id 46494995206 temp/backend-2b6783b5761420cd810bc0103a3209fc15ada3f8.zip
```

The ZIP filename supplies the full commit parameter. Before connecting, the script prints the
target/commit/CI run/digest. `--yes` explicitly authorizes deployment with no confirmation prompt.
Without it, the script asks only a short y/N question, never a full commit phrase. Interactive sudo
remains separate and prompts directly in the SSH terminal; the wrapper does not read, pipe, capture
or store the sudo password. SSH uses
existing keys, BatchMode and StrictHostKeyChecking=yes. It never changes SSH configuration or
sudoers. If authentication/permissions fail, it stops; it does not retry through a weaker method.

The remote implementation is `script/deploy-staging-backend-remote.sh` (historical source).
The wrapper transfers and checksums that script, the shared `staging_backend_checks.py` validator,
and the artifact. Do not invoke the remote
script directly on a workstation. Run `bash script/deploy-staging-backend.sh --help` for options.

## Artifact identity and parameters

- ZIP input must contain exactly a regular JAR and `SHA256SUMS`, with safe basenames. Entries,
  checksum and executable Spring Boot/North Trade manifest/readiness class are validated locally.
- Standard `backend-<full-sha>.zip` names supply the commit; a different ZIP name requires
  `--commit <full-sha>`. A supplied commit must agree with a standard filename.
- Raw JAR input requires both `--commit` and an independently trusted `--sha256` digest.
- `--sha256` can also strengthen ZIP verification by comparing its manifest to a trusted digest.
- `--ci-run-id` records provenance in DEPLOYMENT.txt. Without it, the script records `unspecified`;
  it never invents or infers a hosted run result. `--ssh-target USER@HOST` overrides the SSH endpoint
  only; fixed staging service/paths/URLs remain unchanged and must belong to the intended host.
- ZIP manifests verify integrity, not GitHub provenance. No GitHub API calls are made. Download
  artifacts only from the verified successful run; commit naming is not cryptographic attestation.

The previously verified CI artifact is commit `2b6783b5761420cd810bc0103a3209fc15ada3f8`, run
`46494995206`, JAR SHA-256:

```text
9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f
```

To inspect this artifact without connecting or deploying:

```bash
bash script/deploy-staging-backend.sh --check-only --ci-run-id 46494995206 --sha256 9b7cb8f3ee5d9bfa6ffcc880dc21624e09b42221da434087e7ef663cce8ca81f temp/backend-2b6783b5761420cd810bc0103a3209fc15ada3f8.zip
```

Local extraction uses a fresh private `/tmp/northtrade-deploy-local.*` directory, removed at exit.
Remote uploads/diagnostics are retained privately for recovery. Downloaded archives, temp and
artifact directories are Git-ignored. Never enable shell tracing while handling private runtime
configuration, and never paste environment files, private keys or unredacted logs into chat.

## Preserved safety gates and operation order

This remains a **first deployment** procedure, not an upgrade/rollback engine. It refuses an
existing current symlink/path, an existing target release, an active/transitioning backend,
an occupied port 8082, or a non-empty `northtrade_staging` database. A failed earlier migration
or deployment must be reviewed separately; do not bypass the empty-database gate blindly.

The remote procedure:

1. Requires sudo/root and a private upload directory owned by the invoking deployment user.
   Verifies the transferred JAR checksum and takes an exclusive North Trade deployment lock.
2. Checks only read-only SNPVars origin health reachability before deployment. No SNPVars
   files, service configuration, databases, data or service state are modified.
3. Checks the loaded northtrade.service identity, Java 21, service user, direct app.jar command,
   private EnvironmentFile, lack of unreviewed overrides and protected directory/file permissions.
4. Uses a short-lived systemd Python unit to interpret and validate staging.env without displaying
   its values. This is a future deployment preflight, not something performed by --check-only.
5. Requires local MySQL root socket authentication without a password argument, MySQL 8.0.16+
   and an existing empty dedicated staging schema. It does not change database credentials/grants.
6. Takes a bounded pre-start mysqldump of only northtrade_staging under root-only
   `/var/backups/northtrade/`, with a checksum. The backup is not automatically restore-tested.
7. Installs `/opt/northtrade/releases/<full-commit>/app.jar`, root:northtrade mode 0440, in
   root-owned protected directories. Verifies the installed digest and effective read-only access
   for northtrade, writes read-only SHA256SUMS/DEPLOYMENT.txt, and atomically renames a temporary
   symlink to `/opt/northtrade/current`.
8. Starts only northtrade.service. It does not edit/enable units, restart MySQL/Caddy, upload the
   frontend, change AWS, rebuild artifacts or implement a GitHub Actions workflow.
9. Checks local HTTP health (20 attempts) and public HTTPS health (12 attempts). Each request has
   a two-second connect timeout and five-second total timeout; retries are two seconds apart.
   Require HTTP 200, exact UP JSON, Cache-Control no-store and an active systemd service.
10. Explicitly verifies successful Flyway V1/V2 history, current symlink and installed checksum;
    checks SNPVars origin reachability again and reports systemd state and deployment metadata.

## Required existing runtime setup

The existing service must directly run one of these exact commands as northtrade, Type=simple/exec:

```text
/usr/lib/jvm/java-21-openjdk-amd64/bin/java -jar /opt/northtrade/current/app.jar
/usr/bin/java -jar /opt/northtrade/current/app.jar
```

Validation checks both systemd's executable path and argv, one execution block, no ignored errors,
exact JAR path and no extra JVM/application arguments or shell wrappers. The selected executable
itself (not an unrelated /usr/bin/java alternative) must report Java 21 within a timeout, resolve
to a root-owned executable not group/world writable, and have root-owned ancestors that northtrade
cannot replace. It must be executable by the service user.

WorkingDirectory may be /opt/northtrade, /opt/northtrade/current, or the inspected intended
/var/lib/northtrade. The latter requires a real existing root/northtrade-owned state directory,
no group/world write permission and protected root-owned /var and /var/lib ancestors. Default
Spring configuration files/directories and private imports are rejected in both /opt/northtrade
and the actual working directory. Arbitrary working directories remain rejected.
Only mandatory `/etc/northtrade/staging.env` is accepted, without inline/other environment overrides.
Unexpected JVM arguments or other configurations cause a safe stop for review, not automatic edits.
Environment/configuration ancestors and release ancestors must be root-owned and non-writable
by northtrade; staging.env must have root ownership, root/northtrade group and mode 0400/0440/
0600/0640. The expected non-secret runtime values are:

```properties
SPRING_PROFILES_ACTIVE=google
WEBSHOP_PORT=8082
WEBSHOP_FRONTEND_URL=https://trade.northgenetics.org
WEBSHOP_SECURE_COOKIE=true
WEBSHOP_DB_URL=jdbc:mysql://127.0.0.1:3306/northtrade_staging?connectionTimeZone=UTC
WEBSHOP_DB_USERNAME=northtrade_staging
WEBSHOP_GOOGLE_REDIRECT_URI=https://trade.northgenetics.org/login/oauth2/code/google
SERVER_FORWARD_HEADERS_STRATEGY=framework
```

DB password and Google ID/secret must already be privately configured and non-empty. The validator checks effective Spring values. Standard SERVER_PORT/session-cookie and
SPRING_DATASOURCE_URL/USERNAME/PASSWORD overrides take precedence over their WEBSHOP placeholder
inputs. It accepts only the same safe staging port/address/schema/account/security requirements.
Unused lower-precedence inputs are not treated as effective configuration. Loopback JDBC URLs
may omit the default port or use localhost, UTC timezone aliases, and a small reviewed parameter
allowlist; URL credentials, multiple hosts, other schemas and unreviewed parameters are rejected.
Google must be active; an optional staging profile is accepted, but local/unknown profiles are not.
A reviewed Java 21 JAVA_HOME and specific safe server/Flyway/JPA overrides are accepted. The explicit staging catalogue location
`SPRING_FLYWAY_LOCATIONS=classpath:db/migration,classpath:db/local` is also supported without the local
profile; see [catalogue initialization](staging-catalogue-initialization.md). Other
Spring/server/webshop/Java overrides still cause a named-rule safe stop. No private values are printed or
rewritten. Only google is active, so synthetic catalogue seeding is not enabled automatically.
This deliberately strict setup may need review against the actual unit before a first deployment.

## Recovery and database limitations

Failure after activation requests a bounded stop of northtrade.service. The current symlink is
removed only if it still targets this release AND systemd confirms MainPID=0 with inactive/failed
state. If stop cannot be confirmed, the symlink remains and operator intervention is required.
If the link changed to another target, recovery does not stop that release or unlink it.
The release, upload, diagnostics and backup are retained. Before activation, failures do not stop
an existing application. A successful deployment is left running.

There is no previous release to restore. No automatic database DROP, clean/repair, restore or SQL
rollback is performed. MySQL DDL may commit implicitly; symlink recovery cannot undo migrations.
An empty-database dump does not remove subsequently created tables when restored. A reviewed
database recovery/retry plan is required after partial migrations, accounting for writes received
since backup. A disconnect/SIGKILL/reboot may prevent cleanup; inspect service state, symlink,
protected logs and migration history before any retry. Never touch SNPVars to recover this app.

## Reuse and verification

Future approved CD can call the same wrapper with `--yes --non-interactive`,
explicit commit/artifact/checksum/run parameters and existing restricted noninteractive sudo.
That mode uses `sudo -n`, SSH -T, and fails instead of prompting. This does not configure CD or
authorize unattended deployment. Existing-release upgrades and additional migration versions need
separate implementation/review before this first-deployment logic can handle them.

Local verification commands:

```bash
bash -n script/deploy-staging-backend.sh script/deploy-staging-backend-remote.sh script/diagnose-staging-backend.sh
python3 script/test_staging_deployment.py
git diff --check
```

The offline tests use synthetic artifacts, SSH sentinels and mocked systemctl/timeout functions
against temporary symlinks. No VPS, real database or systemd service is contacted or changed.

## Inspection after the first configuration rejection

The agent inspected selected non-secret loaded-unit properties over SSH on 30 November 2026.
The unit directly uses the explicit Java 21 executable above; /usr/bin/java-only validation caused
its rejection. That executable is root-owned 0755 and reports Java 21. The unit is loaded,
User/Group=northtrade, Type=simple, WorkingDirectory=/var/lib/northtrade, inactive/dead, MainPID=0,
with the expected mandatory EnvironmentFile and no inline/pass/unset environment overrides.
No unit, environment file, database or service state was changed during this inspection.

Retained /tmp/northtrade-upload.JlgvMt4c contains exactly app.jar (0600) and the old remote helper
(0755), inside its deployment-user-owned 0700 directory. The JAR matches the expected CI checksum;
the helper matched the pre-fix local script. It stopped before release/backup/symlink/service/DB
operations. The root-owned deployment lock file remains but was not held. No recovery cleanup
is required to retry; retain the old upload for diagnosis and let the local wrapper create a new
private upload with the UPDATED helper. Do not execute the old retained helper.

The SSH account could not directly inspect protected current/release paths or list the private
state directory; their existence/configuration contents are not claimed verified. The failed
script's operation order establishes that this attempt did not install a release or run Flyway.
The next authorized sudo preflight will check protected paths and the actual working directory
without exposing private contents. Other preflight gates may still reject an unreviewed setup.

Updated checks: 23 offline tests passed, including both approved Java paths, rejection of other
executables, extra/wrong arguments, mismatched argv, multiple commands/ignored errors and arbitrary
working directories. The updated parser also accepted the actual remote ExecStart in a local-only
validation of the read-only response. Existing real-CI-artifact --check-only verification passed.

## Aggregate read-only diagnostic before retry

Do not repeatedly upload the JAR to discover one failure at a time. Run:

```bash
bash script/diagnose-staging-backend.sh --native --upload /tmp/northtrade-upload.DkVrYqk2
```

This defaults the target commit to local Git HEAD and prints it; supply `--commit <CI-sha>` when
that differs from the intended CI artifact. It transfers only diagnostic code into a new private
/tmp/northtrade-diagnostic.* directory and invokes it through interactive sudo. The transport
leaves that code directory for inspection. It does NOT copy private configuration/logs back, change configuration, acquire a deployment
lock, create backup/release directories, run migrations, or start/stop North Trade. Default mode
starts no units. --native explicitly runs a bounded short-lived Python validation unit, never the app. It never uses shell source/eval on staging.env. `--non-interactive`
uses sudo -n for an already-approved automated diagnostic caller.

It checks tools and native-probe options, actual selected Java/unit requirements, protected
files/directories and external-config locations, current/target release absence, port/lock/space,
private environment-file syntax and every runtime rule, MySQL version/root socket access/schema
emptiness, schema-only backup read access/options, application connectivity/grants, retained
uploads and HTTPS transports. Schema-only dump output is discarded; no backup file is created.
With --native, credential presence, runtime rules and application MySQL checks run inside the
service-manager-loaded environment as northtrade. Only validated boolean/rule metadata returns.
DB credentials stay in remote process environments, never argv/output or the local computer. Only the dedicated staging schema/account is queried.
SNPVars receives only a read-only health GET, with no files/database/service changes.

Reports are value-free. `LEGACY_FAIL` explains exactly which old file-level checks rejected a
setting; it does not necessarily mean the setting is wrong. `FAIL` identifies a current blocking
variable/rule. A final summary reports all failures together. Private parser ambiguities are
reported as unsupported/invalid syntax, not assumed genuine application errors. Raw errors,
values, grant statements and file contents are suppressed. Share only this sanitized report.

The diagnostic parser handles ordinary systemd EnvironmentFile assignments, quotes, multiline
values/continuations and literal $ characters without shell evaluation; ambiguous trailing quoted
syntax fails for private review. Native systemd execution is authoritative and can include inherited environment not present in
the file. --native runs that probe explicitly; the default static diagnostic does not. When native
values exist, a parser disagreement is informational and does not justify rewriting credentials. Public readiness, full
application startup and Google sign-in also require separate post-start verification.

For upload DkVrYqk2, agent read-only inspection found the backend inactive/dead, PID 0, private
expected upload files and a matching CI JAR. Backup directory absent; protected release paths
were not readable by the SSH user. The reported failure occurs before backup/installation/
activation/migrations, but it can leave an empty releases directory, a lock file, a root-only
/run diagnostic directory and a completed transient preflight unit. Those are preparation state,
not a deployed release; no cleanup or database reset was performed. Root diagnostic results are
still needed before claiming all configuration mismatches or protected-state checks resolved.

No staging configuration may be changed just to silence a validator. Genuine errors require
explicit user approval. Reviewed validation assumptions can be corrected in source without
altering private settings. A future retry command, AFTER review of the diagnostic report, is:

```bash
bash script/deploy-staging-backend.sh --yes --ci-run-id 46494995206 temp/backend-2b6783b5761420cd810bc0103a3209fc15ada3f8.zip
```

## Native credential verification and secure missing-value entry — 1 December 2026

The user-reported static diagnostic found three missing private variables, with other infrastructure
checks passing. That report alone does not establish whether values are truly empty under systemd.
Run this in WSL first and share only its sanitized report:

```bash
bash script/diagnose-staging-backend.sh --native
```

This invokes interactive sudo and a short-lived Python unit with the actual EnvironmentFile,
User=northtrade, literal command arguments, isolated Python, RuntimeMaxSec=20s and stop timeout=5s.
It returns presence booleans for the three required private settings, safe effective-source names,
allowlisted rule failures and application connectivity/grant flags. No private values are returned,
hashed or copied locally. It authenticates to MySQL at most once per native DB check. Google
credentials are checked for presence only; no provider login/token probes are performed.

If native credentials are present, preserve them: do not re-enter values to satisfy the parser.
If native presence is genuinely missing and you explicitly choose to supply the missing fields:

```bash
bash script/configure-staging-credentials.sh
```

That explicit configuration action is separate from deployment. It:

- Requires a protected existing root-owned configuration file and ancestors; never edits SSH,
  sudoers or SNPVars. Custom ACLs/ambiguous file syntax require private review, not blind rewriting.
- Rechecks native presence, prompts with getpass hidden input only for genuinely missing fields,
  and refuses echoed-input fallback. Existing non-empty effective settings cause no prompt/write.
- Locks only North Trade config operations, keeps original bytes, appends only empty/absent reviewed
  credential keys with correct EnvironmentFile escaping, and preserves UID/GID/mode. It never uses
  shell source/eval or puts credentials on command lines.
- Creates a protected candidate only on the VPS, verifies native settings and application DB
  connectivity before saving, detects concurrent source changes, and atomically replaces the file
  with fsync. Candidate failure leaves the original unchanged. Temporary candidates are removed.
- Verifies native presence/connectivity again after saving, and reports grants separately. It does
  not auto-restore/overwrite existing credentials if a subsequent check fails, and does not grant
  database privileges. Existing valid credential values are never rotated or replaced automatically.

No configuration helper has been run by the agent. Its invocation is explicit operator approval
for adding only native-confirmed missing values; it never changes non-secret runtime settings or
resets the DB. If other rules or existing credentials are wrong, request a separate reviewed correction.

### Confirmed backup command error

Read-only agent inspection identified VPS mysqldump 8.0.46 (Ubuntu). The old command incorrectly
passed mysql's --connect-timeout=5 to mysqldump. Reproducing option parsing with --help returned
exit 7 and an unsupported-connect-timeout error; corrected full-backup flags passed parsing without
connecting to MySQL or creating a dump. This is a command bug, not evidence that extra privileges
are needed.

The diagnostic schema-only command and real deployment backup no longer pass that unsupported
option. All existing scope/snapshot/routines/events/triggers/hex/no-tablespaces/GTID safeguards
remain. Real backup still requires a successful protected file before activation; it has a 60-second
outer deadline and a five-second forced-kill grace. Diagnostic dump access remains bounded to
20 seconds. A failed operation now reports an allowlisted error category, never raw stderr. Any
further access/network/metadata error requires its own sanitized diagnosis; no grants are automated.

Verification: 53 offline tests passed, including credential no-op/preservation, hidden-input encoding,
failed-candidate rollback, concurrent-edit refusal, native report validation, backup error redaction,
and real local mysqldump option parsing via --help with no DB connection. Shell/Python syntax and
local CI artifact check-only verification passed. No application rebuild, deployment, actual secret
entry or Git commit was performed. Actual native presence, corrected schema-only backup access,
and real application connectivity await the operator's sanitized native report/configuration run.

## Grant-output escaping fix — 1 December 2026

The user reports that all three credentials are now saved, native presence and application MySQL
connectivity pass, and grants were previously verified as USAGE ON *.* plus ALL PRIVILEGES on
`northtrade\_staging`.* for the staging account. Do not request/re-enter/overwrite these credentials.

Both grant-validation failures are reproducible as a parser/transport bug: mysql --batch without
--raw doubles the backslash in the grant identifier. The old one-backslash matcher therefore finds
no scoped privileges (schema_grants fails) and treats the same statement as an unknown scope
(schema_scope fails). USAGE still parses, explaining global_scope passing. This is not evidence
that additional privileges are necessary.

The native account query now uses --batch --raw and reads @@GLOBAL.partial_revokes in the SAME
existing-credential connection. It interprets raw server text, not a guessed multi-unescape:

- Escaped `northtrade\_staging` is the literal intended schema and is accepted.
- Unescaped `northtrade_staging` is accepted as literal only with partial_revokes enabled; otherwise
  its underscore is a wildcard and is rejected as broader than a literal schema grant.
- Double-escaped transport output, other schemas, percent patterns, global grants beyond USAGE,
  unreviewed roles and unrecognized statements still fail closed.

The native protocol reports only allowlisted per-check reason codes, including batch_escaped_output,
missing_required_schema_privileges, outside_staging_schema, unescaped_schema_wildcard and
unrecognized_grant_statement. Raw grant rows, account details and private values are never printed.
No database privilege, configuration or credential was changed by the agent. Live acceptance after
this parser correction remains to be confirmed through one diagnostic:

```bash
bash script/diagnose-staging-backend.sh --native
```

Verification: 61 offline tests passed, including the exact reported grant shape, batch-double-escape
reproduction, raw-client query contract, wildcard-mode handling, rejection of extra/global/role
privileges and sanitized reason metadata. Shell/Python syntax/security and artifact check-only
checks passed; no deployment, rebuild or Git commit.

References: [MySQL 8 client output/raw mode](https://dev.mysql.com/doc/refman/8.0/en/mysql-command-options.html),
[database-grant wildcard escaping](https://dev.mysql.com/doc/refman/8.0/en/request-access.html),
[partial revokes](https://dev.mysql.com/doc/refman/8.0/en/partial-revokes.html).

## Failed activation investigation — 1 December 2026

The operator reports all preflights and the protected pre-start backup passed, followed by recovery
stopping North Trade and removing current. No successful deployment is claimed. Agent read-only
SSH inspection found inactive/dead, PID 0, zero recorded main-process start/exit timestamps and no
journal entries readable through the deployment account. The retained helper matched the local
script, and the uploaded JAR matched the reviewed CI checksum. Protected database/release/backup
state still requires operator sudo inspection. Zero timestamps alone cannot establish the cause.

The recovery output establishes that the current symlink had been activated. The old script
suppressed reset-failed/start output; the transcript does not identify which command failed.
Do not treat a suspected systemd error as confirmed or change the service to accommodate it.

Run this **read-only** inspection in the local WSL project terminal:

```bash
bash script/inspect-staging-deployment.sh --upload /tmp/northtrade-upload.FYhzqemS
```

Defaults identify CI commit 2b6783b5761420cd810bc0103a3209fc15ada3f8 and its independently reviewed
JAR hash. `--commit`/`--sha256` can explicitly override them together for another incident. SSH uses
strict host checking; sudo input stays in the terminal. The helper uploads only code, reads bounded
journal history and systemd status, verifies protected release files/metadata/hash and dump checksum/
format/completion, and queries only staging table metadata and Flyway rank/version/checksum/success.
It prints no raw journal messages, SQL/data, environment values or private tool errors. It starts no
units, creates no backup and changes no database/configuration/service state. Uploaded diagnostic
code is retained; no private runtime configuration is copied locally. Journal categories can omit
unrecognized causes or older entries; a missing entry does not prove the app never started.
Dump checksum/format checks do not replace a restore test. Current health GET results describe the
stopped state, not the failed attempt's original readiness result.

Future deployment output now marks installation/activation/reset-failed/start/local/public readiness/
Flyway stages. Failed commands report stage, exit code and source line without command contents.
Systemctl output is retained only in the root-private runtime work directory; console reasons use
fixed categories. Existing recovery, checksum, backup and authorization guards remain in place.

### Safe retry gate (procedure only; not authorized to execute)

1. Review the protected inspection report and establish the actual failure. If journal evidence is
   absent and discarded stderr cannot be reconstructed, record that limitation; do not guess.
2. Retain the original release, upload and backup. Confirm inactive service/PID 0, absent current,
   expected root-protected release files and exact original CI JAR hash. Do not remove the release
   merely to bypass the existing first-deployment guard.
3. If the schema is still empty, retain that finding. If migrated, require successful expected V1/V2
   history **and compare stored Flyway checksums with the same CI JAR**, then review schema state.
   Failed/partial/unexpected history blocks retry. Never clean, repair, reset or restore automatically.
   Successful history alone is insufficient proof of compatibility.
4. Prepare an explicitly reviewed resume path that reuses the verified immutable release, takes a
   new protected pre-retry backup of the current staging database and preserves the original dump.
   The current first-deployment command intentionally rejects existing releases/nonempty schemas;
   a resume path has not been enabled before evidence is available.
5. Only after approval, activate atomically, start only North Trade, verify bounded local/public
   readiness, Flyway history and SNPVars origin reachability. Retain --yes authorization and sudo.
   On failure stop only North Trade/remove only its matching current pointer as before; retain all
   releases/backups/database. Removing a pointer does not undo DDL; MySQL migrations may commit
   before a later startup failure, and database restoration needs a separately approved plan.

No rebuild, redeployment, service restart, database restore/reset, infrastructure or credential change
was performed during this investigation. Protected-state findings and the actual cause remain pending
the operator's sudo report. Offline verification: 65 tests passed; shell/Python syntax checked.

## Resume the verified never-started release — 1 December 2026

This supersedes the earlier blocked-resume gate **only for the operator-confirmed empty database,
verified retained first release/backup and absent current pointer**. The protected diagnostic was
reported by the operator; it was not independently run with root permissions by the agent.

Systemd v255 implementation explains the reset hazard:
[ResetFailedUnit](https://github.com/systemd/systemd/blob/v255/src/core/dbus-manager.c)
looks up an existing in-memory unit without loading it and returns NoSuchUnit if absent.
[systemctl reset-failed](https://github.com/systemd/systemd/blob/v255/src/systemctl/systemctl-reset-failed.c)
propagates that error. An inactive unit can have been unloaded between preflight inspection and
activation. Being inactive/never-started does not itself require a reset or inherently cause failure.
The old activation sequence after mv/current was readlink validation, unconditional fatal reset,
then start. Skipping reset for inactive services removes this unnecessary failure point. Historical
stderr was discarded, so do not claim the exact old error was observed.

From the WSL project directory, execute only when ready to authorize activation:

```bash
bash script/resume-staging-backend.sh --yes
```

The wrapper displays target, full CI commit, run ID and trusted JAR checksum, then uploads only the
updated remote helper and its read-only retained-state checker. Interactive sudo uses SSH -t; no
credentials are stored or printed. It defaults to reviewed commit 2b6783b5761420cd810bc0103a3209fc15ada3f8,
run 46494995206 and the reviewed hash. Another reviewed artifact can supply --commit, --sha256 and
--ci-run-id together. `--yes --non-interactive` uses sudo -n and stops if permissions are insufficient;
`--yes --check-only` only validates/displays local arguments and does not contact the server.

Resume mode shares the existing remote deployment implementation. It:

- Holds the same deployment lock and rechecks the unit's exact executable/arguments/environment-file
  reference, protected paths, selected Java, inactive/failed state/PID 0, unused port and absent current.
- Requires the dedicated staging schema to still contain zero tables. It does not repeat native
  private-credential or grant probes or run the extensive aggregate infrastructure diagnostic.
- Verifies exactly the three retained release files, root:northtrade ownership, 0750 directory/0440
  files, independent CI JAR digest, manifest and exact commit/run/hash metadata. Verifies the service
  can read but cannot modify/replace the JAR.
- Requires exactly one protected pre-first dump for this commit and checks root-only directory/file
  permissions, its original SHA-256 manifest and dump header/completion marker. It creates no backup,
  reinstalls no release file and uploads no artifact. The original backup remains not restore-tested.
- Atomically restores current and skips reset-failed if inactive. If genuinely failed it resets that
  unit only; reset failures remain sanitized and fatal. It then starts only northtrade.service and
  performs the existing bounded local/public no-store JSON readiness checks, Flyway V1/V2 success
  checks, final release hash/pointer and SNPVars origin reachability checks.
- On error reports the stage plus systemd Result/ExecMainCode/ExecMainStatus. Resume failures also
  report allowlisted journal categories scoped to this attempt; raw messages never reach the terminal.
  Unknown failures remain unknown rather than exposing raw exceptions. The root-private command
  output is retained for review. Existing recovery stops only North Trade and removes only its own
  matching current pointer; it preserves release, backup and database and never restores the DB.

If this attempt runs migrations before failing, do not rerun this empty-schema resume or remove
schema objects to satisfy it. Review its Flyway/database state and approve a separate recovery plan.
The present command is prepared, not executed. No new deployment outcome is claimed.

Verification: 76 offline tests, including no-reset inactive state, failed reset handling, concurrent
activation refusal, retained JAR/backup/CI/file-set rejection, authorization and code-only transport;
shell/Python syntax, whitespace checks and local --yes --check-only passed. No application rebuild.

</details>
