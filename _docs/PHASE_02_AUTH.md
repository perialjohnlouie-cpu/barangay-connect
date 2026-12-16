# Phase 2 — Authentication & User Management (Officials Only)

> **Duration:** Week 2
> **Goal:** Build login/logout for barangay officials only. Residents do NOT need accounts — they submit complaints as guests using their full name.

---

## ✅ Phase 2 Checklist

- [ ] Create custom User model (officials only)
- [ ] Official login and logout views
- [ ] Role-based access control (Official, Admin)
- [ ] Official profile page
- [ ] Password change for officials
- [ ] Protect official views with login_required
- [ ] Role-based redirect after login
- [ ] Create official accounts via Django Admin only
- [ ] Supabase RLS policies for officials table

---

## 2.1 What Changed From Original Plan

| Original | Updated |
|---|---|
| Residents register with username/password | Residents submit as guests — no account |
| Custom User model with `role = resident` | User model is for officials only |
| Registration form for residents | No registration page at all |
| `resident = ForeignKey(User)` on complaints | `submitter_name = CharField` on complaints |
| Supabase Auth for residents | Supabase Auth for officials only |

---

## 2.2 Custom User Model (Officials Only)

```python
# accounts/models.py

from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('official', 'Barangay Official'),
        ('admin', 'System Admin'),
    ]

    role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default='official'
    )
    phone_number = models.CharField(max_length=15, blank=True)
    position = models.CharField(
        max_length=100, blank=True,
        help_text='e.g. Barangay Captain, Secretary, Kagawad'
    )
    profile_picture = models.ImageField(
        upload_to='profiles/', blank=True, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def is_admin(self):
        return self.role == 'admin'

    def __str__(self):
        return f"{self.get_full_name()} — {self.position or self.role}"
```

Register in settings:

```python
# settings.py
AUTH_USER_MODEL = 'accounts.User'
```

---

## 2.3 Migration

```bash
python manage.py makemigrations accounts
python manage.py migrate
```

---

## 2.4 Official Login / Logout Views

```python
# accounts/views.py

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages

def login_view(request):
    # Redirect already-logged-in officials
    if request.user.is_authenticated:
        return redirect('official_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome, {user.get_full_name() or user.username}!')
            return redirect('official_dashboard')
        messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')

@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name  = request.POST.get('last_name', user.last_name)
        user.phone_number = request.POST.get('phone_number', user.phone_number)
        user.position = request.POST.get('position', user.position)
        user.save()
        messages.success(request, 'Profile updated.')
        return redirect('profile')
    return render(request, 'accounts/profile.html')
```

---

## 2.5 Official Access Decorator

```python
# accounts/decorators.py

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
```

Apply it to all official-only views:

```python
from accounts.decorators import official_required

@official_required
def official_dashboard(request):
    ...
```

---

## 2.6 URL Configuration

```python
# accounts/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('login/',   views.login_view,  name='login'),
    path('logout/',  views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
]
```

---

## 2.7 Login Template

```html
<!-- templates/accounts/login.html -->
{% extends 'base.html' %}
{% block title %}Official Login — Barangay System{% endblock %}

{% block content %}
<div class="auth-container">
    <h2>Barangay Official Login</h2>
    <p class="auth-note">
        This login is for barangay officials only.
        Residents do not need an account to submit complaints.
    </p>

    {% if messages %}
        {% for message in messages %}
        <div class="alert alert-{{ message.tags }}">{{ message }}</div>
        {% endfor %}
    {% endif %}

    <form method="POST">
        {% csrf_token %}
        <div class="form-group">
            <label for="username">Username</label>
            <input type="text" id="username" name="username"
                   class="form-control" required autofocus>
        </div>
        <div class="form-group">
            <label for="password">Password</label>
            <input type="password" id="password" name="password"
                   class="form-control" required>
        </div>
        <button type="submit" class="btn btn-primary btn-block">
            Log In
        </button>
    </form>

    <p class="auth-footer">
        Are you a resident?
        <a href="{% url 'submit_complaint' %}">Submit a complaint here</a>
        — no account needed.
    </p>
</div>
{% endblock %}
```

---

## 2.8 Creating Official Accounts

Official accounts are created only through Django Admin — there is no public registration page.

```bash
# Create the first superuser (System Admin)
python manage.py createsuperuser
```

Then in Django Admin (`/admin/`):

1. Go to **Accounts → Users → Add User**
2. Fill in username, password, first name, last name
3. Set **Role** to `official`
4. Set **Position** (e.g. "Barangay Captain", "Kagawad")
5. Save

```python
# accounts/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class OfficialAdmin(UserAdmin):
    list_display = ['username', 'get_full_name', 'position', 'role', 'is_active']
    list_filter  = ['role', 'is_active']
    search_fields = ['username', 'first_name', 'last_name', 'position']

    fieldsets = UserAdmin.fieldsets + (
        ('Barangay Info', {
            'fields': ('role', 'position', 'phone_number', 'profile_picture')
        }),
    )
```

---

## 2.9 Settings — Login Redirect

```python
# settings.py

LOGIN_URL          = '/accounts/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/'
```

---

## 2.10 Supabase RLS for Officials Table

```sql
-- Enable RLS on the accounts_user table
ALTER TABLE accounts_user ENABLE ROW LEVEL SECURITY;

-- Officials can read their own record
CREATE POLICY "Officials view own profile"
  ON accounts_user FOR SELECT
  USING (id = current_setting('app.current_user_id')::int);

-- Officials can update their own profile
CREATE POLICY "Officials update own profile"
  ON accounts_user FOR UPDATE
  USING (id = current_setting('app.current_user_id')::int);

-- Admins can view all officials
CREATE POLICY "Admins view all officials"
  ON accounts_user FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM accounts_user
      WHERE id = current_setting('app.current_user_id')::int
      AND role = 'admin'
    )
  );
```

---

## 2.11 Navigation Logic

```html
<!-- templates/partials/navbar.html -->
<nav class="navbar">
    <a href="{% url 'home' %}" class="nav-brand">Barangay System</a>

    <div class="nav-links">
        <a href="{% url 'announcement_list' %}">Announcements</a>
        <a href="{% url 'submit_complaint' %}">Submit Complaint</a>
        <a href="{% url 'track_complaint' %}">Track Complaint</a>
        <a href="{% url 'transparency_board' %}">Transparency</a>

        {% if user.is_authenticated %}
            <a href="{% url 'official_dashboard' %}">Dashboard</a>
            <a href="{% url 'profile' %}">{{ user.get_full_name }}</a>
            <a href="{% url 'logout' %}">Log Out</a>
        {% else %}
            <a href="{% url 'login' %}" class="btn-outline">Official Login</a>
        {% endif %}
    </div>
</nav>
```

---

## 📦 Deliverables at End of Phase 2

| Deliverable | Status |
|---|---|
| User model for officials only | ✅ |
| Official login and logout | ✅ |
| Official profile edit page | ✅ |
| `official_required` decorator | ✅ |
| Official accounts created via Django Admin | ✅ |
| No resident registration — by design | ✅ |
| Supabase RLS for officials table | ✅ |
| Navbar shows login only for officials | ✅ |

---

*Next → Phase 3: Complaint Submission with Image & Location (no login required)*
