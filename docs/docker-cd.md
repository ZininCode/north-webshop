# Docker delivery from WSL

GitHub Actions tests/builds/publishes images on main. Delivery is automated with manual
triggering, not automatic continuous deployment. The Docker procedure requires no gh
CLI login, GitHub API calls, registry login or extra GitHub secrets. Native deployment's existing
gh-based artifact retrieval is unchanged. The operator verifies successful main publication in
the browser and runs the [22-line local launcher](../script/deploy-docker.sh), which deploys the
current Git HEAD or an explicitly given full commit SHA and prints it. It checks that both corresponding public image
tags exist, then sends only the SHA through restricted SSH to the retained
[83-line VPS helper](../script/deploy-docker-remote.sh). Public tag existence does **not** prove
Actions succeeded, which branch produced it, or migration compatibility; those are operator checks.

## Routine single-command deployment

Setup/access is complete. The operator reports the first live run succeeded for
24e961be4f6dcda077f9e27fd5ef7f046171c3e3, with both app images at that SHA and health checks passed.
Operator also confirms final MySQL metadata verification passed: the original container, start
timestamp and persistent volume were preserved. Final live validation is complete, combining that
operator report with agent post-deployment native/other-app health/PID checks.
Do not repeat it for validation. For a future approved release, check in your browser that the
main CI run (including publish) passed for the commit you deploy: the current Git HEAD by default, or the SHA you pass.
From the existing agent-enabled WSL terminal:

```bash
bash /home/q/app/webshopnew/script/deploy-docker.sh            # current Git HEAD
bash /home/q/app/webshopnew/script/deploy-docker.sh FULL_SHA   # a specific (older) version
```

[script/deploy-all.sh](../script/deploy-all.sh) runs this, then Kubernetes and native, for one SHA.

The key must already be loaded in the local agent. No gh login, API token, registry login or extra
GitHub secrets are required. The command checks both public tags, sends only that SHA to the fixed
helper, waits for backend/frontend and public health, then reports success. A main source push
publishes images only; it does not deploy them. Use [current evidence](implementation-status.md#docker-delivery--live-validated)
for verification provenance and remaining limitations.

## Flow and boundaries

```text
main -> tests -> build/push both SHA-tagged GHCR images (publication only)
operator verifies successful main run + SHA in browser
 -> WSL launcher checks both anonymous public manifests
 -> existing local Docker SSH key + verified host pin -> dedicated forced command
 -> root-owned helper -> Compose pull backend frontend
 -> backend healthy -> recreate frontend -> local/public health
```

Both packages are public per operator report. The launcher accepts only an explicit full lowercase
40-character SHA; no latest selection or Actions lookup. Docker manifest checks use an empty
temporary Docker configuration, not local registry credentials. They do not download image layers,
build images or change local containers. The actual VPS pull rechecks availability. Missing either
tag or invalid input stops before SSH; SSH failure is propagated without automatic retries.

No runtime environment or credential values are transferred. The helper constructs fixed North
Trade image names from the SHA and accepts no path or remote command. SSH private key/agent and
host pin remain local in WSL. No new authentication is needed for either public image check or pull.

The remote helper is installed by an administrator as `/usr/local/sbin/northtrade-docker-deploy`,
root:root 0755. Routine delivery does not upload scripts, Compose files or Nginx configuration.
Changes to those privileged files require reviewed administrator maintenance. No native webshop,
North Genetics, Caddy, DNS or AWS commands exist here.

The fixed directory is `/opt/northtrade-docker`, project `northtrade-remote`, port loopback 8083 and
volume `northtrade-remote_mysql_data`. Both images are pulled before activation. Only backend and
frontend are updated with `--no-deps --no-build --pull never --wait`; frontend is force-recreated
after backend to refresh Nginx DNS. MySQL is not pulled, restarted or recreated. No down, prune,
volume removal, environment rotation, automatic rollback or database restore is performed.

The original `.env.remote` remains unchanged. A second, root-only env file supplies only the two
image references, overriding its old image tags through Compose's multiple `--env-file` support.
Configuration is checked with `config --quiet`, never printed. Docker commands run with a clean
environment and the fixed local Unix socket, without the administrator's personal Docker config.

## Local WSL prerequisites and command

Bash, Docker CLI (public manifest inspection) and OpenSSH are required. No gh authentication is
required for Docker delivery. The earlier installed gh CLI is left in place for native/other use;
no login, logout or credential changes are needed for this procedure.

The dedicated local Docker key already exists at `~/.ssh/northtrade-docker-deploy`, owned by q,
mode 0600; public key mode 0644. It is passphrase-protected. Public fingerprint:
`SHA256:U6ohvf9EeABb1xytB7v6ENaX6QpazKL8VpmJawmpu3s`. Do not regenerate or overwrite it.
The local alias/include are configured at mode 0600 under .ssh 0700, reusing the existing verified
VPS Ed25519 host pin. Existing administrator/native effective SSH settings are unchanged.

Keep an existing agent and its loaded keys; start one only if no usable agent is available:

```bash
if ssh-add -l >/dev/null 2>&1; then
  :
else
  case $? in
    2) eval "$(ssh-agent -s)" ;;
  esac
fi
ssh-add "$HOME/.ssh/northtrade-docker-deploy"
ssh-add -T "$HOME/.ssh/northtrade-docker-deploy.pub"
```

Run later deployments from this same agent-enabled terminal. An agent environment is not propagated
back to an already-running Codex session; no server login is needed to load a local key.

BatchMode requires the key to be loaded in the local agent before launching. The configured alias
is recorded below for reference; preserve existing administrator/native entries and do not duplicate it:

```sshconfig
Host northtrade-docker-control
    HostName vmi3456682.contaboserver.net
    User northtrade-docker-deploy
    IdentityFile ~/.ssh/northtrade-docker-deploy
    UserKnownHostsFile ~/.ssh/northtrade-staging-known_hosts
    GlobalKnownHostsFile /dev/null
    HostKeyAlgorithms ssh-ed25519
    BatchMode yes
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    ForwardAgent no
    ConnectTimeout 10
    ServerAliveInterval 15
    ServerAliveCountMax 3
```

Use the [routine single command](#routine-single-command-deployment) for future approved releases.
The launcher checks only the two public tags; it does not verify Actions or branch provenance. Older SHAs can be selected deliberately, so review
migration compatibility before using an older release. Keep one operator and no concurrent direct
Compose updates. The helper uses ordinary flock shared with administrator rollback; GitHub workflow
concurrency governs publishing only and does not serialize local operators. There is no distributed
transaction or durable recovery system.

## Completed installation reference — do not repeat

The dedicated helper/account/key/policies and root ownership were installed and access verified.
The following records the required boundaries for future administrator maintenance/new-host setup;
it is not pending work or permission to replay installation. Preserve existing credentials and apps.

1. Verify the running remote project, image references, MySQL volume, Compose version (2.24.4+),
   service health and public endpoints. Check the existing Compose/Nginx files match reviewed source
   without printing `.env.remote` or rendered configuration. Keep existing images and database data.
2. Install only the reviewed helper as root:root 0755 at the fixed path above. Its parent directories
   must be root-owned and not group/other writable. Make these existing deployment directories
   root:root 0755: `/opt/northtrade-docker`, `/opt/northtrade-docker/frontend`. Make the two Compose
   files and `frontend/nginx.remote.conf` root:root 0644. Set the **existing** `.env.remote` root:root
   0600 without rewriting/copying its values. This deliberately makes future configuration changes
   administrator-only; it does not change application credentials. Do not recursively chown data.
3. Create `/var/lib/northtrade-docker-cd` root:root 0700. The helper uses this private directory for
   its lock and non-secret image-reference files. No running container/volume is moved there.
4. Create dedicated account `northtrade-docker-deploy` with locked password, root-owned home `/`,
   shell `/bin/sh` for sshd's forced-command execution, and **only its own primary group**. No Docker,
   sudo, application or administrator group membership. Reuse the existing dedicated WSL key;
   install only its public key remotely. Never copy the private key or reuse native/admin keys.
5. Install only its public key at `/etc/ssh/authorized_keys/northtrade-docker-deploy`, root:root 0644,
   under the existing root-owned 0755 public-key directory. Prefix the single key with:

   ```text
   restrict,command="/usr/bin/sudo -n /usr/local/sbin/northtrade-docker-deploy" ssh-ed25519 PUBLIC_KEY
   ```

   Apply the following scoped SSH policy through administrator-reviewed configuration, preserving
   existing administrator/native rules. Do not blindly append duplicate Match/Include blocks:

   ```text
   Match User northtrade-docker-deploy
       AuthenticationMethods publickey
       PubkeyAuthentication yes
       PubkeyAcceptedAlgorithms ssh-ed25519
       AuthorizedKeysFile /etc/ssh/authorized_keys/%u
       AuthorizedKeysCommand none
       PasswordAuthentication no
       KbdInteractiveAuthentication no
       ForceCommand /usr/bin/sudo -n /usr/local/sbin/northtrade-docker-deploy
       DisableForwarding yes
       PermitTTY no
       PermitUserRC no
   Match all
   ```

6. Install this single grant as `/etc/sudoers.d/northtrade-docker-cd`, root:root 0440:

   ```sudoers
   northtrade-docker-deploy ALL=(root) NOPASSWD: NOSETENV: /usr/local/sbin/northtrade-docker-deploy ""
   ```

   The quoted empty argument specification grants **no arguments**. It does not grant arbitrary
   Docker, shell, env, file-management commands or `--rollback`. Do not add SETENV or sudo wildcards.
7. Validate `sshd -t`, `visudo -c` and effective account policy before reloading SSH. Verify a fresh
   administrator connection and unchanged existing roles/apps afterward. Inspect the complete sudo
   listing, locked password and group membership. As this account, confirm no writable access to the
   helper, its parents, Compose/Nginx/environment files, their directories, keys/rules or state, and
   no direct Docker socket access. Root ownership alone is insufficient if a parent is writable;
   the helper also rejects symlinks/non-root/group-or-other-writable trusted paths at runtime.
8. Test the dedicated key with invalid SHA input: it must authenticate, then fail before any Docker
   operation. Verify shell/arbitrary command, PTY, forwarding, arbitrary sudo and helper-argument
   access are unavailable, using harmless probes only. Never test denials against another app.
9. Configure the local WSL alias/key/agent and verified known-hosts file as above. Verify ownership
   and private-key permissions without displaying its contents. Do not use an unverified ssh-keyscan
   result or disable strict host checking. Keep secrets out of Git, logs and screenshots.
10. Record role/helper/configuration permission checks and fresh administrator/new-role access.
    Only after acceptance, separately approve the first exact-SHA invocation of the local launcher.
    Successful GHCR publication alone never initiates delivery. No GitHub secret/variable setup or
    workflow enablement is required. Installation or the first live run is not authorized by these
    reference instructions.

## Installation evidence

The operator ran a temporary setup script from /tmp/northtrade-docker-setup.nf8xaPHO; its source/body
and credentials are not shipped in Git. The helper/public key/scoped policy hashes matched local
inputs. Agent checks confirmed the installed helper hash, root ownership/modes of configuration and
parents, role primary group only, active SSH Include, fresh administrator access and unchanged
service PIDs/health. Operator agent-loaded-key invalid-SHA response confirmed forced root sudo/helper
access without a deployment. First actual exact-SHA delivery is subsequently operator-confirmed.
No private key left WSL, no GitHub secrets were added, and native roles/configuration were preserved.
Do not regenerate keys or rerun the temporary installer.

## Health, state and manual rollback

Compose waits up to 240 seconds per service. The helper then requires UP from loopback/public Docker
readiness and successful public homepage GET. OAuth/browser scenarios remain manual. Expect brief
downtime and lost in-memory sessions during backend replacement.

On the first deployment, `current.env` is bootstrapped from the running backend/frontend image
references, including the original manually loaded tags. It records references only, not container
environments. `previous.env` retains the last accepted pair before activation; `current.env` changes
only after health passes. Failed/repeated attempts do not replace the accepted pair with mixed live
container references. Do not prune images needed for rollback or manually edit these files.

If pull fails, neither container is changed. If activation/health fails, the local launcher fails and the stack
may be partially updated; no automatic rollback occurs. An administrator must inspect the Docker
project and migration compatibility. For an eligible rollback, run in the VPS administrator terminal:

```bash
sudo /usr/local/sbin/northtrade-docker-deploy --rollback
```

This uses the retained previous image pair and local images with the same update/health commands,
under the same lock. It does not pull or restore MySQL. After success, current/previous references
are updated so the displaced pair remains recorded. The restricted deployment account cannot invoke this
argument. A live rollback exercise needs separate approval; none has been performed for this Docker delivery path.

Existing Flyway may migrate on backend startup. Volume preservation is not schema compatibility or
a database backup: code rollback cannot undo SQL/data changes. Do not use this command blindly after
incompatible migrations. Automatic backups, retention, zero downtime and restore recovery are outside
this small CD implementation; keep the existing manual operator recovery responsibility.

For WSL/SSH failure, inspect service state and whether the helper still holds its lock before
retrying; a disconnected SSH session does not prove deployment stopped. Never override the lock or
mix native/legacy helpers into Docker recovery. GitHub publishing remains independent; a main push
or successful publication never deploys to the VPS without the operator's local invocation.

## Recorded validation and remaining acceptance

See [implementation status](implementation-status.md#docker-delivery--live-validated) for
historical local checks; no new tests or remote checks in this documentation audit. Shell/Compose/command-double checks do not establish real SSH confinement,
sudo authorization or live behavior by themselves. Setup/access and first live delivery now have
separate operator/agent evidence as recorded above. Live rollback, full browser scenarios and DB
restore remain unverified. No installation scripts or extra test suite are shipped in the repository.
