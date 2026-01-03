from functools import wraps

from django.contrib.auth import logout
from django.shortcuts import redirect


def _role_of(user):
    return getattr(getattr(user, "user_role", None), "role", None)


def role_required(required_role: str, login_url_name: str):
    """
    Require authentication AND a specific UserRole.
    If unauthenticated or wrong role, redirect to the correct login page.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(login_url_name)
            if _role_of(request.user) != required_role:
                # Ensure no role leakage; force logout and send to correct portal.
                logout(request)
                return redirect(login_url_name)
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def staff_required(login_url_name: str):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(login_url_name)
            if not (request.user.is_staff or request.user.is_superuser):
                logout(request)
                return redirect(login_url_name)
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
