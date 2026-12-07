# CI artifact retrieval and subsequent backend releases

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



Current phase5 entry point: [unified deployment](unified-staging-deployment.md). The phase1/2
implementation and validation record below is historical; restricted authorization is now
operator-confirmed live. The new unified flow coordinates durable whole-operation locking and
frontend retention. Use it for routine deployments after the helper-only update.

Phases 1 and 2, implemented locally 1 December 2026. No staging execution/provisioning is authorized
by this implementation task. The operator reports the staging backend, frontend, OAuth, synthetic
catalogue and administrator access working; this task has not re-probed those live features.

## Phase 1: retrieve one trusted CI artifact pair

```bash
bash script/resolve-staging-artifacts.sh
```

This selects the newest eligible successful CI run on main. For reproducibility:

```bash
bash script/resolve-staging-artifacts.sh --ci-run-id 46494995206
```

The shared Python implementation uses GitHub's REST API, not a particular CI runner. Authentication
comes from GH_TOKEN/GITHUB_TOKEN or existing `gh auth` credentials; no credential argument, prompt
or value is printed. GitHub needs read access to private ZininCode/north-webshop Actions. Live
repository authentication/retrieval has not been exercised in this task; API tests use fixtures.

Selection checks the existing ci.yml workflow ID/path, same source/head repository, main branch,
push/workflow_dispatch event, completed successful conclusion and full commit. It never uses PR/fork
artifacts or substitutes an older run when selected artifacts are missing. Explicit IDs receive the
same checks. The selected ID stays fixed during both downloads; a final metadata recheck rejects a
changed attempt or unsuccessful conclusion. API pagination is supported (latest eligible selection
searches up to 1,000 successful runs). No GitHub writes or workflow triggers are issued.

Both artifact records must identify the same repository/run/main commit and be non-expired/unique.
The resolver downloads ZIPs through the artifact API, verifies GitHub's ZIP digest when available,
and calls the existing backend/frontend --check-only validators for internal payload checksums and
archive safety. It never forwards the GitHub bearer token to a redirected storage host or prints
signed download URLs. Missing API digests are recorded explicitly; internal SHA-256 and API-origin
checks remain mandatory. These checks are provenance/integrity validation, not code-signing or an
independent attestation that workflow contents are safe.

Default output is the Git-ignored `artifacts/ci-<run-id>-attempt-<attempt>/` directory containing:

- backend-<full-sha>.zip and frontend-<full-sha>.zip, unchanged CI ZIP bytes.
- deployment-manifest.json: repository/workflow/run/attempt/commit, artifact IDs, GitHub digests,
  downloaded ZIP SHA-256 and internal payload SHA-256.

--output-dir chooses another local directory. Existing output is reused only when freshly retrieved
provenance and archive hashes match; different/corrupt caches are not overwritten. The run attempt
is the successful run's metadata; it is not an attestation that every job artifact was uploaded in
that same attempt (GitHub can rerun only failed jobs). Both must belong to the same successful run
and commit. The current CI retains artifacts for seven days: expired artifacts require a retained
verified copy, not a rebuild presented as the old artifact. The resolver itself stops on expiry.

GitHub API references: [workflow runs](https://docs.github.com/en/rest/actions/workflow-runs) and
[artifacts](https://docs.github.com/en/rest/actions/artifacts). No CI workflow changes were made.

## Phase 2: backend upgrades

The existing first-deployment invocation remains the default. New explicit upgrade mode:

```bash
bash script/deploy-staging-backend.sh --upgrade --ci-run-id RUN_ID --yes artifacts/ci-RUN_ID-attempt-ATTEMPT/backend-COMMIT.zip
```

Use the run ID/commit/files from the resolver manifest. This low-level wrapper accepts previously
verified operator-supplied artifacts too; its --ci-run-id is recorded metadata, not an independent
GitHub authorization check. The resolver is the trusted retrieval/provenance step. --check-only
never contacts SSH. Personal interactive sudo remains until the separately approved restricted
identity/root-owned-helper phase; --yes --non-interactive requires existing sudo -n authorization.
Do not grant NOPASSWD permission to run these currently uploaded helpers.

An upgrade:

1. Reuses existing runtime/service/Java/path safety checks, upload checksum verification and the
   North Trade deployment lock. Requires an existing active current release; verifies existing local
   readiness. It reports boot enablement but never enables/reconfigures the unit.
2. Installs an immutable root:northtrade release (directory 0750, JAR/metadata 0440). Existing target
   directories are reused only if their protected metadata and bytes match. It refuses to overwrite
   a different artifact or deploy the already-current commit. A preflight failure can retain a
   reviewed candidate directory; it never replaces the running release merely to inspect it.
3. Confirms the previous JAR still validates against the database for a possible restart, and checks
   every existing versioned migration against the target JAR's script and checksum. Missing
   or modified applied migrations, failed history and unreviewed history types stop before service
   disruption. Checksums match Flyway 11.7.2's UTF-8/line-ending-independent signed CRC32 algorithm.
   Flyway 12.11.0 (Spring Boot 4.2.0) gives the same checksums for all current migrations
   (agent-checked with both Flyway jars, 7 December 2026).
   Applied repeatables must still be packaged; changed/new enabled repeatables count as pending.
4. Records previous/candidate release metadata, the exact Flyway history and a private environment
   fingerprint in root-only /run/northtrade-deploy.XXXXXXXX/transaction.json. Actual environment
   values are never logged/copied/replaced. The existing seed location is preserved. No admin or
   catalogue initialization helper is invoked.
5. Stops only North Trade, confirms PID/port release, takes the existing protected full MySQL backup
   with SHA-256 manifest, rechecks history/configuration before activation, then atomically changes current and starts the candidate. A single-instance
   restart has brief downtime; atomic symlink replacement does not mean zero downtime.
6. Verifies bounded local/public no-store UP readiness, installed JAR/pointer integrity, existing
   SNPVars public origin reachability and all target active versioned/repeatable migrations. Target
   migrations are derived from the JAR, rather than a fixed V1/V2 row count.
7. On success atomically writes root-owned 0600 /opt/northtrade/last-backend-deployment.json and a
   private verified.json in the transaction directory. It records both releases and before/after
   migration state. Retained release DEPLOYMENT.txt describes creation provenance; a later run with
   the same immutable bytes may have its requested provenance recorded in the transaction instead.

Runtime configuration, existing customers/orders/admin roles and stock remain in the database;
backups are not restored during upgrades or recovery. Flyway executes approved pending migrations
normally. SQL migrations/seed remain unchanged by this task. Placeholder-based SQL migrations,
non-SQL history or unconventional migration naming require a later explicit implementation review.

## Automatic and explicit rollback

Automatic failure recovery first stops only North Trade and confirms it stopped before inspecting
history. It restores the previous link and starts/verifies that backend only if:

- The previous protected release/JAR still matches the recorded metadata.
- Flyway history and the private configuration fingerprint are unchanged.
- Candidate startup was never attempted, **or no migrations were pending before candidate startup**.
- The current link is still one of this transaction's expected releases.

The pending-migration rule matters: MySQL can commit DDL before Flyway records its history. Equal
history after a failed startup is not sufficient proof that no schema changes occurred. Changed
repeatable data migrations are treated conservatively too. Unknown/unavailable DB state blocks
rollback. No --force option bypasses compatibility and no database clean/repair/reset/restore is run.
A successful recovery still exits nonzero: the requested deployment failed, even if the previous
backend is healthy. Backup/release/transaction state remain for review.

After a successful migration-free upgrade, explicit previous-release rollback is available:

```bash
bash script/deploy-staging-backend.sh --rollback --yes
```

It uploads code only (no JAR), selects the previous release from protected last-successful state,
checks that state matches the currently active release and enforces the same compatibility gate.
It then reuses upgrade backup/activation/health/history checks. It is not arbitrary commit deployment.
A successful rollback becomes the new transaction and can retain the reverse release for review.

On an unsafe rollback, recovery leaves North Trade stopped and retains the candidate pointer,
release, backup and DB for operator review. It does not silently run an older JAR against an
unreviewed migrated schema. Full compatibility declarations/expand-contract rollback for schema
changes are deferred; the first implementation supports the conservative unchanged-migration case.

## Preserved first-deployment paths

Without --upgrade/--rollback, existing no-current/inactive-service/empty-schema guards still apply.
The first-deploy backup and recovery semantics remain: stop only North Trade and remove only its
matching current pointer on failure, never restore the database. The specialized first-release
resume wrapper still supports its reviewed retained release/backup, and now transports the common
migration helper as well. Neither bootstrap mode should be used for ordinary subsequent releases.

## Scope and remaining prerequisites

Implemented: resolver wrappers/Python module, extended backend wrappers/shared remote functions,
backend_release.py compatibility/transaction state, regression tests and this documentation.
The frontend publisher is reused only for local artifact verification in phase 1; it has not been
changed or executed against AWS. Existing downloads/artifacts remain Git-ignored.

Phase 3 now provides [private configuration management](staging-configuration-management.md) and
optional --env-file integration with one coordinated backend restart. Fixed privileged helper sources
are prepared but not installed. Deferred: unified deploy-staging.sh, deployment-wide frontend locking,
restricted SSH identities/root-owned helper provisioning, AWS OIDC and CD workflow. Current
backend lock protects backend/participating maintenance operations; it is not yet a whole backend+
S3 pipeline lock. Power loss/SIGKILL cannot run shell recovery, so retained state needs manual review;
ordinary EXIT/INT/TERM/HUP paths use guarded recovery. Protected /run state is temporary across reboot;
the last-successful record persists under /opt, and release/JAR/backup files are retained there/on VPS.

The last read-only VPS check from the planning task reported active/running but UnitFileState=disabled.
No new VPS check or enablement change was performed in phases 1/2. Enabling boot startup remains an
initial administrative provisioning task. First real upgrade/rollback and live GitHub authentication
need separately approved end-to-end verification. No source/artifact rebuild or Git commit occurred.

## Local verification

- 6 artifact tests with mocked GitHub API/downloads and real internal archive validators: selection,
  failed/fork/PR rejection, expiry/provenance mismatches, archive/payload corruption, manifest/cache
  behavior and bearer-token isolation across redirects.
- 80 existing/extended deployment tests: original bootstrap/authorization/security behavior plus
  upgrade and code-only rollback transport. Existing frontend validation tests: 15 passing.
- 12 backend release unit tests plus one isolated MySQL/Flyway test: actual Flyway dependencies
  extracted from the pre-existing verified CI JAR, no application build. Tests check real CRC32 values,
  a synthetic V3 upgrade and repeat run, preservation of customer/order/order-line/admin/stock data,
  unknown/new/failed migration rollback blocking, configuration changes, atomic state, previous-release
  selection and guarded recovery. Root/systemd/SSH recovery operations are mocked locally; no real
  service is stopped or deployed. The isolated test uses its own temporary server/socket/loopback port
  and synthetic data, never the running shop or SNPVars database.

Reference checksum algorithm:
[Flyway 11.7.2 ChecksumCalculator](https://github.com/flyway/flyway/blob/flyway-11.7.2/flyway-core/src/main/java/org/flywaydb/core/internal/resolver/ChecksumCalculator.java).

## Live authentication setup

On 2 December 2026 both explicit run 46494995206 and automatic latest-successful invocations stopped
before any GitHub request: neither supported token variable was set and gh was not installed.
No live run/artifact verification or manifest generation is claimed. No offline tests were repeated.

Create a short-lived fine-grained GitHub token restricted to ZininCode/north-webshop, with repository
Actions permission set to Read-only (Metadata read is included automatically). Enter it only at the
hidden prompt in your own WSL terminal. No extra software installation is needed:

```bash
set +x
read -r -s -p 'GitHub read token (hidden): ' GH_TOKEN </dev/tty
printf '\n'
export GH_TOKEN
```

Then, in that same terminal/project directory:

```bash
bash script/resolve-staging-artifacts.sh --ci-run-id 46494995206 --output-dir artifacts/live-explicit-46494995206
bash script/resolve-staging-artifacts.sh --output-dir artifacts/live-latest-successful
unset GH_TOKEN
```

Do not put the value in chat, shell command arguments, Git or staging.env. Exporting it in a separate
terminal does not update an already-running agent's process environment. The two commands can be
run locally and their non-secret results/manifests subsequently reviewed by the agent. Both remain
retrieval-only operations. This is a local verification credential, not the future Actions CD design:
that workflow will use its own GITHUB_TOKEN for artifact reads and AWS OIDC for AWS access.

References: [fine-grained token management](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
and [Actions artifact read permissions](https://docs.github.com/en/rest/actions/artifacts).

## Live retrieval result — 2 December 2026

The operator completed both retrieval commands after privately providing authentication and then
unsetting GH_TOKEN. Agent inspection of the resulting bundles confirms identical manifests for
run 46494995206 attempt 1, commit 2b6783b5761420cd810bc0103a3209fc15ada3f8. Recorded backend/frontend
artifact IDs are 15414840787 and 15413387979. Both ZIP hashes match recorded GitHub digests and both
internal payload checksums match the original known CI artifacts, in both selection directories.
No unexpected files. Explicit and automatic selection both resolved this run at execution time.

Results: [explicit manifest](../artifacts/live-explicit-46494995206/deployment-manifest.json) and
[automatic manifest](../artifacts/live-latest-successful/deployment-manifest.json). These local files
are intentionally Git-ignored and will not be available in a clean clone. This resolves the prior
operator-run authentication/retrieval blocker; no additional API request or token inspection was
performed by the agent. No download/offline test rerun, rebuild, deployment, VPS change or commit.

</details>
