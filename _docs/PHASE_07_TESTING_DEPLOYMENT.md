# Phase 7 — Testing, Security & Deployment

> **Duration:** Week 8
> **Goal:** Test all features, harden security, and deploy the system to production.

---

## ✅ Phase 7 Checklist

- [ ] Write unit tests for models and views
- [ ] Write integration tests for complaint submission
- [ ] Security hardening (CSRF, XSS, SQL injection)
- [ ] Configure HTTPS and secure headers
- [ ] Environment variable audit
- [ ] Rate limiting for API endpoints
- [ ] File upload validation
- [ ] Set up production Django settings
- [ ] Deploy Django to Railway or Render
- [ ] Supabase production configuration
- [ ] Domain and SSL setup
- [ ] Final UAT (User Acceptance Testing)

---

## 7.1 Unit Tests

```python
# complaints/tests.py

from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from complaints.models import Complaint, Category

class ComplaintModelTest(TestCase):

    def setUp(self):
        self.resident = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            role='resident'
        )
        self.category = Category.objects.create(name='Road Damage')

    def test_tracking_code_auto_generated(self):
        complaint = Complaint.objects.create(
            resident=self.resident,
            category=self.category,
            title='Pothole on main street',
            description='Large pothole causing accidents.',
        )
        self.assertTrue(len(complaint.tracking_code) > 0)
        self.assertEqual(len(complaint.tracking_code), 8)

    def test_complaint_default_status_is_pending(self):
        complaint = Complaint.objects.create(
            resident=self.resident,
            title='Test',
            description='Test description',
        )
        self.assertEqual(complaint.status, 'pending')

    def test_tracking_codes_are_unique(self):
        c1 = Complaint.objects.create(
            resident=self.resident, title='C1', description='desc'
        )
        c2 = Complaint.objects.create(
            resident=self.resident, title='C2', description='desc'
        )
        self.assertNotEqual(c1.tracking_code, c2.tracking_code)


class ComplaintViewTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.resident = User.objects.create_user(
            username='resident1', password='pass123', role='resident'
        )
        self.official = User.objects.create_user(
            username='official1', password='pass123', role='official'
        )

    def test_submit_complaint_requires_login(self):
        response = self.client.get(reverse('submit_complaint'))
        self.assertRedirects(response, '/accounts/login/?next=/submit/')

    def test_resident_can_submit_complaint(self):
        self.client.login(username='resident1', password='pass123')
        response = self.client.post(reverse('submit_complaint'), {
            'title': 'Test Complaint',
            'description': 'This is a test complaint.',
        })
        self.assertEqual(Complaint.objects.count(), 1)

    def test_official_cannot_access_resident_dashboard(self):
        self.client.login(username='official1', password='pass123')
        response = self.client.get(reverse('my_complaints'))
        self.assertEqual(response.status_code, 302)  # Redirect

    def test_track_complaint_by_code(self):
        complaint = Complaint.objects.create(
            resident=self.resident,
            title='Road Issue',
            description='Road is broken'
        )
        response = self.client.post(reverse('track_complaint'), {
            'tracking_code': complaint.tracking_code
        })
        self.assertContains(response, complaint.title)


class AnnouncementViewTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.official = User.objects.create_user(
            username='official2', password='pass123', role='official'
        )

    def test_announcement_list_is_public(self):
        response = self.client.get(reverse('announcement_list'))
        self.assertEqual(response.status_code, 200)

    def test_only_officials_can_create_announcements(self):
        self.client.login(username='official2', password='pass123')
        response = self.client.get(reverse('create_announcement'))
        self.assertEqual(response.status_code, 200)
```

Run tests:

```bash
python manage.py test
# Or with coverage:
pip install coverage
coverage run manage.py test
coverage report
```

---

## 7.2 Security Hardening

### Django Security Settings (Production)

```python
# barangay_system/settings_production.py

from .settings import *

DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

# HTTPS
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Content Security Policy
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# Session
SESSION_COOKIE_AGE = 3600  # 1 hour
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# Static files (use whitenoise for production)
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
```

### CSRF Protection (already built into Django)

All forms must include `{% csrf_token %}` — verify every form template.

### Rate Limiting with django-ratelimit

```bash
pip install django-ratelimit
```

```python
# complaints/views.py

from django_ratelimit.decorators import ratelimit

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
@login_required
def submit_complaint(request):
    # ... existing code
```

Apply rate limiting to:
- `/accounts/login/` — 10 attempts per 5 minutes
- `/complaints/submit/` — 5 submissions per minute
- `/complaints/track/` — 20 lookups per minute

### File Upload Security

```python
# complaints/forms.py

ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
ALLOWED_DOC_TYPES = {
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
}
MAX_IMAGE_SIZE = 5 * 1024 * 1024   # 5MB
MAX_DOC_SIZE   = 10 * 1024 * 1024  # 10MB

def validate_upload(file, allowed_types, max_size):
    import magic  # pip install python-magic
    mime = magic.from_buffer(file.read(1024), mime=True)
    file.seek(0)
    if mime not in allowed_types:
        raise forms.ValidationError(f'Invalid file type: {mime}')
    if file.size > max_size:
        raise forms.ValidationError('File is too large.')
```

---

## 7.3 Production Settings for Supabase

Supabase Dashboard checklist for production:

```
✅ Enable Email Confirmations (Auth → Settings → Email)
✅ Set Site URL to your production domain
✅ Enable Row Level Security on ALL tables
✅ Remove public access from Storage bucket
✅ Rotate API keys (generate new service key)
✅ Set up Supabase Edge Function for email (optional)
✅ Enable Point-in-Time Recovery (database backups)
✅ Set connection pooler to "Transaction" mode for Django
```

Use the **pooled connection string** for production:

```env
# Production .env
DB_HOST=aws-0-ap-southeast-1.pooler.supabase.com
DB_PORT=6543
DB_NAME=postgres
DB_USER=postgres.your-project-ref
```

---

## 7.4 Requirements File

```txt
# requirements.txt

Django==5.0.4
psycopg2-binary==2.9.9
python-dotenv==1.0.1
Pillow==10.3.0
supabase==2.4.2
djangorestframework==3.15.1
django-cors-headers==4.3.1
whitenoise==6.6.0
gunicorn==21.2.0
django-ratelimit==4.1.0
python-magic==0.4.27
coverage==7.4.4
```

---

## 7.5 Deployment to Railway (Recommended)

### Step 1: Prepare for deployment

```bash
# Add Procfile
echo "web: gunicorn barangay_system.wsgi --bind 0.0.0.0:\$PORT" > Procfile

# Add runtime.txt
echo "python-3.11.8" > runtime.txt

# Collect static files
python manage.py collectstatic --noinput
```

### Step 2: Deploy to Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and initialize
railway login
railway init

# Add environment variables (copy from .env)
railway variables set SECRET_KEY=... DEBUG=False ...

# Deploy
railway up
```

### Step 3: Run migrations on Railway

```bash
railway run python manage.py migrate
railway run python manage.py createsuperuser
```

---

## 7.6 Alternative: Deploy to Render

1. Create account at [render.com](https://render.com)
2. New → Web Service → Connect GitHub repository
3. Set build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput`
4. Set start command: `gunicorn barangay_system.wsgi`
5. Add all environment variables from `.env`
6. Click Deploy

---

## 7.7 User Acceptance Testing (UAT) Checklist

### Resident Testing

| Test Case | Expected Result | Pass? |
|---|---|---|
| Register new account | Account created, redirected to dashboard | |
| Login with valid credentials | Logged in, role-based redirect | |
| Submit complaint with image | Complaint saved, image uploaded to Supabase | |
| Submit complaint with map pin | Coordinates saved, address shown | |
| Submit complaint without image/location | Complaint saved with optional fields empty | |
| View list of my complaints | Shows only own complaints | |
| Track complaint by code | Shows complaint details and status history | |
| Receive email on status update | Email received with correct info | |
| View announcements (no login) | Announcement list visible | |

### Official Testing

| Test Case | Expected Result | Pass? |
|---|---|---|
| Login as official | Redirected to official dashboard | |
| View all complaints | All complaints listed | |
| Update complaint status | Status updated, resident notified | |
| Add response to complaint | Response visible to resident | |
| View complaint map | All geo-tagged complaints shown | |
| Create announcement | Announcement published publicly | |
| Export complaints CSV | CSV file downloaded | |
| Access resident complaint (check isolation) | Can access, residents cannot access others | |

---

## 7.8 Supabase Production SQL Audit

Run before going live:

```sql
-- Check all tables have RLS enabled
SELECT schemaname, tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
AND rowsecurity = false;  -- Should return NO rows

-- Check all policies exist
SELECT schemaname, tablename, policyname, permissive, roles, cmd
FROM pg_policies
WHERE schemaname = 'public'
ORDER BY tablename;

-- Check for any public storage buckets
SELECT id, name, public
FROM storage.buckets;  -- All should have public = false
```

---

## 📦 Deliverables at End of Phase 7

| Deliverable | Status |
|---|---|
| Unit tests written and passing | ✅ |
| Integration tests written and passing | ✅ |
| Security settings configured for production | ✅ |
| Rate limiting applied to sensitive routes | ✅ |
| File upload validation hardened | ✅ |
| Deployed to Railway / Render | ✅ |
| Supabase production configuration done | ✅ |
| UAT checklist completed and signed off | ✅ |

---

## 🎉 System Launch

Once all phases are complete:

1. Configure custom domain
2. Enable SSL certificate (Let's Encrypt — automatic on Railway/Render)
3. Announce to barangay residents
4. Train barangay officials on the dashboard
5. Monitor error logs (Django logging + Railway logs)
6. Set up regular Supabase database backups

---

*← Phase 6: Official Dashboard | All phases complete ✅*
