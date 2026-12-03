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

## Optional classroom/shared-network profile

The restrictive defaults above intentionally stop a single shared IP after a
small number of attempts. For a controlled classroom, office onboarding, or
exam lab that must admit 100 distinct users within one minute, a deployment
owner may use this separate profile:

```text
AUTH_LOGIN_RATE=120/m
AUTH_REGISTER_RATE=120/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
API_LOGIN_RATE=120/min
API_REGISTER_RATE=120/min
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
```

The 120-per-minute network budgets provide 20% headroom for 100 users in one
fixed window. The profile assumes one request per user, valid credentials or
valid registration data, a trusted shared network, and a reachable shared
Redis service across every worker. It does not raise the per-identifier
budgets: repeated attempts against one email remain limited across IPs.

This profile increases the burst an attacker can send through one IP and can
increase resource use from automated registration or password guessing. Use
it only for a known deployment, retain identifier limits, monitor Redis and
application capacity, and tune the values to the actual traffic and abuse
model. The repository's classroom test proves local behavior; it is not a
capacity guarantee for a provider deployment.
