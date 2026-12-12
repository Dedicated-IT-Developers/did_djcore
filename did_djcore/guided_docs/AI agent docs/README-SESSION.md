# did-djcore — Session-based Authentication

This guide contains the **session-based authentication implementation** for `did-djcore`. It assumes the general Django project setup in `README.md` has already been completed.


> **Flow:** General setup → authentication URLs → template overrides → sample app → decorators → permissions → data-owner checks → rate limiting → CBV security → logout.

# Installations:

Complete the general project foundation first, then use this document for the session-based authentication flow.

open: `README.md`


### config/urls.py:

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),
]
```
You have now your full authentication system

- http://127.0.0.1:8000/auth/login
- /auth/register/
- /auth/password-reset/

# Overriding authentication Templates:

These templates let the project replace the package's default authentication pages while retaining the package authentication flow.

### templates\core_auth\login.html

```html
<h1>Sign in</h1>
<p class="muted">Use your email address and password.</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    {% if form.non_field_errors %}<div class="error">{{ form.non_field_errors }}</div>{% endif %}
    <button type="submit">Sign in</button>
</form>
<p><a href="{% url 'core_auth:register' %}">Create an account</a></p>
<p><a href="{% url 'core_auth:password_reset_request' %}">Forgot password?</a></p>
```

### templates\core_auth\register.html
```html
<h1>Create account</h1>
<p class="muted">A verification email will be sent after registration.</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Register</button>
</form>
<p><a href="{% url 'core_auth:login' %}">Already have an account?</a></p>
```

Package activation only sets Django `is_active`; it does not set a custom
`is_email_verified` field. Consumer-owned verification and invitation policy
must remain explicit in application code.

### templates\core_auth\password_reset_request.html
```html
<h1>Reset password</h1>
<p class="muted">Enter your email. The response is intentionally identical whether the account exists.</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Send reset link</button>
</form>
```

### templates\core_auth\password_reset_confirm.html
```html
<h1>Set new password</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Update password</button>
</form>
```

# Create sample app 

Use a small application to verify that authenticated pages and URL inclusion work correctly before building the application's full feature set.

`py manage.py startapp customer`

Note: on your `.env`, specify the redirect based on user role
```environment
# .env
AUTH_ROLE_REDIRECTS=manager=/manager/,admin=/admin/,customer=/customer/,officer=/officer/,cashier=/cashier/
```

### customer\views.py

- let's create views

```python
from django.shortcuts import render
def index(request):
    return render(request, 'customer/index.html')
```

### customer\urls.py
```python
from django.urls import path
from .views import index
urlpatterns = [
    path('', index, name='index'),
]
```

### Activate urls on config
- config\urls.py

```python
from django.contrib import admin
from django.urls import path, include
urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),

    path('customer/', include('customer.urls')), # customer page
]
```

### Then Create your `templates\customer\index.html`

```html
<main>
    <h1>Customer Dashboard</h1>
    <p>Welcome to your customer account.</p>

    <section>
        <h2>Quick Links</h2>
        <ul>
            <li><a href="/profile/">View your profile</a></li>
            <li><a href="/orders/">View your orders</a></li>
            <li>
                <form method="post" action="/auth/logout/">
                    {% csrf_token %}
                    <button type="submit">Log out</button>
                </form>
            </li>
        </ul>
    </section>
</main>
```

## Decorators

Decorators provide request-level access controls for session-based browser views.

### Login Required:

Require an authenticated session before allowing the view to execute.

- example:

```python
from django.contrib.auth.decorators import login_required

@login_required
def dashboard(request):
    return render(request, "dashboard.html")
```

customer/views.py

```python
@login_required
def index(request):
    return render(request, "customer/index.html")
```

### Role Required:

Restrict a view to users with the required application role.

- example:

```python
from did_djcore.auth.decorators import role_required

@role_required("moderator")
def moderator(request):
    return render(request, "moderator/index.html")

@role_required("admin")
def admin_panel(request): 
    return render(request, "admin/admin_panel.html")

```

customer/views.py

```python
@role_required("customer")
def index(request):
    return render(request, "customer/index.html")
```

### Permission:

Use Django model permissions when access needs to be tied to a specific capability rather than only a role.

Assign model permission: `user.user_permissions.add(Permission.objects.get(codename="review_profilenote"))`

Example:
```python
# models.py
class ProfileNote(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.CharField(max_length=200)
    class Meta:
        permissions = [("review_profilenote", "Can review profile notes")] # add permission
```

Protect with: `@permission_required("users.review_profilenote", raise_exception=True)`

Example:
```python
# views.py
from django.contrib.auth.decorators import permission_required

@permission_required("users.review_profilenote", raise_exception=True)
def review_notes(request):
    return render(request, "users/review_notes.html")
```

Template UI can use: `{% if perms.users.review_profilenote %}`

### Checking Data Owner:

For object-level authorization, verify that the authenticated user is allowed to access the specific record.

```python
@login_required
def note_detail(request, pk):
    note = get_object_or_404(ProfileNote, pk=pk)
    if note.owner_id != request.user.id and not request.user.is_superuser and request.user.role != "moderator":
        return HttpResponseForbidden("Not permitted for this object.")
    return render(request, "users/note_detail.html", {"note": note})
```

### Rate Limiting:

Rate-limit sensitive operations in addition to authentication and permission checks.

- Function-based Views (FBV) — secure export:

```python
# views.py

@login_required
@permission_required("students.export_report", raise_exception=True)
@require_POST
@rate_limit(ip_key, "3/m")
def export_report(request):
    return JsonResponse({"status": "queued"})
```

### FBV urls:

```python
from django.urls import path
from . import views
urlpatterns = [
 path("dashboard/", views.dashboard),
 path("profile/", views.profile), 
 path("moderator/", views.moderator),
 path("admin-panel/", views.admin_panel), 
 path("notes/<int:pk>/", views.note_detail),
 path("review-notes/", views.review_notes),
]
```

CBV (Class-based Views):

### Login Required:

```python
# views.py

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView

class DashboardView(LoginRequiredMixin, DetailView):
    template_name = "students/dashboard.html"
    def get(self, request, *args, **kwargs): 
        return self.render_to_response({})

```

### Role Required:

```python
from did_djcore.auth.decorators import role_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView

@method_decorator(role_required("moderator"), name="dispatch")
class ModerationView(LoginRequiredMixin, DetailView):
    template_name = "students/moderation.html"
    def get(self, request, *args, **kwargs): 
        return self.render_to_response({})
```

### Permission Required Mixin:

```python
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import DetailView

class ReviewView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    permission_required = "students.review_student"
    raise_exception = True
    template_name = "students/student_list.html"
    def get(self, request, *args, **kwargs): 
        return self.render_to_response({"students": Student.objects.all()})

class StudentDetailView(LoginRequiredMixin, DetailView):
    model = Student; template_name = "students/student_detail.html"
    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not can_view_student(request.user, self.object): 
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
```

Rate Limiting

- CBV — secure export

```python
class ExportReportView(View):
    @method_decorator(login_required)
    @method_decorator(permission_required("students.export_report", raise_exception=True))
    @method_decorator(require_POST)
    @method_decorator(rate_limit(ip_key, "3/m"))
    def dispatch(self, request, *args, **kwargs):
        return JsonResponse({"status": "queued"})
```

### CBV Urls:
```python
path("cbv/dashboard/", DashboardView.as_view()),
path("cbv/moderation/", ModerationView.as_view()),
path("cbv/students/<int:pk>/", StudentDetailView.as_view()),
```


Logout:

```html
<!-- From path('auth/', include('did_djcore.auth.urls')), -->
<form method="post" action="/auth/logout/">
    {% csrf_token %}
    <button type="submit">Log out</button>
</form>
```
