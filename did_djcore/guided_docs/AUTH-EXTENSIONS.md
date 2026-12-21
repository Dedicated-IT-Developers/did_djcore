# Authentication extensions (unreleased Phase 2)

These opt-in APIs accompany the working-tree changes targeting 1.2.0. Metadata
remains 1.1.0 until release preparation: do not replace published artifacts.
The default remains email login, existing registration, and no completion hooks.
Use the installed artifact's version-matched guides. No model migrations required.

## Settings and public APIs

Configure these Python settings after the existing minimal `from did_djcore import *`:

| Setting | Default | Contract |
|---|---|---|
| CORE_REGISTRATION_FORM | None | Import path or subclass of RegistrationFields |
| CORE_PASSWORD_TRANSACTION_HOOKS | () | Ordered sequence of import paths or callables |
| CORE_PASSWORD_COMMIT_HOOKS | () | Ordered sequence of import paths or callables |
| CORE_AUTH_LOGIN_MODE | email | email or email_or_username |

Public types in `did_djcore.auth.extensions`: `RegistrationFields` and frozen
`PasswordCompletion`. `register_user` adds optional `registration_fields=None`.
Existing service signatures otherwise remain unchanged. Internal helper functions
in extensions are not public extension APIs. New settings are Python configuration,
not automatically parsed environment variables. Do not put hook code in .env.

## Custom registration fields

```python
# consumer/auth_extensions.py
from django import forms
from did_djcore.auth.extensions import RegistrationFields

class SignupFields(RegistrationFields):
    username = forms.CharField(max_length=150)
    display_name = forms.CharField(max_length=100)
    user_fields = ('username',)  # only explicit scalar model assignments

    def clean_username(self):
        value = self.cleaned_data['username'].strip()
        if '@' in value:
            raise forms.ValidationError('Choose a username without @.')
        return value

    def clean(self):
        data = super().clean()
        # self.email is normalized by the service. Perform consumer-owned
        # identity checks here, before any account is saved. Do not write here.
        return data

    def save_profile(self, *, user):
        from consumer.models import Profile
        Profile.objects.create(user=user, display_name=self.cleaned_data['display_name'])

# settings.py, after package settings
CORE_REGISTRATION_FORM = 'consumer.auth_extensions.SignupFields'
```

This example requires a consumer user model with a username field and a Profile
model; it is not runnable unchanged with the email-only sample user. Do not add
or change a consumer user model casually after migrations. Existing consumers
can omit username and use profile fields alone.

Session registration renders a second form using the `registration-` prefix:
`registration-username`, `registration-display_name`. Template overrides must
include `{{ registration_form.as_p }}` inside the existing form. API clients send:

```json
{
  "email": "learner@example.test",
  "first_name": "Example",
  "last_name": "Learner",
  "password": "a user-chosen strong password",
  "registration_fields": {"username": "learner", "display_name": "Learner"}
}
```

Both adapters call the same service validation before creating an account.
Only declared fields reach the extension. API unknown nested fields are rejected;
session undeclared fields are ignored, as are existing unrelated top-level fields.
Password, email, privilege flags, role, groups/permissions, primary keys and tenant
fields are forbidden in the extension schema. `user_fields` must reference declared,
editable scalar model fields. Other application-specific sensitive fields are the
consumer's responsibility: never expose tenant, ownership or authority selectors.
Existing role allowlists remain the separate supported mechanism.

Use scalar text/boolean fields; multipart uploads and multi-value widgets are not
supported by this contract. Consumer `clean` methods may access self.email but
receive no request or password. Never echo credentials in validator messages.
Public validation responses are generic; they do not echo consumer errors.

The account, pending activation row and save_profile run in the existing default
DB transaction. Profile errors roll back account creation; IntegrityError becomes
a generic ValidationError after a savepoint rollback. Other programmer errors
propagate and roll back. A database unique constraint is REQUIRED for every unique
identity, including normalized/case-insensitive identities if your policy needs
that guarantee. Prechecks cannot prevent concurrent duplicates. Same normalized
email precheck keeps its existing neutral None result. Concurrent constraint
conflicts can return generic validation errors, not identical status to a precheck.
SQLite conflict tests do not certify PostgreSQL/MySQL concurrency. Non-default user/pending write routing is rejected before writes when extensions
are enabled. Consumer profile writes must use that same default database;
cross-database profile transactions are outside this contract.

Activation mail remains synchronous inside the existing transaction. Outer rollback
can still follow a sent email; notifications are not a durable outbox. Extension
code must not send external side effects in validation or save_profile.
Public-registration disabled flags still return 404 before extension processing.
Trusted service calls remain available even when public registration is disabled.

## Transactional first-login flag update

```python
# consumer/auth_extensions.py
from django.contrib.auth import get_user_model

def clear_first_login(event):
    get_user_model().objects.using(event.database).filter(
        pk=event.user_id
    ).update(must_change_password=False)

CORE_PASSWORD_TRANSACTION_HOOKS = ['consumer.auth_extensions.clear_first_login']
```

The consumer must actually define must_change_password. This clears a flag; it
DOES NOT implement forced-password-change enforcement. Roles/business state stay
consumer-owned. A transactional outbox row may also be written here if delivery
must survive process failure.

All successful change/reset/setup operations call transactional hooks after saving
the password (and setup activation/pending-row deletion), before success audit.
The event contains only event_id (UUID string), user_id, operation (change/reset/setup)
and database alias. No request, user object, password, hash or token is passed.
Hooks run synchronously in configured order on the default transaction. Exceptions
stop later hooks, roll back the operation and become a generic ValidationError
without the original message/traceback. Session forms show generic errors and API
flows retain their existing generic failure handling. Hook code should only update
transactional DB state; external effects cannot be rolled back.

Invalid passwords/tokens never invoke completion hooks. Setup replay remains
protected by the existing row locks/pending-state logic. Caller-held model instances
can be stale after rollback: refresh_from_db before reuse. Existing session logout,
JWT password-revocation behavior and token semantics are preserved. Audit success
still occurs before any caller-owned outer transaction commits; it is not proof of
that outer commit. No broad revocation service is added.

## Post-commit notifications

```python
def notify_password_event(event):
    # Enqueue only IDs/operation. Your consumer owns the queue and retention.
    queue.send({'event_id': event.event_id, 'user_id': str(event.user_id),
                'operation': event.operation})

CORE_PASSWORD_COMMIT_HOOKS = ['consumer.auth_extensions.notify_password_event']
```

Notifications run in order after the OUTERMOST transaction commits. Outer rollback
runs none. A failed notification logs only a constant event name, does not roll back
the password, and does not prevent later notifications. No automatic retries,
exactly-once delivery, durable queue or delivery guarantee is provided. A process
crash can lose delivery. Consumers should deduplicate event_id for repeat delivery
of the same event; a repeated successful operation creates a new event ID. Use a
transactional outbox if durable delivery matters. Callables are trusted code and must
not fetch/log credentials themselves. Import-path errors are treated as transactional
configuration failures before commit; test hook configuration during deployment.

## Username or email opt-in

```python
CORE_AUTH_LOGIN_MODE = 'email_or_username'
# Keep only the existing did_djcore.auth.backends.EmailBackend.
```

Requires an existing concrete username field. The sample email-only model is not
compatible; stay with default email mode there. Both session and JWT endpoints
keep the `email` input key for wire compatibility but accept an identifier in this
mode. Whitespace is stripped and lookups are case-insensitive for username and email
(database collation semantics apply). Two matching accounts, even with a password
matching one, are rejected; two identifiers on the same account are allowed.
Inactive accounts and wrong credentials retain neutral failure responses. Missing
or ambiguous accounts perform dummy password hashing, but this is not a guarantee
of indistinguishable timing. Existing normalized identifier/IP limits remain.

Run Django checks: incompatible models/configuration report core.E024/E025/E026.
Hook lists/import paths are validated without invoking callbacks. Hooks require
ordered lists/tuples of callables or import paths; invalid entries fail checks.
Package login forms/serializers and backend refuse fallback backend composition
before authentication, including a backend placed before the package backend;
a fallback could otherwise authenticate a rejected collision. Arbitrary custom
backends/models and Unicode normalization changes are not silently supported.
Enforce consumer-specific normalized uniqueness in the database; this phase adds
no constraints or migrations to consumer models. Do not use username login to evade
an email verification or lifecycle policy.

## Upgrade and Phase 1 compatibility

The original minimal import is unchanged. Builder checks run on import; effective
security and auth-extension checks run through Django check. WSGI startup does not
automatically execute all checks. validate_settings remains an explicit Phase 1
startup gate for effective security overrides and does not replace all checks.
Invalid profile/proxy/CSP parser errors now omit raw values. Weak non-empty prod
secrets warn rather than introducing a new hard rejection. No secret is intentionally
included in diagnostics; Django DEBUG pages and consumer callbacks can independently
expose state, so never enable DEBUG in production.

Before upgrading, test custom templates, uniqueness constraints, transactional hook
failure, notification failure, outer rollback and all auth modes in disposable
consumers. Disposable consumer integrations remain a release gate.

The [example module](examples/auth_extensions.py) shows minimal opt-in code.
HTML form constructors receive only declared extension inputs, never the raw
registration POST/password fields. A failing notification log handler is isolated
as well; monitor consumer logging independently.

This protection covers package login endpoints. Consumer-owned authentication
routes and Django admin using unrelated backends must obey the same system-check
contract; the package cannot intercept authentication that never invokes it.

## Unreleased Phase 4 lifecycle

See [Account lifecycle](LIFECYCLE.md) for CORE_ACCOUNT_LIFECYCLE_ENABLED (false),
CORE_PASSWORD_CHANGE_FIELD (empty), transactional restriction clearing, supported
authentication classes, destructive credential revocation and recovery. Existing
activation/setup links must be reissued when opting in. No package migration.
