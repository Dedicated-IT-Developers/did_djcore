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
