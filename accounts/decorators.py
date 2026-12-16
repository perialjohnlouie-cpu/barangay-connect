from django.shortcuts import redirect
from functools import wraps

def official_required(view_func):
    """Restrict view to logged-in barangay officials only."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper

def admin_required(view_func):
    """Restrict view to logged-in system administrators only."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.role != 'admin':
            return redirect('official_dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper
