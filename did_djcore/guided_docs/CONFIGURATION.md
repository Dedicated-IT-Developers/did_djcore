# DID-DJCore configuration reference

This is the authoritative configuration reference for DID-DJCore. The
package defaults are defined in `did_djcore/config/defaults.py`; environment
variables and `.env` values override them. The longer human and AI-agent
manuals explain workflows and may repeat small examples, but new settings and
default changes must be recorded here first.

## Authentication and API limits

```text
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h

API_PUBLIC_RATE=100/min
API_AUTHENTICATED_RATE=1000/min
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min
```

`AUTH_*_RATE` values are package fixed-window budgets. The login and
registration network budgets are shared by users behind one source IP. The
identifier budgets apply to a normalized email across IPs, limiting repeated
password-guessing attempts even when the source changes. API login and
registration also pass through DRF's `API_*_RATE` throttles; configure both
layers together.

## Secure production starting profile

```text
DJANGO_ENV=prod
CORE_ENABLE_RATE_LIMITING=true
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
```

Use a strong `SECRET_KEY`, explicit `ALLOWED_HOSTS`, an HTTPS
`CORE_PUBLIC_ORIGIN`, a persistent non-SQLite database, private authenticated
Redis, and SMTP settings. Keep API keys disabled unless needed:

```text
CORE_ENABLE_API=false
CORE_ENABLE_API_KEYS=false
CORE_ENABLE_CORS=false
CORE_TRUST_PROXY=false
```

When enabling API keys, use explicit scope permissions on each consumer view;
keys are server credentials, not browser credentials. When enabling a trusted
proxy, configure only the immediate proxy CIDRs and ensure the proxy
sanitizes forwarding headers.

See `HOSTING.md` for deployment and upgrade checks. Provider deployments,
provider Redis topology/TLS, and deployment-specific proxy, storage, ACL,
backup, CDN, and CORS behavior require staging verification.
