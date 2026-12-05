from django.core.exceptions import PermissionDenied


def require_permission(user, permission):
    if not getattr(user, "is_authenticated", False) or not user.has_perm(permission):
        raise PermissionDenied(f"Se requiere el permiso '{permission}'.")
