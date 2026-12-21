# DID-DJCore agent quick reference

This is a routing card, not a second configuration manual. Read the files
beside the installed `did_djcore` package so the documentation matches the
installed distribution version.

1. Read `../START-HERE.md`.
2. Read `../CONFIGURATION.md` for every setting and default.
3. Choose one workflow below, then read only its linked architecture and
   authentication documents.
4. Preserve the consumer's existing architecture, app labels, migrations,
   security rules, and object-level authorization.
5. Run the consumer's checks, migrations, and relevant authentication tests.

## Build a new project

Read `../README.md`, then either `../README-API.md` plus `API-ARCHITECTURE.md`
and `AUTH-API.md`, `../README-SESSION.md` plus `SESSION-ARCHITECTURE.md` and
`AUTH-SESSION.md`, or `../README-HYBRID.md` plus `AUTH-HYBRID.md`. Finish with
`SECURITY.md` and `../HOSTING.md` for deployment-specific work.

For one project using both session pages and JWT endpoints, read
`../README-HYBRID.md`, `AUTH-HYBRID.md`, `AUTH-API.md`, and `AUTH-SESSION.md`.

## Add a feature to an existing project

Inspect the project first. Read `WORKFLOW.md`, `SECURITY.md`, and the matching
API or session architecture/authentication guide. Put business rules,
ownership checks, and role policy in the consumer application; use package
helpers only where the implementation documents them. Do not copy settings
from this card—use `CONFIGURATION.md`.

## Upgrade from django-project-core-settings

Read `../HOSTING.md` (especially “Before a production release” and
“Disposable PostgreSQL/MySQL migration tests”), `WORKFLOW.md`, and
`SECURITY.md`. Preserve the `django_project_core_settings` app label and
existing password hashes, run migrations on a disposable copy first, and
verify authentication and package tables before production planning.

For the repository's own release evidence, read the root
`DEVELOPMENT_CHECKLIST.md` and `DEVELOPMENT_HANDOFF.md`; those files are not
included in the installed package.

## Phase 2 integration routing

Read [AUTH-EXTENSIONS.md](../AUTH-EXTENSIONS.md) before replacing registration
or password flows. Use the opt-in form and credential-free completion hooks.
Keep email mode by default, require compatible username models for identifier
mode, and never add fallback backends in that mode. Transactional extensions
require default-database user/pending writes; consumer profile writes must use
the same database. Do not claim forced password enforcement or durable delivery.

## Unreleased Phase 3 rate-limit contract

Read [Rate limiting](../RATE-LIMITING.md) before configuring explicit durations
or first-attempt windows. Defaults remain package fixed / DRF sliding; package
DRF parsers differ from stock DRF. Document the DRF HMAC namespace budget reset.
Require disposable real Redis tests for concurrency claims, preserve production
fail-closed behavior, and keep shared-IP and identifier budgets separate.

## Phase 4 integration

Read [Account lifecycle](../LIFECYCLE.md). Opt-in only; authorize service callers,
keep primary DB reads/password-aware JWT and lifecycle session/JWT authenticators,
audit per-view overrides, reissue legacy invitations, and run Django checks.
Revocation invalidates the password and requires new recovery. No consumer edits
or upgrades are implied. Do not claim stateless JWT or in-flight revocation.


Phase 5 consumers: read [logging/correlation](../LOGGING.md). Preserve default text
console and security JSON; request IDs and file logging are opt-in. Do not log
credentials/bodies or add DB audit writes. Respect original socket-peer boundaries,
private log ACLs and single-process rotation limits. Review custom access logs and
external handlers independently; package redaction does not sanitize arbitrary app
messages. No new health endpoint or mandatory exporter is provided.


Read [performance methodology](../PERFORMANCE.md). Preserve account-state reads,
Argon2 and API-key timestamp semantics; never infer consumer capacity from microbenchmarks.
