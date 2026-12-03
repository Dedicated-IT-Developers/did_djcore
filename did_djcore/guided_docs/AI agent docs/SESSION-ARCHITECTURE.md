# Session Project Architecture — AI Agent Reference

## Purpose

This document defines the recommended application architecture for **session/form-based Django projects** that use `did-djcore`.

It answers:

1. How should Django applications be organized?
2. Where should forms, services, permissions, and views live?
3. Should session projects use CBV, FBV, or a mixture?

## Recommended decision

### Primary recommendation

Use a **feature-oriented Django application structure**.

Use:

- **CBV as the default for CRUD/form/page workflows**
- **FBV for small actions and simple request-driven operations**
- **forms.py for Django form validation**
- **services.py for business operations**
- **selectors.py only when query logic becomes complex**
- **permissions/decorators for authorization**
- **urls.py for routing only**
- **templates grouped by application/domain**

The recommended style is **mixed CBV + FBV**, but intentionally **CBV-first for substantial page workflows**.

---

# 1. Recommended project structure

For a small application:

```text
students/
├── __init__.py
├── admin.py
├── apps.py
├── forms.py
├── models.py
├── urls.py
├── views.py
└── templates/
    └── students/
        ├── list.html
        ├── detail.html
        └── form.html
```

For a medium/large application:

```text
students/
├── __init__.py
├── admin.py
├── apps.py
├── models.py
├── forms.py
├── services.py
├── selectors.py
├── permissions.py
├── urls.py
│
├── views/
│   ├── __init__.py
│   ├── dashboard.py
│   ├── students.py
│   └── reports.py
│
├── templates/
│   └── students/
│       ├── dashboard.html
│       ├── students/
│       │   ├── list.html
│       │   ├── detail.html
│       │   ├── form.html
│       │   └── confirm_delete.html
│       └── reports/
│
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_forms.py
    ├── test_views.py
    ├── test_permissions.py
    └── test_services.py
```

## Why?

The Django app remains the domain boundary.

For example:

```text
students/
```

owns student-related:

- models;
- forms;
- services;
- queries;
- views;
- permissions;
- templates;
- tests.

This keeps unrelated application domains independent.

---

# 2. `models.py`

Responsible for:

- database structure;
- relationships;
- constraints;
- simple model-level invariants.

Avoid putting complete workflows into models.

For example:

```python
class Student(models.Model):
    student_number = models.CharField(
        max_length=30,
        unique=True,
    )
```

Complex workflows such as:

```text
enrollment
approval
transfer
graduation
```

belong in services when they involve multiple operations or business rules.

---

# 3. `forms.py`

For session-based projects, Django Forms are an important boundary.

Use forms for:

- request input;
- field validation;
- user-facing validation messages;
- ModelForm handling;
- form-specific normalization.

Example:

```python
class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = (
            "student_number",
            "first_name",
            "last_name",
        )
```

Do not place complex business workflows inside `clean()` methods.

Form validation answers:

> Is this submitted data valid?

A service answers:

> What should the application do with this valid data?

---

# 4. `services.py`

Use services for business operations.

Example:

```python
def create_student(*, cleaned_data, actor):
    ...
```

or:

```python
def approve_student(*, student, actor):
    ...
```

The service should contain the business operation, while the view handles HTTP concerns.

Preferred:

```text
POST request
    ↓
Form
    ↓
Service
    ↓
Database
    ↓
Redirect
```

This allows the same business operation to be reused from:

- browser views;
- admin actions;
- management commands;
- background jobs.

---

# 5. `selectors.py`

Use this only when read/query logic becomes meaningful or reusable.

Example:

```python
def get_active_students(*, department):
    return Student.objects.filter(
        department=department,
        is_active=True,
    )
```

Do not create selectors for every single ORM query.

Start simple:

```python
Student.objects.filter(...)
```

Introduce selectors when queries become complex, repeated, or performance-sensitive.

---

# 6. `permissions.py`

Use this for reusable authorization rules.

Session projects already use package-supported mechanisms such as:

```python
@login_required
```

and:

```python
@role_required("customer")
```

Django permissions can also be used:

```python
@permission_required(
    "students.review_student",
    raise_exception=True,
)
```

For object-level authorization, explicitly check the requested object's ownership/access rules.

---

# 7. CBV vs FBV

## Recommended: mixed, CBV-first

Do not choose one style for the entire project.

Use the style that best matches the operation.

---

# 8. Use CBV for standard CRUD

CBVs are particularly effective for:

- List;
- Detail;
- Create;
- Update;
- Delete;
- form workflows.

Example:

```python
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView

class StudentCreateView(
    LoginRequiredMixin,
    CreateView,
):
    model = Student
    form_class = StudentForm
    template_name = "students/students/form.html"
    success_url = "/students/"
```

This avoids repeating standard Django form-processing code.

---

# 9. Use FBV for simple actions

FBVs are excellent when the workflow is short and explicit.

Example:

```python
@login_required
@require_POST
def archive_student(request, pk):
    student = get_object_or_404(
        Student,
        pk=pk,
    )

    archive_student_service(
        student=student,
        actor=request.user,
    )

    return redirect("students:list")
```

Good FBV candidates:

- logout-style actions;
- toggle actions;
- simple POST commands;
- small exports;
- simple confirmation actions;
- very small dashboards;
- webhook-like browser endpoints.

Do not create a large CBV merely to avoid using a function.

---

# 10. Recommended CBV choices

| Requirement | Recommended CBV |
|---|---|
| List records | `ListView` |
| Display one record | `DetailView` |
| Create record | `CreateView` |
| Update record | `UpdateView` |
| Delete record | `DeleteView` |
| Generic page with custom behavior | `TemplateView` |
| Multiple operations | Custom CBV |
| Complex POST command | FBV or explicit CBV |
| Simple action | FBV |

---

# 11. Authentication and authorization

The package provides session authentication routes under:

```python
path(
    "auth/",
    include(
        "did_djcore.auth.urls"
    ),
)
```

The documented session architecture uses:

```text
/auth/login/
/auth/register/
/auth/password-reset/
```

Application pages should use the existing session authentication mechanism.

## Typical authorization stack

For a page:

```text
Request
  ↓
@login_required
  ↓
role_required(...)
  ↓
permission_required(...)
  ↓
object ownership check
  ↓
business logic
  ↓
response
```

Not every endpoint requires every layer. Use only the layers required by the feature.

---

# 12. CBV security pattern

For authenticated pages:

```python
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView

class StudentDetailView(
    LoginRequiredMixin,
    DetailView,
):
    model = Student
    template_name = "students/detail.html"
```

For role restrictions, use the package's role mechanism in the CBV dispatch flow.

For Django permissions:

```python
class StudentReviewView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    permission_required = "students.review_student"
    raise_exception = True
```

For object ownership, do not rely only on `LoginRequiredMixin`.

---

# 13. FBV security pattern

For a small protected operation:

```python
@login_required
@permission_required(
    "students.export_report",
    raise_exception=True,
)
@require_POST
@rate_limit(ip_key, "3/m")
def export_report(request):
    ...
```

This follows the same security principles already documented for the package.

---

# 14. Where should templates live?

Keep templates inside the application:

```text
students/
└── templates/
    └── students/
        ├── dashboard.html
        ├── list.html
        ├── detail.html
        └── form.html
```

For authentication template overrides, continue using the package's documented location:

```text
templates/
└── core_auth/
```

Do not mix application templates with authentication overrides unnecessarily.

---

# 15. Recommended view organization

## Small app

One file is enough:

```text
students/
    views.py
```

Example:

```python
class StudentListView(...):
    ...

class StudentDetailView(...):
    ...

def archive_student(...):
    ...
```

## Growing app

Split views by feature:

```text
students/
    views/
        __init__.py
        dashboard.py
        students.py
        reports.py
```

This is preferable to creating:

```text
views_student_list.py
views_student_create.py
views_student_detail.py
views_student_delete.py
```

unless there is a compelling reason.

---

# 16. Recommended session architecture

```text
HTTP Request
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

For read operations:

```text
Request
 ↓
Authentication
 ↓
Authorization
 ↓
Selector / ORM
 ↓
Template
```

For write operations:

```text
Request
 ↓
Authentication
 ↓
Authorization
 ↓
Form
 ↓
Service
 ↓
Database
 ↓
Redirect
```

---

# 17. Transactions

If an operation modifies multiple records or must succeed/fail as one business operation, use an explicit transaction.

Example:

```python
from django.db import transaction

@transaction.atomic
def approve_student(*, student, actor):
    ...
```

The service layer is normally the best place for this boundary.

---

# 18. Do not put everything into `views.py`

Avoid:

```python
def create_student(request):
    # 150 lines
    # validation
    # business rules
    # database updates
    # email
    # audit
    # notifications
    # permissions
    # ...
```

Prefer:

```text
View
 ↓
Form
 ↓
Service
 ↓
Selector/ORM
 ↓
Response
```

The view should coordinate the request, not become the entire application.

---

# 19. Do not over-engineer

For most Django session applications, you do NOT need:

```text
repositories/
use_cases/
domain/
commands/
queries/
interfaces/
adapters/
factories/
```

unless the project has enough complexity to justify them.

A practical architecture is:

```text
models
forms
services
selectors        # when needed
permissions
views
urls
templates
tests
```

---

# 20. Recommended decision matrix

| Situation | Recommended |
|---|---|
| Standard CRUD page | CBV |
| Standard Django form | CBV |
| List/detail/create/update/delete | CBV |
| Simple POST action | FBV |
| Toggle/command action | FBV |
| Complex page workflow | CBV + service |
| Complex business operation | Service |
| Complex read/query | Selector |
| Input validation | Form |
| Authorization | Mixins/decorators/permissions |
| Object-level security | Explicit ownership check |
| Sensitive operation | Rate limiting |

## Overall recommendation

```text
CBV-first
FBV-when-simpler
Forms-for-input-validation
Services-for-business-logic
Selectors-for-complex-reads
Permissions-for-authorization
Templates-per-domain
Views-per-domain
```

---

# Final session architecture rule

When starting a new session-based Django application, default to:

```text
app/
├── models.py
├── forms.py
├── services.py
├── selectors.py          # only when needed
├── permissions.py
├── urls.py
│
├── views.py              # start here
│   # or views/ when the app grows
│
├── templates/
│   └── app/
│
└── tests/
```

Use **CBV-first for standard CRUD and form workflows**.

Use **FBV for small, explicit actions**.

Keep business logic outside views.

Keep authentication inside the established package/Django session flow.

Keep authorization server-side.

Grow the architecture only when the application's complexity requires it.
