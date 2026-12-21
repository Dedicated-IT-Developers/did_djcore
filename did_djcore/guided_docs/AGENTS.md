# AGENTS.md template for a DID-DJCore consumer

Copy this file to the consumer project's repository root and replace the
bracketed values. It is a routing template; the installed package's
version-matched `guided_docs/CONFIGURATION.md` remains authoritative.

## Package documentation

```bash
python -c "import importlib.metadata; print(importlib.metadata.version('did-djcore'))"
python -c "from importlib.util import find_spec; from pathlib import Path; spec=find_spec('did_djcore'); print(Path(next(iter(spec.submodule_search_locations))) / 'guided_docs')"
```

Read that directory's `START-HERE.md`, `CONFIGURATION.md`, and
`AI agent docs/AGENT-QUICK-REFERENCE.md`. Then choose exactly one workflow:

- New project: `README.md`, then the API, session, or hybrid guide and its
  architecture/authentication references.
- Existing feature: inspect the consumer first; read `WORKFLOW.md`,
  `SECURITY.md`, and the matching architecture/authentication guide.
- Upgrade from `django-project-core-settings`: read `HOSTING.md`, the upgrade
  guidance, and run the migration checks against a disposable database.

## Consumer context

- Project root: `[absolute or documented project root]`
- Django settings module: `[module]`
- Authentication mode: `[API/JWT, session/form, or hybrid]`
- User model and role policy: `[document them here]`

## Required rules

Preserve the existing project architecture, app labels, migrations, user
model, password hashes, CSRF/CORS policy, rate limits, trusted-proxy policy,
private-media object authorization, and production secret handling. Never
invent settings or package APIs; check the installed version's documentation
and implementation. Test migrations, system checks, authentication,
authorization, and the affected feature before reporting completion.

## Unreleased Phase 3 rate windows

See [Rate limiting](RATE-LIMITING.md) for explicit durations, independent package
and DRF window selectors, shared-network examples, fail-closed Redis requirements
and the DRF HMAC-key upgrade/reset notice. Fixed package windows and sliding DRF
windows remain defaults. Never assume stock DRF parses `5/10m`.

## Unreleased Phase 4 lifecycle

See [Account lifecycle](LIFECYCLE.md) for CORE_ACCOUNT_LIFECYCLE_ENABLED (false),
CORE_PASSWORD_CHANGE_FIELD (empty), transactional restriction clearing, supported
authentication classes, destructive credential revocation and recovery. Existing
activation/setup links must be reissued when opting in. No package migration.


## Phase 5 logging and correlation (unreleased)

See [logging and observability](LOGGING.md) for CORE_LOG_FORMAT (text default),
CORE_REQUEST_ID_ENABLED (false), CORE_RATE_LIMIT_LOG_EVENTS (false), and optional
CORE_LOG_FILE / CORE_LOG_MAX_BYTES / CORE_LOG_BACKUP_COUNT. Existing console/security
JSON defaults remain. Correlation runs before proxy normalization; never trust
forwarded client IDs unless the trusted upstream overwrites them. File rotation is
single-process only. Package audit is best effort, credential-redacted and does not
write an audit database. Health endpoints and durable DB audit storage are deferred.


See [performance methodology](PERFORMANCE.md) before tuning. No security-state cache,
new consumer setting or reduced hashing/rate-limit/audit guarantee is introduced.
