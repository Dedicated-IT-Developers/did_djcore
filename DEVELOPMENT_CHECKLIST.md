# DID-DJCore upgrade checklist

Release-candidate target: `1.0.0rc2`.

This checklist reconciles the approved upgrade work with the current source
and `DEVELOPMENT_HANDOFF.md`. “Implemented and tested” means there is local
automated evidence. “Implemented; deployment-dependent verification pending”
means the package behavior is covered locally but the deployment/service
boundary was not available. “Intentionally project-owned” identifies a
consumer/deployment responsibility rather than a package defect. “Still
missing” identifies follow-up work rather than an unverified external
environment. Rows use short qualifiers after these four classifications when
they make the remaining boundary clearer.

| Requirement | Status | Evidence and remaining boundary |
| --- | --- | --- |
| Preserve package rename and original Django app/migration label | Implemented and tested | `did_djcore/migrations/`; `tests/test_consumer_upgrade.py` migrates a disposable old-package consumer and checks migration records. |
| Upgrade legacy consumer data, passwords, and auth behavior | Implemented and tested locally; production database migration remains unverified | Disposable old `origin/main` API sample upgrade verifies password hash, authentication, package table, and API login. Fresh PostgreSQL 16.16 and MariaDB 11.8.10 containers passed the opt-in consumer-upgrade test with unique database creation/cleanup, localhost-only URLs, explicit acknowledgement, and labeled-container verification. |
| `DATABASE_URL` precedence and connection options | Implemented and tested locally; production mysqlclient/provider compatibility pending | `settings/builder.py` parses SQLite/PostgreSQL/MySQL URLs; explicit `DB_*` values override URL components; PostgreSQL `sslmode`, MySQL CA/cert/key/charset, and connect timeout are mapped. Disposable PostgreSQL 16.16 with psycopg 3.3.9 and MariaDB 11.8.10 with PyMySQL shim exercised the paths. `mysqlclient` could not build because native development libraries were unavailable. |
| Replace deprecated email settings with `MAILERS` | Implemented and tested | `did_djcore/settings/builder.py`, mailer regression test, and `tests/test_hosting_config.py`; no deprecation warnings in the local suite. |
| Secure settings, HTTPS, cookies, HSTS, hosts, SMTP, and fail-closed Redis | Implemented and locally tested | `did_djcore/checks.py`, production settings subprocess check, and example `manage.py check --deploy` history. Provider secrets, TLS termination, and real service behavior remain unverified. |
| Session registration, activation, login, logout, reset, roles | Implemented and tested | `tests/test_auth_flows.py`; valid and inactive-account flows are covered. |
| API registration, login, JWT refresh rotation/revocation, password change, roles | Implemented and tested | `tests/test_auth_flows.py`; refresh reuse and password-change revocation are asserted. |
| Account-enumeration resistance | Implemented and tested | Generic inactive/invalid login responses and neutral registration/reset/activation behavior are tested and documented in the AI security guide. |
| Restrictive default rate profile | Implemented and tested | 100 distinct same-IP attempts reach 429 at `10/m`, `5/m`, `10/min`, and `5/min`; identifier budgets remain `20/m` and `5/h`. |
| Optional 100-user classroom/shared-network profile | Implemented and tested locally | `CONFIGURATION.md`, hosting guide, env example, and `test_classroom_profile...`; 100 valid session/API logins and registrations succeed with all applicable package/DRF layers. Not a provider capacity guarantee. |
| Cross-IP identifier limits and Redis concurrency/outage behavior | Implemented and tested | Local-memory and isolated Redis 7 tests cover same normalized identifier across IPs, Unicode case-folded identifiers, atomic buckets, and fail-open/fail-closed policy. Provider Redis TLS/topology/auth remains unverified. |
| Redis key prefixes, socket timeouts, health checks, and configuration | Implemented and unit-tested; provider behavior pending | `_cache()` maps `REDIS_KEY_PREFIX`, connect/read timeouts, and health-check interval into django-redis options; isolated Redis tests verify operation, not provider topology/TLS. |
| DRF/package throttle configuration overrides | Implemented and tested | `SafeRateThrottle.get_rate()` reads current DRF settings; classroom test proved the effective runtime profile rather than an import-time default. |
| Trusted proxy WSGI/ASGI handling | Implemented and tested locally | `tests/test_http.py` covers trusted peers, chains, malformed headers, and untrusted peers. Provider load balancer/header sanitization remains unverified. |
| Private media overlap, traversal, and object authorization | Implemented and tested locally | `tests/test_private_media.py` covers storage path controls and owner-authorized download. Web-server, CDN, backup, bucket, and filesystem ACL behavior remain unverified. |
| Permissions-Policy and private-response cache controls | Implemented and tested | `SecurityHeadersMiddleware`, `mark_private_response()`, configurable `CORE_PERMISSIONS_POLICY`, and `CORE_PRIVATE_RESPONSE_CACHE_CONTROL`; `private, no-store`, `private, max-age=N`, and `private, no-cache` semantics are documented, while public/shared directives are rejected. Consumers must still authorize the object. |
| Upload body, field-count, and file-count controls | Implemented and unit-tested | Builder maps `MAX_UPLOAD_BYTES`, `MAX_MEMORY_UPLOAD_BYTES`, `MAX_UPLOAD_FIELDS`, and `MAX_UPLOAD_FILES` to Django upload settings; content/ownership validation remains application-owned. |
| Production secret and exact-host validation | Implemented and tested locally | Production requires secret, HTTPS origin, explicit hosts, and rejects wildcard/leading-dot hosts by default; provider secret injection and TLS edge remain unverified. |
| Configurable session lifetime, CSRF cookies, and legacy hashers | Implemented and unit-tested | Builder exposes session/CSRF age and session behavior knobs, validates SameSite values, and retains PBKDF2-SHA1 for reading legacy rows while preferring stronger hashers. |
| Private filesystem and object-storage integration boundary | Filesystem implemented/tested; object storage intentionally consumer-owned | `PrivateMediaStorage` and overlap checks are package-owned; S3-compatible backend, bucket policy, encryption, and presigned URL authorization belong to the consumer and are not supplied. |
| PWA and optional WebSocket support | Intentionally project-owned guidance | Configuration docs describe manifest/service-worker/push and ASGI/WebSocket origin/proxy boundaries; no package PWA or WebSocket server is implemented. |
| Separate Linux/Nginx, Windows/IIS, cPanel, Render, and Docker guidance | Implemented as guidance; provider behavior unverified | `HOSTING.md` has separate platform notes and keeps deployment-specific checks explicitly unverified. |
| Centralized, version-aligned human/AI docs and portable skill resources | Implemented and locally checked; portable skill intentionally not supplied | Root README now has one version-matched entry point; `CONFIGURATION.md` is the settings authority; `START-HERE.md`, AI quick reference, prompt prefixes, and copyable `AGENTS.md` are packaged. A separate portable skill would duplicate versioned docs, so it is intentionally not included. |
| API and session example completeness | Implemented and locally checked; production integrations pending | API/session examples now document clean installation, start-to-finish commands, protected features, `.env.example`, and local-vs-production Redis. Migrations, WSGI/ASGI imports, and Django checks pass; object storage, provider proxy, PWA, WebSocket, and external DB integrations remain consumer/provider work. |
| Documentation links, configuration alignment, and distribution docs | Implemented and tested locally | `tests/test_documentation.py` checks local Markdown targets, required docs, predecessor-path references, quick-reference paths, out-of-root `DJANGO_BASE_DIR`/`.env` loading, and clean-wheel installed-doc discovery without importing Django settings. Built wheel/sdist contents pass when `DID_DJCORE_DIST_DIR` and `DID_DJCORE_WHEEL_PATH` are set. |
| API-key hashing, scopes, expiry, inactive owner, revocation, rotation | Implemented and tested | `tests/test_api_keys.py` covers consumer endpoint scope gates, expiry, revocation, inactive owners, one-time secret storage, and rotation replacement behavior. Issuance remains trusted application code by design; no management UI is provided. |
| Human and AI-agent documentation consolidation | Implemented and locally checked; portable skill resource intentionally not included | `CONFIGURATION.md` is authoritative and linked from human/AI entry points; workflow snippets are labeled contextual and point back to the authority. `HOSTING.md`, security guidance, classroom profile, and package examples are aligned. A separate portable agent-skill package is not part of this distribution. |
| Wheel/sdist and installed package contents | Implemented and tested for RC2 | Fresh RC2 wheel/sdist built outside the repository; clean wheel install reported `1.0.0rc2` and located version-matched human/AI docs without importing Django settings. Both archives contain 121/179 entries respectively, required migrations/examples/docs, and no bytecode/cache/SQLite artifacts. |
| Published `1.0.0rc1` artifact parity | Implemented and tested | Downloaded PyPI wheel/sdist and GitHub release assets are byte-identical: wheel SHA-256 `df5b115207b77d3ee88f50acf756585fdbdabe08267bc3b56a9ed329669a0884`; sdist SHA-256 `b00479648c95b816a7536d12eb5de5269a7998d1485cbfdb89b33f029ed2d2c8`. Both archives contain the required code, migrations, templates, static files, examples, human docs, and AI docs. |
| PyPI-rendered README navigation | Implemented and tested locally; RC2 tag verification pending | Root README links are absolute and anchored to `v1.0.0rc2`; regression coverage rejects relative links. After the RC2 commit is reviewed, create the tag, verify every GitHub target and the rendered PyPI links, then publish; the tag does not yet exist. |
| Clean installed-doc discovery from PyPI | Implemented and tested | Installed the downloaded PyPI wheel outside the repository with production variables absent; `importlib.util.find_spec` located `guided_docs/START-HERE.md` and read version-matched docs without importing `did_djcore` or configuring Django. |
| I See Queue consumer pilot compatibility | Consumer evidence positive; provider/runtime boundaries unverified | User-reported pilot: 93 tests passed and 5 skipped with Daphne excluded; SQLite migrations and legacy app label/migration graph passed; no confirmed package defect. MySQL/MariaDB, Redis, WebSockets, cPanel runtime, and Daphne/asyncio behavior remain unverified; the Windows Daphne hang reproduced with both old and new package environments. |
| Redis cache versus Channels layer guidance | Implemented and documented | `HOSTING.md` now states `[redis]` supplies `django-redis` for Django cache/limiters, while Channels consumers must separately install/configure `channels` and `channels-redis`; they are not substitutes. |

Current verification after disposable-test safeguard changes (`b33c613`):

- Isolated Redis `redis:7-alpine`, Redis server `7.4.12`: **57 passed, 2 skipped**.
- The skips are the opt-in PostgreSQL and MySQL/MariaDB migration tests when
  no disposable service is supplied to the ordinary full-suite invocation;
  both were run separately below against fresh labeled containers.
- Wheel/sdist build and isolated wheel install passed; required packaged docs,
  examples, and `auth/api_keys.py` were present.
| Real provider deployment and existing production DB migration | Still unverified | No cPanel/Render/Windows/IIS deployment or production database was contacted. |
| Disposable MySQL/PostgreSQL migration | Implemented and tested locally; production migration unverified | Fresh labeled `postgres:16` (16.16) and `mariadb:11` (11.8.10) containers passed the opt-in migration tests. No production or existing database was contacted. |

No merge, deployment, or PyPI publication is part of this checkpoint.
