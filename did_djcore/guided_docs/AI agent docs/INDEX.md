# Agent documentation index

Canonical entry point: ../START-HERE.md. Read [../CONFIGURATION.md](../CONFIGURATION.md)
first for authoritative settings, then use ../README-API.md for API/JWT projects,
../README-SESSION.md for session projects, or ../README-HYBRID.md when both modes
are used. For security and code architecture
consult SECURITY.md, API-ARCHITECTURE.md, SESSION-ARCHITECTURE.md, and WORKFLOW.md.
Published package baseline is 1.1.0; distribution `did-djcore`, import `did_djcore`. The 1.2.0 additions in this working tree are unreleased; check the installed version before using them.
Preserve the Django app label `django_project_core_settings` when migrating
existing databases. Project-specific business rules and user models remain in
the consumer project.

For private media follow ../START-HERE.md; use the private storage alias, enforce object authorization, and verify deployment access controls. For production, provider configuration, and existing-database upgrades also read ../HOSTING.md.

For the repository upgrade status and evidence, read the project-root
`DEVELOPMENT_CHECKLIST.md` and `DEVELOPMENT_HANDOFF.md` before reporting a
release or claiming provider verification.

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


For an at-a-glance released-versus-unreleased matrix, read [FEATURE-INVENTORY.md](../FEATURE-INVENTORY.md). The installed guide must match the package version; never infer 1.2.0 support from an installed 1.1.0 wheel.
