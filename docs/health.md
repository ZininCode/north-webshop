# Readiness endpoint

`GET /api/health` is public and fits the existing CloudFront `/api/*` backend route.
It returns only `{"status":"UP"}` with HTTP 200, or `{"status":"DOWN"}` with HTTP 503.
Both responses include `Cache-Control: no-store`. No connection URL, credentials, exception,
database identity, environment information or component details are returned or logged by the probe.
No login, CSRF token or session creation is required for this GET. Other methods and nested health
paths are not made public. Existing authentication, administrator and mutation/CSRF rules remain.

## Design and timeout

The probe requires Spring Boot's `ApplicationAvailability` to report `ACCEPTING_TRAFFIC`, then
borrows a connection from the application's existing datasource and calls `Connection.isValid(1)`.
MySQL Connector/J performs a server ping with a one-second validation timeout. The connection is
returned to the pool with try-with-resources. Readiness is checked again before returning success.
Completed Flyway/JPA initialization is a startup prerequisite; a failed startup may leave no HTTP
listener at all, rather than a running endpoint returning 503.

A single daemon worker performs database access. The caller waits at most two seconds for the
entire database operation (pool acquisition, validation and connection return), then cancels it
and reports DOWN. There is no work queue. Concurrent probes while the worker is busy return DOWN
immediately, so repeated anonymous requests cannot spawn unbounded threads or connection attempts.
The worker is shut down with the application. No global pool or business-query timeouts change.

Cancellation is best effort: a JDBC driver/pool operation that ignores interruption can outlive the
response deadline. At most one such worker remains occupied; subsequent probes fail closed until
it exits. The two seconds bound the probe's database wait, not servlet scheduling or network latency.
Automated checks should allow a larger HTTP timeout and retry at intervals rather than probe in
parallel or conclude that one DOWN response requires rollback.

Actuator was considered. It offers useful general management and health groups, but this project
needs one minimal endpoint and does not otherwise use it. It would still require explicit readiness/
database grouping, route/security/detail configuration and a database-wait bound. A custom controller
and service reuse existing Spring availability/JDBC facilities without adding management endpoints
or dependencies.

## Deployment use and limits

Native, Docker and Kubernetes delivery check this endpoint; the environment guides own their
recorded live evidence. Public URLs are `https://trade.northgenetics.org/api/health`,
`https://docker-trade.northgenetics.org/api/health` and
`https://k8s-trade.northgenetics.org/api/health`. No fresh HTTP request was made for this audit.
Kubernetes backend readiness uses `/api/health`, while startup/liveness use TCP to avoid
restarting the app solely because MySQL is unavailable. [Kubernetes guide](kubernetes.md).

CloudFront/Caddy must preserve the status/body and disable caching, including 503 error caching.
Do not rewrite API errors to the SPA's index.html. The application cannot override a CDN policy
that forces caching. No infrastructure or deployment workflow was changed for this endpoint.

This is readiness, not a pure process-liveness signal: a database outage makes it DOWN. It verifies
connectivity through the app datasource, not all table permissions, business workflows, Google
availability, migrations for a different release, or release identity. A healthy response cannot
establish that a particular commit was deployed or that database rollback is safe. Login sessions
and synthetic data are not created by this check.

## Automated coverage

Controller/security tests cover exact anonymous UP/DOWN responses, cache headers, no session on
healthy probes, denial of other methods/nested paths/Actuator paths/private routes, and retained
CSRF enforcement. Service tests cover ready/refusing states, actual JDBC validation invocation,
failed/invalid connections, sanitized failure mapping, connection cleanup, interrupted callers,
shutdown, and blocked acquisition/validation that ignore cancellation without accumulating work.
The isolated MySQL suite also exercises the public endpoint against a real temporary database.

See [current status](implementation-status.md) for run results. The endpoint is deployed; outage/recovery drills remain separate from readiness checks.
