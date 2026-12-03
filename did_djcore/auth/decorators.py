from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

from .audit import audit
from .config import core_config, role_of, role_redirects


def role_required(*allowed_roles):
    allowed = {str(role).lower() for role in allowed_roles}

    def decorator(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            role = role_of(request.user)
            if request.user.is_superuser or (role and str(role).lower() in allowed):
                return view(request, *args, **kwargs)

            audit(
                "role_access_denied",
                request,
                request.user,
                level="warning",
                extra={"required": sorted(allowed), "actual": role},
            )

            if core_config("CORE.AUTH_DENY_BEHAVIOR", "redirect") == "forbidden":
                return HttpResponseForbidden("You do not have permission to access this page.")

            target = role_redirects().get(str(role), core_config("CORE.LOGIN_REDIRECT_URL", "/"))
            return redirect(target)

        return wrapped
    return decorator
