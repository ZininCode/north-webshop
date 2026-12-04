# Manual North Trade staging frontend deployment

> **Historical legacy runbook — retired from current use, 4 December 2026.**
> Its scripts and installed VPS helpers/legacy keys/sudo rule were retired under completed Step 7.
> Operator privileged output and independent post-cleanup access/health checks passed. Use [the native deployment guide](native-deployment.md)
> for current operation. Do not execute the historical commands below or reinstall legacy access.

<details>
<summary>Historical implementation, commands and evidence</summary>



Current phase5 publisher requires an active [unified staging operation](unified-staging-deployment.md)
for AWS writes; use deploy-staging.sh after its helper-only update. Direct --check-only and
--preflight-only remain available. The first-deployment commands/history below predate that lock.

Prepared 1 December 2026; no frontend upload or invalidation has been executed by the agent.
The user reports the backend successfully deployed, with local/public readiness and Flyway V1/V2
passing. That is operator-reported deployment evidence, not a new agent-run backend check.

Run from the WSL project directory after selecting an AWS identity with the required permissions:

```bash
bash script/deploy-staging-frontend.sh --yes --ci-run-id 46494995206 temp/frontend-2b6783b5761420cd810bc0103a3209fc15ada3f8.zip
```

The reusable shell entry point delegates to `script/deploy_staging_frontend.py` (Python standard
library). It accepts a ZIP path and --ci-run-id, infers the full commit from the standard artifact
filename, and supports --commit for another filename. The CI run argument records provenance;
ZIP contents do not independently attest the run ID. Use artifacts downloaded from successful CI.
For this reviewed commit, the payload hash is also checked against the previously verified value:

`d3580e2a3560a0d27ba7d85617f04b61cb29216f4bb1157075a4fdc876e4de7e`

This is the SHA-256 of frontend.tar.gz inside the ZIP, not the outer ZIP. --sha256 optionally
supplies an independently trusted payload digest for other artifacts. The internal SHA256SUMS is
always verified. No application rebuild occurs. The exact artifact currently contains 27 static
files. Source/configuration, backend JAR, ZIP, tarball and checksum manifests are not uploaded.

## Target and behavior

Fixed staging targets protect against accidental selection of another application:

- S3: `northtrade-staging-frontend`, region `eu-north-1`, bucket root.
- CloudFront: `E3B0X342PJH2DX`.
- Public site: `https://trade.northgenetics.org`.

The script uses a private temporary directory, validates archive paths/types/checksum and extracts
only regular static files. It validates authorization before AWS calls (--yes skips all prompts).
--check-only validates the artifact locally; --preflight-only performs read-only AWS/cache checks,
without uploads or invalidation. Existing AWS_PROFILE/environment/OIDC credential providers are
supported; credentials are never collected, stored in the repository or printed.

Before writes it checks AWS identity/bucket access, distribution alias and actual static-path
origin routing, legacy TTL settings or cache policies and any response-header policy. It requires
MinTTL <= 1 second for root/index.html, accepting the retained AWS-managed CachingOptimized
policy (MinTTL=1). Other files retain the existing lifetime checks. Cache-Control
must not be overridden/removed by response-header policies. It does not update any policies.
CloudFront maximum TTL can cap edge retention; caching-disabled policies are supported and noted.
The one-second HTML edge-cache minimum is an intentional staging tradeoff: CloudFront may serve
HTML from its cache during that second despite no-cache. The origin/browser header remains no-cache;
full `/*` invalidation, waiting for completion and exact public-content/header verification remain
mandatory. No custom policy is required or created. AWS documents the minimum-TTL behavior:
[CloudFront expiration rules](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Expiration.html).

Uploads use individual `aws s3 cp` operations, assets first and index.html last, with content types,
commit/run metadata, and these Cache-Control headers:

| Files | Cache-Control |
| --- | --- |
| index.html | no-cache |
| Vite content-hashed files at assets/<name>-<8-character-hash>.<extension> | public,max-age=31536000,immutable |
| Other static files, including unversioned images/fonts | public,max-age=300 |

Nested human-readable filenames such as assets/product-photos/wide-leg-trousers.png are conservative,
not falsely classified as hashed. Existing objects are never deleted; obsolete hashed assets remain
available for clients holding older HTML. Metadata/manifests remain local to the deployment process.

After index publication it invalidates `/*`, waits for completion, then verifies exact public index
and asset bytes and their Cache-Control headers against the extracted artifact. Each URL gets six
bounded attempts. A successful response with a generic SPA/error body does not pass a checksum check.
It does not call backend endpoints or change API/OAuth cache behavior. CLI exceptions identify the
operation and AWS error code; public failures name the path and transport/content/header condition,
without printing private CLI details. CI callers receive nonzero exits on failure.

Deployment is not a transaction: uploads can partially succeed, and index.html can be published
before a later invalidation/verification failure. The script does not delete or automatically roll
back anything. Retry the same verified artifact after resolving the reported failure; preserve old
assets. Run one frontend deployment at a time (future Actions CD should use staging concurrency).
No CD workflow is implemented here.

## Current authentication/permission blocker

Agent-run read-only checks: AWS CLI v2 is installed and STS identity authentication succeeded.
The selected identity is an existing SES SMTP-named IAM user, not an established deployment identity.
S3 HeadBucket returned 403; both CloudFront GetDistribution and GetDistributionConfig returned
AccessDenied. Consequently live cache settings and upload/invalidation authorization could not be
verified. Nothing was changed to overcome these failures; do not broaden SMTP permissions as an
implicit part of this script task. Select/configure an appropriate deployment identity separately.

The script needs these narrowly scoped operations (no delete/update-infrastructure rights):

- STS GetCallerIdentity (current caller identification).
- s3:ListBucket on arn:aws:s3:::northtrade-staging-frontend for HeadBucket.
- s3:PutObject on arn:aws:s3:::northtrade-staging-frontend/*.
- cloudfront:GetDistributionConfig, CreateInvalidation and GetInvalidation on the staging
  distribution ARN.
- cloudfront:GetCachePolicy and GetResponseHeadersPolicy for policies actually attached to the
  frontend behaviors. These read permissions use the applicable policy resource ARNs.

Effective bucket policies, organization boundaries or encryption requirements may also affect
writes. Read access is not proof of write authorization; the script reports actual upload or
invalidation denials if encountered. No test object is written merely to probe permissions.
The operator subsequently reports preflight reached the retained CachingOptimized policy and
rejected MinTTL=1; this compatibility check is now corrected. That report supersedes the earlier
read-access blocker for that operator run; the agent has not repeated AWS checks. MinTTL above one
second for HTML, wrong origin or Cache-Control header overrides still stop publication. AWS
configuration remains unchanged.

## Verification

Agent-run: real CI ZIP internal checksum/extraction inspection and --check-only passed (27 files);
15 offline tests passed covering archive safety/checksum, Vite cache classification, modern/legacy
cache rules, wrong-origin/header overrides, sanitized errors, asset-before-index ordering,
invalidation/wait/verification sequencing, upload failure and no-write preflight. AWS operations
in those tests are mocked. Shell/Python syntax and whitespace/local documentation links checked.
No frontend rebuild, AWS write, infrastructure/credential/backend/SNPVars change or commit occurred.

</details>
