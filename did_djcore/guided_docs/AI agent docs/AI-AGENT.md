# AI Agent Documentation — did-djcore

## Purpose

This directory is the **agent-facing documentation layer** for projects that use `did-djcore`.

When an AI coding agent works on a Django project using this package, it should read these documents **before making implementation decisions**. The goal is to avoid repeatedly explaining the package, its authentication modes, security model, environment variables, and integration flow in every task.

## Required reading order

1. `AI-AGENT.md` — this document; global rules and workflow.
2. `DID-DJCORE.md` — package architecture and integration rules.
3. Determine the project architecture:
   - API/JWT → read `API-ARCHITECTURE.md`
   - Session/form → read `SESSION-ARCHITECTURE.md`
4. Choose exactly one authentication guide:
   - `AUTH-API.md` — API/JWT authentication.
   - `AUTH-SESSION.md` — session/form authentication.
5. `SECURITY.md` — permissions, roles, rate limiting, CSP, HTTPS, Redis, and authorization rules.
6. `WORKFLOW.md` — the implementation workflow for new systems and existing-system changes.
7. The project's existing source code — always verify the current implementation before editing.

The human-facing documentation remains the primary reference:

- `README.md` — general setup
- `README-API.md` — API/JWT implementation
- `README-SESSION.md` — session/form implementation

## Agent operating rules

### 1. Read before coding

Before changing code, determine:

- whether the project uses session-based or API/JWT authentication;
- whether `did-djcore` is already installed;
- whether `users.CustomUser` is already configured;
- the current `settings.py`;
- the current `config/urls.py`;
- existing `users/` code;
- the relevant authentication guide in this directory.

Do not recreate setup that already exists.


### 2. Mandatory architecture decision

For **every new project or substantial update**, explicitly determine whether the feature belongs to an API/JWT architecture, a session/form architecture, or both.

Then apply the matching architecture document:

#### API/JWT project

Read:

```text
API-ARCHITECTURE.md
```

Use the documented default:

```text
feature-oriented Django app
    ↓
app/api/
    ├── serializers.py
    ├── views.py
    ├── urls.py
    └── tests/
```

Preferred implementation:

```text
CBV-first
FBV when genuinely simpler
Serializer → validation/representation
Service → business logic
Selector → complex/reusable reads
Permission → authorization
```

Do not place all project APIs into one global `api/` folder unless the project has a documented architectural reason.

#### Session/form project

Read:

```text
SESSION-ARCHITECTURE.md
```

Use the documented default:

```text
feature-oriented Django app
    ↓
models.py
forms.py
services.py
selectors.py      # only when needed
permissions.py
views.py
urls.py
templates/
tests/
```

Preferred implementation:

```text
CBV-first for CRUD/form workflows
FBV when genuinely simpler
Form → validation
Service → business logic
Selector → complex/reusable reads
Mixin/decorator/permission → authorization
```

#### Existing project

When updating an existing project, **do not refactor its architecture automatically** just because the architecture documents recommend a different structure.

First inspect:

- current app structure;
- current views;
- current serializers/forms;
- current services;
- current URLs;
- current tests;
- current authentication architecture.

Then decide whether the requested change should:

1. follow the existing architecture;
2. extend the existing architecture;
3. incrementally move the affected feature toward the recommended architecture.

Do not perform a broad architectural migration unless the user explicitly requests it.

#### New project

For a new project, use the recommended architecture from the beginning unless the user specifies another architecture.

### 3. Treat the repository as the final implementation authority

These agent documents describe the intended package integration. The actual project source code is the final authority for the current project.

Before changing an endpoint, model, setting, permission, decorator, or JavaScript request:

1. inspect the existing implementation;
2. locate the exact route/configuration;
3. preserve working behavior;
4. change only what the task requires.

Do not invent package APIs.

### 4. Do not mix authentication architectures

A project may use:

- **Session/form authentication**, or
- **API/JWT authentication**.

Do not silently combine their login, logout, token, redirect, or authorization flows.

Session projects use Django authentication/session mechanisms.

API projects use the package API routes and JWT access/refresh tokens.

### 5. Preserve the package's security model

The package is intended to provide a reusable security-oriented Django foundation. Relevant areas include:

- Rate Limits
- Redis
- CSRF
- CSP
- Session
- Cookies/HTTPS
- Audit
- Authentication
- Roles
- Permissions
- API/JWT support

When adding a feature, use the existing security mechanisms instead of bypassing them.

### 6. Use role checks and permission checks for different purposes

Role checks answer:

> Which application role is allowed to access this feature?

Permission checks answer:

> Which specific capability is this user allowed to perform?

Object ownership checks answer:

> Is this authenticated user allowed to access this particular record?

Do not use a role check as a substitute for object-level authorization when ownership matters.

### 7. Secure APIs explicitly

For DRF APIs, use authentication and permission classes appropriate to the endpoint.

The documented pattern is:

```python
permission_classes = [
    IsAuthenticated,
    role_permission("customer"),
]
```

For multiple roles, use the package's role permission mechanism rather than manually duplicating role logic throughout views.

### 8. Rate-limit sensitive operations

Sensitive operations such as exports, login, registration, password reset, password changes, and activation resends should retain appropriate rate limiting.

Do not remove existing throttling simply because the endpoint already requires authentication.

### 9. Keep secrets out of source code

Never hard-code:

- `SECRET_KEY`
- `JWT_SIGNING_KEY`
- database passwords
- SMTP passwords
- Redis credentials
- production credentials

Use `.env` for local configuration and a secret manager or deployment secret mechanism for production.

### 10. Respect CSP

The project may use a strict Content Security Policy.

Do not casually introduce:

- inline JavaScript;
- inline CSS;
- unrestricted external script sources;
- wildcard CSP sources;
- unsafe CSP keywords.

The existing API UI uses `csp-events.js` for event handling where CSP prevents ordinary inline event handlers.

### 11. Preserve URL conventions

The package authentication routes are included under:

```python
path("auth/", include("did_djcore.auth.urls")),
```

API/JWT projects additionally use:

```python
path("api/auth/", include("did_djcore.auth.api_urls")),
```

Project-specific pages and APIs are normally added through the application's own `urls.py`.

### 12. Prefer existing abstractions

Before writing a new helper, decorator, permission, authentication flow, or token handler:

- search the project;
- inspect the package integration;
- reuse the existing abstraction if it already solves the problem.

Avoid duplicate authentication and authorization logic.

## Standard implementation sequence

For a new Django system using this package:

1. Create/activate the virtual environment.
2. Install `did-djcore[full]`.
3. Create the Django project.
4. Create the `users` application.
5. Configure `CustomUser`.
6. Set `AUTH_USER_MODEL='users.CustomUser'`.
7. Register `users` in `INSTALLED_APPS`.
8. Create migrations and migrate.
9. Create `.env`.
10. Load `.env` before importing package settings.
11. Import `did_djcore`.
12. Configure `config.urls`.
13. Choose **API/JWT** or **session/form** authentication.
14. Read the corresponding architecture document.
15. Establish the application's feature/module structure before implementing features.
16. Implement authentication.
17. Implement role/permission authorization.
18. Implement application-specific portals/features using the selected architecture.
19. Apply rate limiting to sensitive operations.
20. Verify CSP/HTTPS/CSRF/Redis configuration.
21. Run migrations and tests.
22. Test unauthorized, forbidden, authenticated, role-restricted, and owner-restricted cases.

## Important source-document consistency check

The human-facing API documentation contains examples where the profile endpoint appears under both `/api/auth/profile/` and the application's own `/api/profile/` route.

An agent must **not assume these are interchangeable**.

Before modifying profile code:

1. inspect `users/urls.py`;
2. inspect the package's `api_urls`;
3. inspect the existing frontend request;
4. use the route that actually exists in the current project.

This is a documentation/code consistency issue to verify, not a license to invent a new endpoint.

## Expected agent behavior

When a user asks for a **new project**, the agent should establish the architecture first:

**Project type → authentication mode → architecture document → package integration → app/module structure → authorization → business logic → security → implementation → tests.**

When a user asks to **update an existing project**, the agent should:

**Inspect current architecture → identify affected feature → compare with recommended architecture → preserve working structure → make the smallest appropriate architectural change → implement → test.**

The agent must explicitly use `API-ARCHITECTURE.md` for API/JWT projects and `SESSION-ARCHITECTURE.md` for session/form projects.

The agent should make concrete file-level changes, not repeatedly ask the user how the package works when the answer is already documented here.

# GENERAL SAFETY RULES

Never:

- expose secrets
- commit credentials
- create real `.env` secrets
- log passwords
- log access tokens
- log refresh tokens
- log activation tokens
- log password-reset tokens
- log full sensitive URLs
- weaken authentication or security controls merely to make a test pass
- disable security validation merely to preserve compatibility
