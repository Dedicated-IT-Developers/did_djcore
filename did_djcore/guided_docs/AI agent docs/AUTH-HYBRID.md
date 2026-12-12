# AI Agent Reference — Hybrid Authentication

Use this page when one consumer project serves Django session pages and JWT
API clients. The human workflow and runnable invitation example are in
[`../README-HYBRID.md`](../README-HYBRID.md); exact defaults are in
[`../CONFIGURATION.md`](../CONFIGURATION.md).

## Route and auth boundary

- Include `did_djcore.auth.urls` under `auth/` for browser sessions.
- Include `did_djcore.auth.api_urls` under `api/auth/` and set
  `CORE_ENABLE_API=true` before importing package settings for JWT APIs.
- Package DRF views use JWT bearer authentication, not Django session cookies.
- Keep CSRF middleware enabled for session forms. Do not infer that JWT logout
  clears the browser session or vice versa.
- Do not put access or refresh tokens in URLs, logs, or persistent
  script-readable storage. Prefer a backend-for-frontend for browser clients.

## Public routes and invitations

`AUTH_PUBLIC_REGISTRATION_ENABLED` defaults to `true` and gates both package
session/API registration routes. `AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED`
defaults to `true` and gates only the session resend form. Neither route flag
prevents trusted application calls to services. Read `CONFIGURATION.md` for
the accepted boolean values and rate limits.

There is no package API activation-resend endpoint. The resend flag does not
gate consumer-defined API routes. If an API or hybrid project needs resend,
the consumer must add an endpoint, enforce both network and normalized-email
budgets (shared Redis for multiple workers), and return the same neutral
response for eligible and ineligible accounts. Use the application-owned
example in `../README-API.md` as a reference; preserve the consumer's
normalization, cooldown, and abuse rules.

For an application-owned invite, create and save an inactive user with an
unusable password, then use `send_initial_password_setup(request, user)` for
the session form or `send_initial_password_setup(request, user, api=True)`
for the API endpoint. The link sets the password, activates the user, and is
single-use. It does not set custom email verification fields, roles,
organization membership, or object permissions. Preserve those checks in the
consumer application.

Completion locks both the user and pending invitation rows while consuming
the link. The default package suite uses SQLite; run the disposable migration
and authentication checks against each database engine used by a consumer.

## Verification checklist

- Test both auth modes with their intended credentials and CSRF rules.
- Test the route flags independently and check 404 behavior for the disabled
  public endpoints.
- Test invitation rejection for active/passworded accounts, activation-token
  separation, password validation, expiry, and replay.
- Test custom verification and authorization rules in consumer-owned tests.
- Read `../README-API.md` or `../README-SESSION.md` for mode-specific details;
  do not copy settings examples as a second authority.
