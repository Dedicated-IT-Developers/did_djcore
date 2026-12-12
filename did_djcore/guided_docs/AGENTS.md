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
