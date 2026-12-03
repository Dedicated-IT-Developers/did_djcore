# API Project Architecture — AI Agent Reference

## Purpose

This document defines the recommended application architecture for **API-based Django/DRF projects** that use `did-djcore`.

It answers three recurring design questions:

1. Where should API code live?
2. Should serializers, services, views, and URLs be separated?
3. Should the project use CBV, FBV, or a mixture?

## Recommended decision

### Primary recommendation

Use a **feature-oriented application structure with a dedicated `api/` package inside each Django app**.

Use:

- **CBV / DRF generic views or ViewSets as the default**
- **FBV only for very small/simple endpoints**
- **services for business operations**
- **serializers for API input/output validation and representation**
- **selectors for complex read/query logic when needed**
- **permissions for authorization**
- **API URLs inside the app's API package**
- **tests grouped by the same responsibility**

Do **not** put all API logic for the entire project into one global `api/` folder.

The API should be organized **per Django domain/application**.

---

# 1. Recommended project structure

For a small API:

```text
project/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── ...
│
├── users/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── ...
│
├── students/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── services.py
│   ├── permissions.py
│   ├── urls.py
│   └── tests.py
│
└── manage.py
```

This is acceptable while the application is small.

For a medium/large API, use:

```text
project/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── ...
│
├── users/
│   ├── models.py
│   ├── services.py
│   ├── selectors.py
│   ├── permissions.py
│   └── api/
│       ├── __init__.py
│       ├── serializers.py
│       ├── views.py
│       ├── urls.py
│       └── tests/
│           ├── __init__.py
│           ├── test_auth.py
│           └── test_profile.py
│
├── students/
│   ├── models.py
│   ├── services.py
│   ├── selectors.py
│   ├── permissions.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── test_students.py
│   │       └── test_permissions.py
│   └── ...
│
└── manage.py
```

## Why this structure?

The Django app remains the **domain boundary**.

For example:

```text
students/
```

owns student-related:

- models;
- business rules;
- queries;
- API;
- permissions;
- tests.

Another application:

```text
payments/
```

owns payment-related behavior.

This prevents a large project from eventually becoming:

```text
api/
    student_views.py
    payment_views.py
    employee_views.py
    customer_views.py
    ...
```

where unrelated domains become tightly coupled.

---

# 2. What belongs in each file?

## `models.py`

Responsible for:

- database structure;
- model relationships;
- simple model-level invariants;
- database constraints.

Do not put complete application workflows into models.

---

## `api/serializers.py`

Responsible for:

- request validation;
- field validation;
- converting model/domain data into API representations;
- converting validated request data into structured input.

Example:

```python
class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = (
            "id",
            "student_number",
            "first_name",
            "last_name",
        )
```

Do not turn serializers into large business-service classes.

A serializer may perform validation, but complex business workflows should move to `services.py`.

---

## `services.py`

Responsible for **business operations and state-changing workflows**.

Examples:

```python
def enroll_student(*, student, subject, actor):
    ...

def approve_student(*, student, actor):
    ...

def transfer_student(*, student, destination, actor):
    ...
```

A service should answer:

> "What business operation is being performed?"

The API view should answer:

> "How does HTTP invoke that operation?"

This separation makes the same business operation reusable from:

- API;
- admin;
- management commands;
- background jobs;
- future interfaces.

---

## `selectors.py`

Use this only when query/read logic becomes complex.

Examples:

```python
def get_student(*, student_id):
    ...

def list_active_students(*, department):
    ...

def get_student_summary(*, student):
    ...
```

Do not create `selectors.py` just because it is fashionable.

For simple projects:

```python
Student.objects.filter(...)
```

inside the view or service can be acceptable.

Introduce selectors when queries become:

- reused;
- complex;
- performance-sensitive;
- difficult to test;
- part of a meaningful domain query.

---

## `api/views.py`

Responsible for the HTTP/API boundary:

- request handling;
- authentication;
- permissions;
- serializer selection;
- status codes;
- calling services/selectors;
- returning API responses.

A view should generally be thin.

Preferred:

```python
class StudentApproveAPIView(APIView):
    permission_classes = [
        IsAuthenticated,
        CanApproveStudent,
    ]

    def post(self, request, pk):
        student = get_object_or_404(Student, pk=pk)

        approve_student(
            student=student,
            actor=request.user,
        )

        return Response(
            {"detail": "Student approved."},
            status=status.HTTP_200_OK,
        )
```

Avoid putting a 100-line business workflow directly inside `post()`.

---

## `api/urls.py`

Responsible for API routing only.

Example:

```python
from django.urls import path
from .views import StudentListCreateAPIView
from .views import StudentDetailAPIView

urlpatterns = [
    path(
        "students/",
        StudentListCreateAPIView.as_view(),
        name="student-list",
    ),
    path(
        "students/<int:pk>/",
        StudentDetailAPIView.as_view(),
        name="student-detail",
    ),
]
```

Do not put business logic in URLs.

---

## `permissions.py`

Responsible for authorization rules that are reusable or meaningful at the application level.

Examples:

```python
class CanApproveStudent(BasePermission):
    ...
```

Role and permission checks should be enforced server-side.

Do not rely on frontend route visibility for API security.

---

# 3. `api.py` versus `api/` package

## Avoid this for medium/large applications

```text
students/
    api.py
```

This can work for a very small app, but it becomes crowded quickly.

## Prefer this

```text
students/
    api/
        serializers.py
        views.py
        urls.py
```

The package gives the application room to grow.

If needed later:

```text
students/
    api/
        serializers/
            student.py
            enrollment.py
        views/
            student.py
            enrollment.py
        urls/
            student.py
            enrollment.py
```

Do not start with this level of fragmentation unless the application actually needs it.

---

# 4. Should serializers, services, views, and APIs be separated?

## Yes — but according to complexity.

Recommended progression:

### Small feature

```text
students/
    models.py
    serializers.py
    views.py
    urls.py
```

### Medium feature

```text
students/
    models.py
    services.py
    selectors.py
    permissions.py
    api/
        serializers.py
        views.py
        urls.py
```

### Large feature

```text
students/
    models/
    services/
    selectors/
    permissions/
    api/
        serializers/
        views/
        urls/
        tests/
```

The architecture should grow with the domain.

Do not create 20 files for a CRUD feature containing 100 lines of code.

---

# 5. CBV vs FBV for API projects

## Default: CBV

For DRF APIs, use **class-based views as the primary approach**.

Preferred tools include:

```text
APIView
GenericAPIView
ListCreateAPIView
RetrieveUpdateAPIView
RetrieveDestroyAPIView
ViewSet
ModelViewSet
```

Choose the smallest suitable abstraction.

### CRUD

Use generic views or ViewSets.

Example:

```python
class StudentListCreateAPIView(
    generics.ListCreateAPIView,
):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
```

### Detail CRUD

```python
class StudentDetailAPIView(
    generics.RetrieveUpdateDestroyAPIView,
):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
```

### Custom action

Use `APIView` or a ViewSet action when the operation is not ordinary CRUD.

```python
class StudentApproveAPIView(APIView):
    ...
```

---

# 6. When to use FBV

Use function-based API views when the endpoint is genuinely small and a function is clearer.

Example:

```python
@api_view(["GET"])
def health_check(request):
    return Response({"status": "ok"})
```

Good candidates:

- health checks;
- extremely simple webhook endpoints;
- tiny utility endpoints;
- simple read-only endpoints.

Do not force FBV everywhere for consistency.

---

# 7. When to use ViewSets

Use ViewSets when the resource naturally follows RESTful CRUD operations.

Example:

```text
GET     /students/
POST    /students/
GET     /students/10/
PUT     /students/10/
PATCH   /students/10/
DELETE  /students/10/
```

A ViewSet can keep these operations together.

For a resource with unusual workflows:

```text
approve
reject
archive
restore
publish
```

keep the actions explicit and avoid turning the ViewSet into a giant controller.

---

# 8. Recommended API decision matrix

| Situation | Recommended |
|---|---|
| Standard CRUD | GenericAPIView / generic views |
| CRUD resource with many standard actions | ViewSet |
| Custom business operation | APIView or explicit ViewSet action |
| Very small endpoint | FBV |
| Complex business workflow | CBV + service |
| Complex read/query logic | CBV + selector |
| Reusable authorization | Permission class |
| Request validation | Serializer |
| Database structure | Model |
| Business transaction | Service |
| Complex query | Selector |

## Overall recommendation

```text
CBV-first
FBV-when-simpler
Services-for-business-logic
Selectors-for-complex-reads
Serializers-for-validation/representation
Permissions-for-authorization
API-package-per-domain
```

---

# 9. Request flow

Recommended API architecture:

```text
HTTP Request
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
HTTP Response
```

For read-heavy operations:

```text
HTTP Request
     ↓
View
     ↓
Authentication
     ↓
Permission
     ↓
Selector
     ↓
Serializer
     ↓
Response
```

---

# 10. Transaction boundary

Business operations that change multiple pieces of state should have an explicit transaction boundary.

Example:

```python
from django.db import transaction

@transaction.atomic
def approve_student(*, student, actor):
    ...
```

The service layer is usually the appropriate place for this because it represents the business operation.

---

# 11. API authentication integration

For this package, API authentication is included under:

```python
path(
    "api/auth/",
    include(
        "did_djcore.auth.api_urls"
    ),
)
```

The existing package documentation uses JWT access/refresh authentication and a centralized frontend request/refresh flow. The agent must preserve that architecture rather than implementing a second token system.

---

# 12. Do not over-engineer

Do not automatically create:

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

unless the project's complexity actually requires them.

For most Django systems, this is enough:

```text
models
services
selectors
permissions
api
```

The objective is **separation of responsibility without unnecessary abstraction**.

---

# Final API architecture rule

When starting a new API application, default to:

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

Use **CBV-first** for DRF.

Use FBV when the endpoint is simpler as a function.

Keep business logic outside API views.

Keep API code inside the domain application.

Do not create a global project-wide API folder unless there is a specific architectural reason.
