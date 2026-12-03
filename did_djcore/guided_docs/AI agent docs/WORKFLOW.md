# AI Agent Workflow — New and Existing Django Systems

## Goal

Use this workflow as the default implementation procedure for Django systems using `did-djcore`.

This workflow applies to both:

- **new Django projects**; and
- **existing Django projects being updated**.

The architecture documents are mandatory references:

```text
API-ARCHITECTURE.md
SESSION-ARCHITECTURE.md
```

Do not treat them as optional reading when developing application features.

---

# Phase 1 — Classify the task

First determine:

```text
NEW PROJECT
```

or:

```text
EXISTING PROJECT UPDATE
```

Then determine:

```text
API/JWT
```

or:

```text
SESSION/FORM
```

or, only when the existing system intentionally supports both:

```text
HYBRID
```

Do not introduce a hybrid architecture merely for convenience.

---

# Phase 2 — Read the relevant documentation

Always read:

```text
AI-AGENT.md
DID-DJCORE.md
SECURITY.md
WORKFLOW.md
```

Then read exactly the architecture/authentication references that apply.

## API/JWT

```text
API-ARCHITECTURE.md
AUTH-API.md
```

## Session/form

```text
SESSION-ARCHITECTURE.md
AUTH-SESSION.md
```

## Hybrid

Read both:

```text
API-ARCHITECTURE.md
AUTH-API.md
SESSION-ARCHITECTURE.md
AUTH-SESSION.md
```

---

# Phase 3 — Existing project inspection

For an existing project, inspect before modifying:

```text
project tree
settings.py
config/urls.py
users/
application apps
models.py
views.py / views/
forms.py
serializers.py
services.py
selectors.py
permissions.py
urls.py
templates/
static/
tests/
.env example/configuration
```

Determine the current architecture.

Do not refactor unrelated code.

---

# Phase 4 — Architecture selection

## API/JWT project

Use the recommended structure:

```text
app/
├── models.py
├── services.py
├── selectors.py          # only when needed
├── permissions.py
│
└── api/
    ├── serializers.py
    ├── views.py
    ├── urls.py
    └── tests/
```

Default style:

```text
CBV-first
FBV when simpler
```

Responsibilities:

```text
Serializer → validation/representation
View → HTTP/API coordination
Service → business logic
Selector → complex/reusable reads
Permission → authorization
URL → routing
```

For larger apps, split only when complexity justifies it.

---

## Session/form project

Use the recommended structure:

```text
app/
├── models.py
├── forms.py
├── services.py
├── selectors.py          # only when needed
├── permissions.py
├── urls.py
├── views.py              # split into views/ when needed
├── templates/
└── tests/
```

Default style:

```text
CBV-first for CRUD/forms
FBV when simpler
```

Responsibilities:

```text
Form → validation/user input
View → HTTP/page coordination
Service → business logic
Selector → complex/reusable reads
Permission/decorator/mixin → authorization
URL → routing
Template → presentation
```

---

# Phase 5 — New project foundation

For a new Django system:

1. Create/activate the virtual environment.
2. Install `did-djcore[full]`.
3. Create the Django project.
4. Create the `users` application.
5. Configure `CustomUser`.
6. Set `AUTH_USER_MODEL="users.CustomUser"`.
7. Register `users` in `INSTALLED_APPS`.
8. Create migrations and migrate.
9. Create `.env`.
10. Load `.env` before importing package settings.
11. Import `did_djcore`.
12. Configure `config.urls`.
13. Choose API/JWT or session/form authentication.
14. Read the corresponding architecture document.
15. Establish the application/module structure before writing feature code.
16. Implement authentication.
17. Implement authorization.
18. Implement the first application feature using the selected architecture.
19. Add security controls.
20. Add tests.

---

# Phase 6 — Existing project update

For an existing system:

1. Do not recreate the Django foundation.
2. Identify the affected application.
3. Identify the current authentication architecture.
4. Read the corresponding architecture document.
5. Inspect the affected feature.
6. Determine where the new logic belongs.
7. Reuse existing services/selectors/forms/serializers/permissions when appropriate.
8. Preserve existing URLs unless the task requires a route change.
9. Preserve authentication behavior.
10. Preserve security behavior.
11. Implement the smallest appropriate change.
12. Add/refactor only the affected architectural boundary.
13. Run relevant tests.
14. Verify regressions.

---

# Phase 7 — Feature/module design

Before coding a substantial feature, identify:

```text
Domain
Model
Input validation
Read/query logic
Business operations
Authorization
HTTP/API boundary
URL
UI
Tests
```

Then map each responsibility to the selected architecture.

---

# Phase 8 — API feature workflow

For API/JWT:

```text
Request
 ↓
URL
 ↓
API View / ViewSet
 ↓
Authentication
 ↓
Permission / Role
 ↓
Serializer validation
 ↓
Service
 ↓
Selector / ORM
 ↓
Database
 ↓
Serializer
 ↓
Response
```

Use:

```text
CBV-first
```

for normal DRF resources.

Use FBV for genuinely small endpoints.

For CRUD:

```text
Generic API CBV
```

or:

```text
ViewSet
```

For custom workflows:

```text
APIView
```

or an explicit ViewSet action.

Do not put complex business workflows directly inside API views.

---

# Phase 9 — Session feature workflow

For session/form:

```text
Browser Request
 ↓
URL
 ↓
CBV / FBV
 ↓
Authentication
 ↓
Role / Permission
 ↓
Form validation
 ↓
Service
 ↓
Selector / ORM
 ↓
Database
 ↓
Template / Redirect
```

Use:

```text
CBV-first
```

for:

- list;
- detail;
- create;
- update;
- delete;
- standard form workflows.

Use FBV for:

- simple actions;
- toggles;
- small POST commands;
- small exports;
- simple request-driven operations.

Do not put complex business workflows directly inside views.

---

# Phase 10 — Authorization design

For every protected feature, explicitly decide:

```text
Authentication?
Role?
Permission?
Object owner?
Rate limit?
```

For object-specific data:

```text
authenticated ≠ authorized
```

Verify ownership or object-level access.

Do not rely on frontend visibility for authorization.

---

# Phase 11 — Business logic placement

Use this rule:

```text
HTTP concerns       → View
Input validation    → Serializer/Form
Business operation  → Service
Complex read query  → Selector
Authorization       → Permission/Mixin/Decorator
Database structure  → Model
Presentation        → Template
Routing             → URL
```

Do not create a new abstraction unless the complexity justifies it.

---

# Phase 12 — Security

Review:

```text
CSP
CSRF
CORS
Redis
Rate limits
HTTPS
HSTS
Reverse proxy
Uploads
Error handling
Secrets
Authentication
Authorization
Object ownership
```

Sensitive operations must retain appropriate rate limiting.

---

# Phase 13 — Testing

At minimum test:

```text
Unauthenticated
Authenticated
Wrong role
Missing permission
Wrong owner
Valid owner
Invalid input
Rate-limited request
```

API/JWT:

```text
Expired/invalid token
401 behavior
403 behavior
Serializer validation
```

Session:

```text
Login required
CSRF behavior
Role denial
Permission denial
Redirect behavior
Logout
```

---

# Phase 14 — Architecture review

Before completing a substantial feature, verify:

## API

```text
[ ] API code is inside the owning Django app
[ ] api/ package is used when the feature is non-trivial
[ ] CBV is used for normal DRF resources
[ ] FBV is used only where simpler
[ ] serializers handle API validation/representation
[ ] services contain business workflows
[ ] selectors are used only where justified
[ ] permissions enforce authorization
[ ] views remain reasonably thin
```

## Session

```text
[ ] Feature belongs to the owning Django app
[ ] CBV is used for normal CRUD/form workflows
[ ] FBV is used only where simpler
[ ] forms handle input validation
[ ] services contain business workflows
[ ] selectors are used only where justified
[ ] permissions/mixins/decorators enforce authorization
[ ] views remain reasonably thin
```

---

# Phase 15 — Completion standard

A task is complete only when:

- package integration is correct;
- the authentication architecture is correct;
- the recommended architecture was considered and applied appropriately;
- existing architecture was preserved when appropriate;
- business logic is not unnecessarily duplicated;
- authorization is enforced server-side;
- security controls remain intact;
- migrations are created when needed;
- tests cover the affected behavior;
- no secrets are committed.

The agent should report:

```text
Architecture selected:
Authentication mode:
Files changed:
Business logic location:
Authorization approach:
Security controls:
Tests run:
Result:
```
