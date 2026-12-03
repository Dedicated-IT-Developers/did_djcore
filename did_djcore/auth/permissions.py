from rest_framework.permissions import BasePermission


def role_permission(*allowed_roles):
    allowed = {str(role).lower() for role in allowed_roles}

    class RolePermission(BasePermission):
        message = "You do not have permission to access this resource."

        def has_permission(self, request, view):
            user = request.user
            if not user or not user.is_authenticated:
                return False
            if user.is_superuser:
                return True

            from .config import role_of
            role = role_of(user)
            return role is not None and str(role).lower() in allowed

    return RolePermission
