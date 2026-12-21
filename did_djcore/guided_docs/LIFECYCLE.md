# Account lifecycle (unreleased Phase 4)

Opt-in working-tree APIs targeting 1.2.0; metadata remains 1.1.0. Do not replace
published artifacts or upgrade consumers without disposable integration tests.
No package migration or consumer model changes are performed.

## Contract and setup

```dotenv
CORE_ACCOUNT_LIFECYCLE_ENABLED=true
CORE_PASSWORD_CHANGE_FIELD=must_change_password
```

Both names are environment-driven top-level Django settings. Defaults are false
and empty. Enabling via environment before the package settings import installs
PasswordLifecycleMiddleware after AuthenticationMiddleware and selects
LifecycleJWTAuthentication in generated DRF settings. An empty field enables only
revocation services, not forced password replacement. For restrictions the consumer
must provide a dedicated, non-null Boolean user field (default False), and register:

```python
CORE_PASSWORD_TRANSACTION_HOOKS = [
    'did_djcore.auth.lifecycle.clear_password_restriction',
    # Existing consumer transactional hooks may follow.
]
```

Keep existing hooks; do not silently replace them. The callback clears the field
inside successful change/reset/setup transactions. Failed validation or any hook
failure rolls back password and field changes. Post-commit notifications retain
the Phase 2 contract. Do not register this callback as a post-commit notification.

Run Django system checks after final settings assignments. core.E030..E035 reject
missing/misordered middleware, invalid/protected fields, missing clearing hook,
unsupported default authentication classes, unsafe JWT configuration and alternate
session backends. Python settings changed after import do NOT automatically install
middleware or authentication classes. The Phase 1 validate_settings helper does
not replace model-aware Django lifecycle checks. Full integration needs Django's
normal password-based session hash, the package EmailBackend, default-database
primary reads/writes and password-aware JWT verification. Multi-database routers,
custom session hashes, stateless JWT and external identity providers are outside
this contract. Never expose the lifecycle field as a public registration field.

## Restricted requests

A restricted user may authenticate, but has no normal application access. Middleware
returns 403 password_change_required on resolved session views, including admin,
custom views and direct URLs. There is no redirect loop. The frontend must link to
the package password-change/reset/logout routes. Anonymous login and password reset
remain available. Restricted JWT access is accepted only on named recovery routes;
refresh is rejected. API keys cannot be used by restricted users, even for recovery.

Recovery names are deliberately fixed: core_auth change_password, logout,
password_reset_request, password_reset_confirm; core_api change_password, logout,
password_reset, password_reset_confirm. Only GET/HEAD/OPTIONS/POST are considered;
individual views still enforce their own methods, authentication and CSRF.
Do not reuse these URL names for unrelated views. New invitation setup is for
inactive, unusable-password accounts, not a way to bypass an active restriction.

Use did_djcore.auth.lifecycle_authentication.LifecycleJWTAuthentication and, for
hybrid DRF session access, LifecycleSessionAuthentication. The latter preserves
DRF's CSRF enforcement. Default API permission overrides do not bypass checks in
these authenticators. Custom per-view authentication overrides, custom token issuers,
manual login/token processing and non-Django services REQUIRE integration review;
global settings checks cannot certify arbitrary application code. Do not use stock
JWTStatelessUserAuthentication or stock SessionAuthentication on those views. Keep
CHECK_REVOKE_TOKEN=True, CHECK_USER_IS_ACTIVE=True and the package refresh serializer.
The authenticated user lookup already performed by JWT/session authentication supplies
the restriction flag: no new per-request lifecycle write/table lookup is introduced.
API keys retain their existing last_used_at write; Phase 4 does not optimize that.

## Public service APIs and exact revocation

From did_djcore.auth.lifecycle:

- revoke_credentials(user=..., deactivate=False): set a new unusable password,
  revoke all active API keys for that user and delete pending activation/setup state.
- deactivate_account(user=...): the same operation plus is_active=False.
- reactivate_account(user=...): revoke again, then set is_active=True; password
  remains unusable. Recovery with a NEW password is mandatory.
- clear_password_restriction(event): transactional PasswordCompletion callback.

These are TRUSTED server-side services, not authorization endpoints. The consumer
must authorize the operator, scope the target user, and audit the administrative
operation without credentials. They return a fresh user instance; refresh any other
instances after success or rollback. The service deliberately invalidates the
password; it is not a password-preserving logout-all service. No shared or temporary
default passwords are introduced. Public callers cannot supply deactivate/target IDs.

| Credential | Normal password change/reset | Lifecycle revocation/deactivation |
|---|---|---|
| Existing Django sessions | Rejected on next authentication via changed session hash | Same; session rows need not be scanned/deleted |
| JWT access | Rejected on next password-aware user lookup | Same, including after reactivation |
| JWT refresh | Package serializer rejects old password claim | Same, including previously issued tokens carrying the 1.1.0 claim |
| API keys | Remain valid unless separately revoked; restrictions deny their use while set | Rows permanently marked revoked; reactivation does not restore them |
| Password reset links | Old password-bound links invalidated | Invalidated by unusable-password replacement; inactive reset completion denied |
| Activation/setup invitations | Lifecycle-mode links bind current password state | Pending state removed AND old credential binding invalid, even after re-invitation |

These guarantees begin after transaction commit and apply to subsequent credential
checks. Already-authenticated in-flight requests are not interrupted. JWTs checked
only by signature elsewhere remain valid until expiry: no immediate external JWT
revocation is claimed. Do not restore an old encoded password from a backup or
manually un-revoke key rows. Simply toggling is_active yourself is NOT this service:
existing credentials may work again when you toggle it back.

All writes use the default DB transaction. User-row locks serialize lifecycle
revocation, password changes, reset confirmation, invitation completion and key
issuance/rotation on engines supporting select_for_update. Password changes reject
stale caller credentials after locking. Revocation does not revoke unrelated users.
SQLite verifies rollback/sequential stale-state behavior, NOT production row-lock
concurrency. Use primary-consistent reads; replica lag weakens next-check revocation.

## Recovery and examples

School provisioning: create an inactive user with set_unusable_password(), save it,
and call send_initial_password_setup(request=request, user=user). The invitation
sets a validated password once, activates the account and invokes completion hooks.
Prefer this workflow for public websites and centrally managed school accounts.

First-login replacement for an existing account: set the consumer's Boolean field
True through authorized administration. The user signs in and can only recover;
a successful package password operation clears the restriction transactionally.
Do not invent a shared initial password. Custom password-writing views and Django
admin password resets do not invoke package hooks automatically: keep the restriction
until a package operation succeeds, or deliberately integrate the hook contract.

```python
from did_djcore.auth.lifecycle import deactivate_account, reactivate_account
from did_djcore.auth.services import request_password_reset

# After consumer-specific authorization of operator and target:
account = deactivate_account(user=account)
# A separately authorized reactivation later:
account = reactivate_account(user=account)
request_password_reset(request=request, email=account.email)
```

The package reset service permits active unusable-password accounts to recover;
Django's stock PasswordResetForm may exclude them. Alternatively leave the revoked
account inactive and issue a NEW initial-password invitation. Email delivery is not
a durable outbox; send notifications after outer transaction commit as appropriate.
See [runnable service helpers](examples/lifecycle.py) for consumer command/view use.

## Upgrade and rollback

Disabled mode retains prior defaults, token formats, registration, rate limits and
password flows. Enabled mode rejects previously issued activation/setup links that
lack the new credential binding: reissue them in a coordinated worker rollout.
Existing password-aware JWTs/sessions for unrestricted users remain accepted until
expiry or revocation; missing/mismatched password claims fail verification.

No schema migration is required. A consumer adding its own restriction Boolean
needs its own reviewed additive migration. Never switch user models automatically.
Do not turn lifecycle off mid-recovery or roll back to code ignoring invitation
bindings: restrictions cease and old invitation behavior returns. Let old invitation
lifetimes expire and review pending state before such rollback. Revocation writes
are intentionally not reversible by rollback of code. Full 1.2.0 release/provider
and consumer integration gates remain separate from this implementation.
