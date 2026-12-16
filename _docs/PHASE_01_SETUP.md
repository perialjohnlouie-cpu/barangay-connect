# Phase 1 — Project Setup & Environment Configuration

> **Duration:** Week 1
> **Goal:** Bootstrap the Django project, connect to Supabase, and configure the development environment.

---

## ✅ Phase 1 Checklist

- [ ] Install Python, pip, and virtualenv
- [ ] Create Django project and apps
- [ ] Set up Supabase project and get credentials
- [ ] Configure Django to use Supabase PostgreSQL
- [ ] Set up Supabase Storage bucket
- [ ] Configure environment variables
- [ ] Initialize Git repository
- [ ] Set up Django admin
- [ ] Configure static and media file handling
- [ ] Write base templates (base.html)

---

## 1.1 Prerequisites

Install the following before starting:

- Python 3.11+
- pip & virtualenv
- Git
- A Supabase account at [supabase.com](https://supabase.com)
- A code editor (VS Code recommended)

---

## 1.2 Create Virtual Environment & Install Dependencies

```bash
# Create project folder
mkdir barangay_system && cd barangay_system

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# Install dependencies
pip install django psycopg2-binary python-dotenv Pillow supabase djangorestframework django-cors-headers

# Save dependencies
pip freeze > requirements.txt
```

---

## 1.3 Create Django Project

```bash
django-admin startproject barangay_system .

# Create apps
python manage.py startapp accounts
python manage.py startapp complaints
python manage.py startapp announcements
python manage.py startapp reports
```

---

## 1.4 Set Up Supabase Project

1. Go to [supabase.com](https://supabase.com) → New Project
2. Name it `barangay-system`
3. Choose a strong database password
4. Note down the following from **Project Settings → API**:
   - `Project URL`
   - `anon public key`
   - `service_role secret key`
5. From **Project Settings → Database**:
   - `Host`, `Port`, `Database name`, `User`, `Password`

---

## 1.5 Environment Variables (.env)

Create a `.env` file in the project root:

```env
# Django
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Supabase Database (PostgreSQL Direct Connection)
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=your-supabase-db-password
DB_HOST=db.your-project-ref.supabase.co
DB_PORT=5432

# Supabase API
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-role-key

# Supabase Storage
SUPABASE_STORAGE_BUCKET=complaint-images
```

---

## 1.6 Django Settings Configuration

```python
# barangay_system/settings.py

import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv('SECRET_KEY')
DEBUG = os.getenv('DEBUG', 'False') == 'True'
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    'corsheaders',
    # Local apps
    'accounts',
    'complaints',
    'announcements',
    'reports',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    # ... rest of default middleware
]

# Database — Supabase PostgreSQL
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}

# Static & Media
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Templates
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.debug',
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
        ],
    },
}]
```

---

## 1.7 Supabase Storage Bucket Setup

In Supabase Dashboard → **Storage** → New Bucket:

```
Bucket name: complaint-images
Public: false (private — access via signed URLs)
```

Set bucket policies via SQL Editor:

```sql
-- Allow authenticated users to upload
CREATE POLICY "Allow uploads" ON storage.objects
  FOR INSERT WITH CHECK (
    bucket_id = 'complaint-images' AND auth.role() = 'authenticated'
  );

-- Allow officials to view all
CREATE POLICY "Allow official read" ON storage.objects
  FOR SELECT USING (bucket_id = 'complaint-images');
```

---

## 1.8 Base URL Configuration

```python
# barangay_system/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('complaints.urls')),
    path('accounts/', include('accounts.urls')),
    path('announcements/', include('announcements.urls')),
    path('reports/', include('reports.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

---

## 1.9 Base HTML Template

```html
<!-- templates/base.html -->
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Barangay System{% endblock %}</title>
    {% load static %}
    <link rel="stylesheet" href="{% static 'css/main.css' %}">
    {% block extra_css %}{% endblock %}
</head>
<body>
    {% include 'partials/navbar.html' %}

    <main class="container">
        {% if messages %}
            {% for message in messages %}
                <div class="alert alert-{{ message.tags }}">{{ message }}</div>
            {% endfor %}
        {% endif %}

        {% block content %}{% endblock %}
    </main>

    {% include 'partials/footer.html' %}
    <script src="{% static 'js/main.js' %}"></script>
    {% block extra_js %}{% endblock %}
</body>
</html>
```

---

## 1.10 Initial Migration & Admin

```bash
# Run first migration
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run dev server
python manage.py runserver
```

---

## 📦 Deliverables at End of Phase 1

| Deliverable | Status |
|---|---|
| Django project created and running | ✅ |
| Supabase project created | ✅ |
| Database connected (PostgreSQL via Supabase) | ✅ |
| Storage bucket configured | ✅ |
| `.env` file set up | ✅ |
| Base templates created | ✅ |
| All apps scaffolded | ✅ |

---

*Next → Phase 2: Authentication & User Management*
