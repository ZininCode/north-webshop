# Unified staging deployment

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



Phases 1–5 have implemented delivery code. The operator confirms the first unified run completed:
verified CI artifacts, backend no-op/readiness, frontend publication, full invalidation and27 public
checks passed. The diagnostic confirmed completed durable state, no reservation and correct release
pointers. The two follow-up repairs below are prepared; execution is not yet reported. No new remote
checks or changes were performed for documentation reconciliation. Phase 6 CD/OIDC does not exist yet.

## First live completion response

Operation `945c70e2a01e461aa968d500dac2675f` succeeded on the VPS. The client reported a JSON parse
failure because verify_active printed progress to stdout before finish returned its JSON. The saved
completed record and pointer state were subsequently confirmed by the operator. Local source now
sends progress to stderr; strict JSON parsing is preserved. Install that fix through helper-only
maintenance, not application redeployment or finish replay.

The home warning is also confirmed: /var/lib/northtrade-identities is root:root 0700 while both homes
are root:root 0755; both users fail traversal at the parent. Structured SSH-T requests capture stderr
separately, so the warning did not cause JSON stdout contamination. The guarded0711 repair below
addresses traversal without adding write/listing access or changing SSH policy.

## Targeted logging and home-parent repair

The operator confirmed the saved first operation completed and both pointers are correct. Do not
redeploy, replay finish, abandon reservations or roll back. Install the local stdout-to-stderr fix
with the existing helper-only command below; it prints its protected backup location. Then repair
only /var/lib/northtrade-identities from the confirmed0700 to root:root 0711:

```bash
bash script/provision-staging-access.sh --helpers-only --ci-public-key ~/.ssh/northtrade-staging-ci.pub --local-public-key ~/.ssh/northtrade-staging-local.pub --host-key-sha256 "$(ssh-keygen -lf ~/.ssh/northtrade-staging-known_hosts -E sha256 | awk 'NR==1 {print $2}')" --yes
python3 script/repair_staging_identity_parent.py
```

Run the second command only after helper update success. Both use the previously verified host pin
and existing personal administrative SSH/sudo, without changing routine identity privileges. The
helper-only path does not change directory permissions or policies. The repair validates ancestors,
root:root ownership, reviewed modes, exact two-home membership, empty root-owned0755 homes and no
symlinks using directory descriptors. It rejects unexpected contents without reading/printing files.
It holds the existing shared flock and refuses any active reservation without releasing it.
Only the parent is fchmod'ed; homes/keys/credentials/policies/services are untouched.0711 permits
traversal without group/other listing or writes. Fresh/full provisioning now explicitly sets this
mode after validation so umask077 cannot recreate the bug. No full provisioning is needed here.

Optional targeted read-only verification (never invokes finish):

```bash
bash script/diagnose-staging-access.sh --operation 945c70e2a01e461aa968d500dac2675f
```

Expect the saved completed/pointer checks still passing, installed stdout-log flag false, management
status JSON true/home warning false, and both identities passing home traversal. Fourteen focused
regressions passed locally:8 identity-directory tests including umask077, 4structured-completion and
2 helper-only preservation tests. No remote repair, redeployment, rebuild, commit or push was run.

## Normal interfaces

Run from the WSL project directory after the approved helper update below:

```bash
bash script/deploy-staging.sh --yes
bash script/deploy-staging.sh --ci-run-id 46494995206 --yes
bash script/deploy-staging.sh --env-file /YOUR/PRIVATE/PATH/staging.env --yes
bash script/deploy-staging.sh --env-file /YOUR/PRIVATE/PATH/staging.env --config-only --yes
```

--yes is mandatory for changes. Without --ci-run-id, the existing resolver chooses the latest
successful trusted main ci.yml run. Explicit selection uses the same provenance checks. Both exact
CI ZIPs, GitHub/internal checksums and commit are verified; no builds are invoked. GitHub Actions
read authentication is needed for normal retrieval; local AWS CLI authentication is needed for
frontend publication. No credentials enter script arguments, journals, frontend files or SSH payloads.

Default SSH identity/key/pin are northtrade-config and the existing phase 4 paths. Override with
--ssh-target, --ssh-key and --known-hosts or the existing SSH-key/pin environment variables. CI uses
northtrade-ci and its dedicated key explicitly. --env-file is rejected for CI; configuration-only
mode does not instantiate the resolver, download artifacts, query GitHub or access AWS. Load the
protected management key into ssh-agent as before. Routine operations have no personal sudo prompt.

The shared staging.env.example, Google profile, synthetic Flyway locations, schema isolation and
existing private-file validation remain unchanged. Omitting --env-file does not read/transfer or
replace the VPS environment. A changed environment is prepared by the existing configuration
manager and applied during the backend's single stop/start; unchanged bytes remain a no-op.

## Coordinated flow and retained state

1. Check the installed closed-protocol version and active operation. Resolve the verified CI pair.
2. Read-only AWS/cache preflight precedes backend changes. On first unified use, identify the
   current frontend from index.html S3 metadata (commit and CI run). Obtain its verified CI artifact
   and verify exact public bytes using the existing frontend validator. Reuse the candidate download
   when it is also the current frontend. Missing metadata, unavailable/expired baseline CI artifacts
   or public-byte mismatch stop before backend changes; there is no rebuild or guessed baseline.
3. Acquire an actor-bound, persistent VPS operation reservation under the existing shared flock.
   Retain the candidate and previous frontend ZIPs root-only, by archive SHA-256, with internal
   payload verification. Backend cannot start until both archives are retained and intact. Existing
   backend/frontend baseline commits must match; an earlier partial/manual deployment needs review.
4. Deploy the backend first through the existing restricted wrapper. Its checksum, immutable release,
   protected DB backup, Flyway compatibility/history checks, atomic symlink, local/public readiness
   and guarded recovery remain. An already-current identical JAR is verified against migrations and
   local/public readiness without restarting. Changed configuration can restart that same JAR once.
5. Publish frontend assets before index.html, retain existing S3 objects, invalidate **/***, wait for
   completion and verify exact public bytes/cache headers. Existing no-cache HTML, hashed immutable
   assets, conservative other assets and CachingOptimized's accepted 1-second minimum remain.
6. Recheck the active backend JAR/migrations and local/public readiness after frontend verification,
   then mark the operation complete. Rotate the retained frontend
   pointer/previous pair and release the reservation. No-op redeployments preserve the previous real
   release pair. Configuration-only completion does not overwrite that pair.

Persistent root state: /var/lib/northtrade-deploy/active-operation.json,
operations/<id>.json, frontend/<archive-sha>.zip, frontend-current.json and last-operation.json.
Directories are 0700, records/archives 0600. These contain release metadata and configuration
transaction IDs, never environment values. Uploaded archives are data only; all privileged logic is
installed root-owned code. Installed backend transaction directories now use persistent
/var/lib/northtrade-deploy/backend.XXXXXXXX instead of /run; legacy first deployment retains its
original /run path. Configuration backups remain in their existing protected location. No DB
backup is automatically restored and no old releases/archives/S3 objects are deleted.

Local best-effort journals are artifacts/operations/<id>.json (Git-ignored, 0600). The fsynced VPS
record is authoritative; losing the local terminal, process or local journal does not erase it.
An SSH failure after completion may leave the client unsure whether finish succeeded: inspect status.

## Locking and interruption

One root-owned nonblocking flock serializes VPS changes. Root dispatcher children inherit the same
locked descriptor; backend/configuration helpers validate it and enforce the durable reservation.
The reservation continues through local S3/CloudFront work and survives client death/reboot without
expiry or automatic takeover. Separate local/CI operations and unwrapped backend/configuration/
rollback requests cannot bypass an active reservation. The legacy backend wrapper also refuses to
run while one is present. The low-level frontend publisher now requires an active unified operation.
Read-only checks may still run; permissions do not authorize a shell or additional sudo commands.

This is cooperative locking across these scripts, not an AWS service-side fencing token. A person
using raw AWS CLI credentials can bypass the scripts. A running publisher must actually stop before
--acknowledge-stopped is used; the VPS cannot prove a disconnected client's AWS process is dead.
GitHub Actions concurrency and OIDC policies will be added in phase 6. Do not mix old script copies,
manual S3 writes or exceptional administrative changes with a reserved operation.

```bash
bash script/deploy-staging.sh --status
bash script/deploy-staging.sh --resume OPERATION_ID --yes
bash script/deploy-staging.sh --recover-rollback OPERATION_ID --yes
bash script/deploy-staging.sh --rollback --yes
```

--resume republishes only the retained candidate frontend after a completed backend and stopped/
failed frontend publisher; it does not rerun backend or configuration. If frontend-running was left
ambiguous, confirm all old publishing processes stopped and add --acknowledge-stopped. If frontend
verification already finished, resume only records completion. Interrupted/failed backend/configuration
is never blindly replayed; inspect protected existing recovery state before another action.

--recover-rollback restores the recorded previous backend/frontend pair for a partial deployment
whose backend completed. The existing migration/configuration compatibility checks must pass before
backend rollback; frontend rollback follows successful backend verification. --rollback selects the
previous complete deployment pair, not arbitrary releases. Migration changes, missing metadata,
unknown DB state or incompatible configuration still block rollback. Configuration values are
preserved during artifact rollback; separate configuration rollback retains its original guards.

If recovery is deliberately handled outside this flow, --abandon OPERATION_ID --yes releases only
the reservation and archives the failed state. It does NOT undo application/configuration/DB/S3
changes. Ambiguous running phases additionally require --acknowledge-stopped; a live backend child
still holding the physical flock blocks abandonment. Partial state/drift can block the next normal
deployment until reconciled. A failed operation is never reported as a successful requested release,
even when the existing backend's automatic recovery restored the previous backend.

## Trusted helper maintenance

The initial phase 4-to-phase 5 helper update has already occurred per operator report. The current
logging fix and future reviewed helper changes use **administrative helper-only maintenance**;
routine identities cannot modify root-owned code by design. Prepared mode:

```bash
bash script/provision-staging-access.sh --helpers-only --ci-public-key ~/.ssh/northtrade-staging-ci.pub --local-public-key ~/.ssh/northtrade-staging-local.pub --host-key-sha256 'SHA256:YOUR_PREVIOUSLY_VERIFIED_FINGERPRINT' --yes
```

Do not execute until separately approved. This uses existing administrative SSH/personal sudo to
validate retained identities, back up/install only reviewed fixed helper code, and preserve keys,
accounts, SSH/sudo policies, staging.env, application/service state and boot enablement. It refuses
maintenance during an active operation. Helper-only mode validates existing directory modes
without chmod/creation, requires both existing identities and the existing policy, and prints its
protected backup path. Two additional focused follow-up tests verify permission preservation and
rejection without repair; the earlier 204-test phase 5 run is unchanged historical evidence.
It is not full reprovisioning. No new deployment privilege
or permission to execute uploaded code is granted to either routine identity. Existing phase 4
root ownership and explicit helper-directory 0755 protections remain.

## Live acceptance and remaining goals

Completed per operator report: explicit/latest artifact retrieval, both SSH identities' authorization/
denials, boot enablement and the first unified deployment. That run verified an identical backend
without restart, published the frontend, completed invalidation/all 27 public checks and durably
finished. Do not repeat deployment to correct its local response-format error.

Remaining, with separate execution approval:

1. Install the prepared logging helper fix and parent0711 repair; record targeted read-only results.
2. Exercise config-only/optional env modes with the operator's private file, without unnecessary
   credential rotation. Prove configuration-only does not access GitHub/artifacts/AWS.
3. Exercise concurrent-operation rejection and stopped-publisher interruption recovery. Do not kill
   the application or simulate migration damage just to create a failure.
4. Review a genuine second CI release and its migration compatibility before live upgrade/paired
   rollback. Same-release/no-op success does not prove that path.
5. Review/commit operational source only when authorized, integrate its tests with CI, then implement
   the separately reviewed phase 6 workflow_dispatch/OIDC delivery plan.

## Local verification and limitations

204 tests pass: 30 new orchestration/state/locking tests, 80 backend regressions, 25 configuration,
15 frontend, 19 restricted authorization, 17 provisioning, 6 artifact resolver and 12 release unit tests.
One opt-in MySQL/Flyway test was skipped because no migration/SQL logic changed. Shell syntax,
Python compilation and whitespace/link checks pass. Root SSH/systemd/AWS integrations are mocked;
the flock inheritance test uses real local descriptors/processes. These local tests do not establish
live integration; the specific operator-confirmed first live run is recorded above.

No retention cleanup is implemented; archives/backups accumulate intentionally. First baseline
requires available trusted CI artifacts and existing index metadata. A migrated/ambiguous backend
can require operator recovery; there is no force rollback, DB restore, zero-downtime guarantee or
automatic resume after reboot. Historical operation files are retained for administrative review;
--status shows the active record. No manually triggered CD workflow, AWS OIDC or automatic delivery
is implemented in this phase.

</details>
