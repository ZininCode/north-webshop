# Initialize the staging synthetic catalogue

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



Prepared 1 December 2026; no remote initialization performed by the agent.
The operator reports frontend/backend deployment, SPA routing and Google login working. The empty
catalogue is expected with only the versioned schema migrations enabled.

From the WSL project directory:

```bash
bash script/initialize-staging-catalogue.sh --yes
```

This targets only `nz@vmi3456682.contaboserver.net`, `northtrade.service` and `northtrade_staging`.
Interactive sudo stays in the SSH terminal. No credentials are requested or stored by the script.
--yes is mandatory and removes confirmation prompts; --non-interactive additionally selects
sudo -n for a future authorized CI caller. --check-only validates local arguments/seed availability
without SSH. There is no rebuild and no application artifact upload.

## Procedure

The shell wrapper uploads only two Python helpers, verifies their transport checksums and passes
the SHA-256 of the existing local sample-data migration. The remote helper reads that migration
from the **currently deployed JAR**, checks it matches the local reviewed migration, and verifies
the active JAR against its release checksum manifest. It never directly imports the seed into real
tables: Spring Boot/Flyway executes the packaged repeatable migration on service startup.

1. Hold the existing North Trade deployment/configuration locks and check the dedicated DB target,
   exact google profile and expected service environment-file reference. No credentials are printed.
2. Evaluate the original synthetic SQL in connection-local temporary MySQL tables, then compare
   with existing catalogue rows. Temporary tables disappear when that inspection connection exits.
   No customers/orders are queried or modified by this inspection. The expected values come from
   the seed itself, rather than a second maintained data list.
3. Stop before any service/configuration change if category IDs 1–3 conflict, their names occupy
   other IDs, product IDs 1–14 contain different seeded fields, or synthetic names already exist at
   other product IDs. MySQL-collation name conflicts are also detected. Errors identify the reserved
   ID/rule/field, never private values. Matching records and unrelated catalogue rows are retained;
   existing product stock is intentionally preserved, including zero stock after orders.
4. Validate the prospective environment file with native systemd EnvironmentFile semantics before
   stopping the app. Stop only North Trade to avoid concurrent shop/admin writes, then repeat the
   catalogue conflict check to close the admin-write race.
5. Create a protected full staging database dump under `/var/backups/northtrade/pre-catalogue-<commit>-<UTC>.sql`
   and its SHA-256 manifest. Root-only permissions, existing dedicated root socket backup access and
   bounded execution are retained. The backup remains on the VPS and is **not restore-tested**.
6. Atomically append this one assignment to `/etc/northtrade/staging.env` if it is not already effective:

   ```properties
   SPRING_FLYWAY_LOCATIONS=classpath:db/migration,classpath:db/local
   ```

   Every original byte remains as the prefix of the candidate; other effective values must remain
   identical. Existing file ownership/permissions are retained. `SPRING_PROFILES_ACTIVE=google`
   remains unchanged. The original source is checked for concurrent changes before replacement.
7. Start only northtrade.service again. Flyway applies `R__synthetic_catalogue.sql`; no local profile
   is activated. Check bounded local/public GET /api/health for status UP and confirm the successful
   repeatable Flyway history entry plus all 8 expected categories and 14 synthetic products.

The counts refer to the **expected synthetic set**, not total table sizes: unrelated pre-existing
catalogue records are preserved. No customer accounts, orders or order lines are seeded, deleted or
updated. Flyway tracks the repeatable migration, so unchanged future deployments do not run it again.
Its existing duplicate-key handling also preserves matching rows/stock. Admin edits to other seeded
fields are reported as conflicts if the initializer is explicitly rerun; they are not overwritten.

## Failure and future deployments

Failures before the stop/configuration stages leave the running application untouched. A later
failure may leave North Trade stopped, or the Flyway setting saved with a partially applied migration.
The script reports its failing stage, does not restore/reset/repair the database and does not restore
an old credential file. Review the retained backup, service status and Flyway state before retrying.
If Flyway already records the seed but expected rows are missing, initialization stops rather than
silently claiming success or recreating deleted records. Do not repair migration history to bypass it.

Keep the Flyway setting in staging.env for future deployments and validation. The deployment runtime
validator now accepts exactly the schema-only location or this reviewed schema-plus-synthetic location;
other locations and unsafe profiles remain rejected. Backend post-start migration verification now
counts versioned V1/V2 independently of successful repeatable history rows, while still rejecting any
failed history. No future CD workflow is implemented here.

## Validation

Agent-run: 12 offline catalogue tests and one isolated, socket-only temporary MySQL test passed.
The MySQL test uses synthetic fixtures, actual source schema/seed SQL and inspection queries: it
checks empty/partial catalogue eligibility, seed rerun deduplication, stock preservation, preservation
of an unrelated product/category/customer/order/order line, and precise conflict rejection. It does
not run Spring Boot or Flyway itself; its minimal history fixture represents successful seed history.
The initial isolated-server attempt was blocked in the sandbox; the isolated test passed with approved
execution. A temporary-table subquery handling issue found during local testing was corrected before
this successful run. No running local/staging/SNPVars database was used.

78 deployment/runtime offline tests passed, including explicit staging location acceptance and rejection
of other locations. Shell/Python syntax, local --yes --check-only, whitespace and documentation links
passed. No app build, staging execution, remote configuration/DB changes, deployment or commit occurred.

</details>
