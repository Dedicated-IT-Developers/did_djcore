# Logging and observability (unreleased 1.2.0 work)

This guide matches this development tree; metadata remains 1.1.0. Do not apply
these new settings to the published 1.1.0 wheel. Start with [configuration](CONFIGURATION.md)
and [lifecycle](LIFECYCLE.md). Features here do not make the release production-ready.

## Defaults and minimal setup

Keep the original `from did_djcore import *` settings import. Set environment
variables **before** that import. Process environment still wins over .env.

| Variable | Default | Contract |
|---|---|---|
| CORE_LOG_FORMAT | text | text or json; changes the ordinary console formatter. Security console is already JSON. |
| CORE_REQUEST_ID_ENABLED | false | Install outermost sync/async correlation middleware and logging filter. |
| CORE_RATE_LIMIT_LOG_EVENTS | false | Warning events for denied rate budgets or unavailable cache; no events for allowed requests. |
| CORE_LOG_FILE | empty (disabled) | Absolute .log filename, existing private parent directory, no `..`, outside project media/staticfiles. |
| CORE_LOG_MAX_BYTES | 10485760 | 1024..1073741824 bytes; validated when file logging is enabled. |
| CORE_LOG_BACKUP_COUNT | 5 | 1..100 backup files; validated when file logging is enabled. |

Existing `core.security` JSON, `core.app` text, Django levels and non-propagating
handlers remain the defaults. StreamHandler continues writing to stderr: both
stdout and stderr are suitable for collection by container runtimes. No file is
opened, no directory created, no dependency contacted, and no audit DB row written
by disabled features. A configured file is opened lazily at first emission.

Local development: leave defaults or enable CORE_REQUEST_ID_ENABLED=true.
Shared development: enable correlation and CORE_LOG_FORMAT=json; use separate
private collectors/retention from production. Public websites and school systems:

```dotenv
CORE_LOG_FORMAT=json
CORE_REQUEST_ID_ENABLED=true
# Optional; high attack traffic can generate substantial log volume.
CORE_RATE_LIMIT_LOG_EVENTS=true
```

For one-process traditional hosting only, an example is
`CORE_LOG_FILE=/var/log/school/app.log` (pre-create a private directory writable by
the service account). Windows accepts an absolute path such as
`C:/private-logs/school/app.log`. Never put logs in a web-served directory, even if
its name differs from media/staticfiles. Run Django checks after all overrides:
core.E036 checks middleware order; core.E037 checks the effective public roots.
The builder validates path structure and rotation bounds, not ACLs or disk capacity.
Invalid values fail startup with setting names, not their supplied values.

The optional rotating file receives **core.app and core.security only**, in JSON,
in addition to console output. Collect one sink or deduplicate downstream. It does
not duplicate every Django/server access log. Rotation is size-based, not age-based:
maximum approximate local storage is (backups + 1) times maxBytes, plus an oversized
record. Python RotatingFileHandler is **not multi-process safe**. For multiple
Gunicorn/Uvicorn workers, containers or replicas, use console collection and an
external collector. Do not share one rotating filename across workers. Configure
OS ACLs/umask, disk monitoring, backup exclusions, retention deletion and restricted
operator access. IP addresses, user IDs and hashed emails remain personal metadata.
An email SHA-256 is pseudonymization, not anonymization or a secret-key hash.

## Request correlation and proxies

The generated ID is 32 lowercase hexadecimal characters. The response contains
X-Request-ID; request.request_id, JSON audit records and the text correlation
filter carry the same value. Only an immediate socket peer covered by existing
CORE_TRUST_PROXY=true and CORE_TRUSTED_PROXY_CIDRS may supply X-Request-ID.
All other peers or invalid IDs receive a newly generated ID. This trusts neither
X-Forwarded-For nor user-supplied headers to establish the peer. Keep
`did_djcore.observability.RequestIDMiddleware` first, before proxy normalization.
The upstream proxy **must strip/overwrite client X-Request-ID**, generate a fresh
ID per request, and must not encode identities or secrets in it. Accepting an
arbitrary forwarded client ID at a trusted proxy defeats the provenance policy.
Do not use correlation IDs as authentication, authorization or idempotency tokens.

ContextVar isolation supports sync/thread and concurrent async requests; cleanup
occurs in finally, including errors. Context ends when the response is returned:
streaming-body iteration and detached background tasks are not covered. Async
child tasks inherit their creation context; jobs must explicitly clear/set their
own context and must not retain request objects. No WebSocket correlation contract.

Same-origin clients can read X-Request-ID. Package CORS exposes it only to existing
allowed API origins when correlation is enabled; it does not allow untrusted
browser-generated IDs or broaden origins/credentials. Custom CORS middleware must
configure its own expose-header policy. Reverse proxies should not cache or reuse
an ID header as if it were a per-request value.

## Events, redaction and failures

Use `did_djcore.auth.audit.audit(event, request=None, user=None, *, level="info",
extra=None)` for package-shaped events. Pass only approved scalar metadata, never
request bodies, credentials or arbitrary objects. `JSONAuditFormatter` and
`CorrelationFilter` are reusable logging components; request_id_context and
configuration internals are not stable consumer extension APIs.

| Events | Emission and severity |
|---|---|
| login_success / login_failure; api_login_success / api_login_failure | One event per package validated login attempt; INFO, no passwords. Invalid forms or throttled requests do not also emit login failures. No global Django signal receivers are installed. |
| register_success, account_activate_success | INFO, after transaction commit. Duplicate email attempts retain the existing hashed-email event. |
| password_change_success, password_reset_completed, initial_password_setup_completed | INFO after commit; failed validation/hooks do not emit completion. |
| activation_resend_*, password_reset_requested/unknown_email, initial_password_setup_invitation_sent | Existing INFO request/delivery-attempt events, not a guarantee of durable delivery. |
| account_credentials_revoked, account_deactivated, account_reactivated | INFO after commit; reactivation also records its credential revocation, two distinct state changes. |
| api_key_created, api_key_revoked | INFO after commit, owner ID only; no key identifier/hash/secret/name. Rotation emits revocation and creation. Bulk account revocation emits one account event, not one per key. |
| rate_limit_denied, rate_limit_unavailable | Opt-in WARNING per affected budget; unavailable includes allowed=true/false. No raw/cache-hashed identities, Redis URLs or exceptions. A DRF request can hit multiple independent budgets. |
| role_access_denied | WARNING; existing authorization event. |

Package audits redact sensitive field names recursively (including password,
secret, token, authorization, cookie, credential, body, session, api_key, headers),
hash email fields, redact supported activation/reset/setup token path segments,
and strip query strings/fragments. Objects and collections are dropped rather than
stringified; recursion/field counts are bounded. Raw X-Request-ID is never read by
audit. Redaction happens **before external handlers receive package records**.
Custom token-bearing URL shapes require consumer redaction; do not pass them to
audit unchanged. External access logs are outside this formatter's control.

JSON formatting discards arbitrary free-form messages/tracebacks, using
application_log for records without an explicit structured audit event. This avoids copying secrets
from exception strings, but removes diagnostic message text. Use controlled event
names and safe structured metadata, and monitor infrastructure separately. It
cannot recognize credentials hidden in innocuous custom metadata fields. Existing
plain text logging and third-party handlers are not universal redaction services:
never send them request bodies/headers, passwords or sensitive exception details.

Package audit is **best effort**: handler exceptions are suppressed, do not alter
authentication outcomes, and are not recursively logged. Standard handlers may
report their own failures to stderr. One failed handler may prevent later handlers
from running. Startup/configuration errors remain fatal; runtime sink failures are
not fail-closed authentication. Monitor collector/file health independently. There
is no durable queue, retry or exactly-once guarantee; retries of business operations
can generate more events. Completion events are discarded on transaction rollback;
post-commit failures cannot roll back committed data. No audit database table or
extra per-request DB writes have been added.

## External handlers and operational boundaries

Standard Django LOGGING overrides remain supported; configure them after the
minimal import (or through existing CORE_OVERRIDES/build_settings overrides).
Environment options configure the initial dictionary; later Python overrides win.
Keep the correlation filter and JSON formatter on any added handler. Example:

```python
# Unix host with an existing local syslog agent/socket; after package import.
LOGGING["handlers"]["collector"] = {
    "class": "logging.handlers.SysLogHandler",
    "address": "/dev/log",
    "formatter": "security",
    "filters": ["correlation"],  # when CORE_REQUEST_ID_ENABLED=true
}
LOGGING["loggers"]["core.security"]["handlers"] = ["collector"]
```

The local syslog example is host-specific and not a delivery guarantee. Never send
sensitive metadata over unauthenticated remote UDP syslog. For remote services,
choose bounded timeouts/queues, TLS, credentials outside log payloads and an explicit
queue-full policy. Standard Python QueueHandler/QueueListener can decouple slow
sinks; lifecycle/start-stop and delivery guarantees belong to the deployment.
No external SDK, new dependency or mandatory network exporter is installed.
Avoid adding the same handler through both a logger and its ancestor with propagate.

DB audit storage is deferred: no concrete compliance/retention requirement justified
its write amplification, sensitive access controls, deletion, transaction coupling
and outage policy. Health endpoints are also deferred: use the host's inexpensive
process liveness check and consumer-owned, private readiness checks with bounded
DB/Redis timeouts. Never put dependency queries in liveness or expose credentials,
backend addresses or exception bodies through health responses.

## Upgrade and verification

Defaults do not add middleware/files/rate-event volume. New session login/key/account
events add INFO records; success events now wait for commit. Consumers parsing log
payloads should review recursive redaction and collection removal. Invalid request
IDs are replaced rather than echoed. Existing 1.1.0 apps need no settings changes.
Test logging failure, proxy rewriting, retention/ACLs and worker topology in a
disposable deployment before opting in. Run tests/test_observability.py,
python -m tests.benchmark_observability, full tests and bundled artifact checks.
The benchmark excludes I/O and is not a production capacity claim.
