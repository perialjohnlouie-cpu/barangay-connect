# Phase 3 — Complaint Submission with Image & Location-Based Reporting

> **Duration:** Week 3–4
> **Goal:** Build the core complaint submission feature — no login required. Residents fill in their full name, describe the issue, optionally attach an image and pin a location on the map. A tracking code is generated for follow-up.

---

## ✅ Phase 3 Checklist

- [ ] Complaint model (submitter name stored directly — no User FK)
- [ ] Guest submission form (full name required, no account)
- [ ] Image upload to Supabase Storage
- [ ] Leaflet.js map for location selection + reverse geocoding
- [ ] Auto-generate unique tracking code on submit
- [ ] Show tracking code to resident immediately after submit
- [ ] Public complaint tracking page (enter code → see status)
- [ ] Resident cannot see other people's complaints
- [ ] Supabase RLS policies for complaints table
- [ ] File type and size validation

---

## 3.1 Complaint Model

```python
# complaints/models.py

from django.db import models
from django.conf import settings
import uuid

class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']


class Complaint(models.Model):
    STATUS_CHOICES = [
        ('pending',      'Pending'),
        ('under_review', 'Under Review'),
        ('in_progress',  'In Progress'),
        ('resolved',     'Resolved'),
        ('rejected',     'Rejected'),
    ]

    PRIORITY_CHOICES = [
        ('low',    'Low'),
        ('medium', 'Medium'),
        ('high',   'High'),
        ('urgent', 'Urgent'),
    ]

    # --- Submitter info (no account required) ---
    submitter_name    = models.CharField(max_length=100)
    submitter_contact = models.CharField(
        max_length=100, blank=True,
        help_text='Phone number or email (optional but helps officials follow up)'
    )
    submitter_address = models.CharField(max_length=255, blank=True)

    # --- Complaint details ---
    category    = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True
    )
    title       = models.CharField(max_length=200)
    description = models.TextField()

    # --- Image (URL stored after uploading to Supabase Storage) ---
    image_url = models.URLField(blank=True)

    # --- Location ---
    latitude         = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    longitude        = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    location_address = models.TextField(blank=True)

    # --- Status & assignment ---
    status      = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending'
    )
    priority    = models.CharField(
        max_length=10, choices=PRIORITY_CHOICES, default='medium'
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='assigned_complaints'
    )

    # --- Tracking ---
    tracking_code = models.CharField(max_length=8, unique=True, blank=True)

    # --- Timestamps ---
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)
    resolved_at  = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.tracking_code:
            # Generate a short unique 8-char uppercase code
            self.tracking_code = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.tracking_code}] {self.title} — {self.submitter_name}"

    class Meta:
        ordering = ['-submitted_at']


class ComplaintResponse(models.Model):
    """Official response or comment visible to the resident."""
    complaint  = models.ForeignKey(
        Complaint, on_delete=models.CASCADE, related_name='responses'
    )
    official   = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    message    = models.TextField()
    is_public  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Response to [{self.complaint.tracking_code}]"
```

---

## 3.2 Supabase Storage Upload Helper

```python
# complaints/supabase_storage.py

import os
import uuid
from supabase import create_client

supabase = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_SERVICE_KEY')
)

BUCKET = os.getenv('SUPABASE_STORAGE_BUCKET', 'complaint-images')

def upload_image_to_supabase(image_file, folder='complaints') -> str:
    """
    Upload an image to Supabase Storage.
    Returns the public URL string.
    """
    ext      = image_file.name.rsplit('.', 1)[-1].lower()
    filename = f"{folder}/{uuid.uuid4().hex}.{ext}"
    content  = image_file.read()

    supabase.storage.from_(BUCKET).upload(
        path=filename,
        file=content,
        file_options={"content-type": f"image/{ext}"}
    )

    return supabase.storage.from_(BUCKET).get_public_url(filename)


def delete_image_from_supabase(image_url: str):
    """Delete an image by its public URL."""
    path = image_url.split(f"{BUCKET}/")[-1]
    supabase.storage.from_(BUCKET).remove([path])
```

---

## 3.3 Complaint Submission Form

```python
# complaints/forms.py

from django import forms
from .models import Complaint, Category

ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_IMAGE_SIZE      = 5 * 1024 * 1024  # 5 MB

class ComplaintForm(forms.ModelForm):
    # Visible fields
    submitter_name    = forms.CharField(
        max_length=100,
        label='Your full name',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Juan dela Cruz'})
    )
    submitter_contact = forms.CharField(
        max_length=100, required=False,
        label='Phone number or email (optional)',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 09171234567'})
    )
    image = forms.ImageField(required=False, label='Attach photo (optional)')

    # Hidden — filled by JavaScript from the map
    latitude         = forms.DecimalField(widget=forms.HiddenInput(), required=False)
    longitude        = forms.DecimalField(widget=forms.HiddenInput(), required=False)
    location_address = forms.CharField(widget=forms.HiddenInput(), required=False)

    class Meta:
        model  = Complaint
        fields = [
            'submitter_name', 'submitter_contact',
            'category', 'title', 'description',
            'image', 'latitude', 'longitude', 'location_address',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Describe the issue in detail...'}),
            'title': forms.TextInput(attrs={'placeholder': 'Brief title of your complaint'}),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise forms.ValidationError(
                    'Only JPEG, PNG, and WebP images are accepted.'
                )
            if image.size > MAX_IMAGE_SIZE:
                raise forms.ValidationError(
                    'Image must be smaller than 5MB.'
                )
        return image
```

---

## 3.4 Views

```python
# complaints/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Complaint
from .forms import ComplaintForm
from .supabase_storage import upload_image_to_supabase


def submit_complaint(request):
    """
    Public view — no login required.
    Any resident can submit a complaint using their full name.
    """
    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)
        if form.is_valid():
            complaint = form.save(commit=False)

            # Upload image to Supabase Storage if provided
            if 'image' in request.FILES:
                complaint.image_url = upload_image_to_supabase(
                    request.FILES['image']
                )

            complaint.save()

            # Show the tracking code immediately
            messages.success(
                request,
                f'Complaint submitted! Your tracking code is: '
                f'{complaint.tracking_code} — please save this.'
            )
            return redirect('complaint_success', code=complaint.tracking_code)
    else:
        form = ComplaintForm()

    return render(request, 'complaints/submit.html', {'form': form})


def complaint_success(request, code):
    """
    Page shown after successful submission.
    Displays the tracking code prominently so residents save it.
    """
    try:
        complaint = Complaint.objects.get(tracking_code=code)
    except Complaint.DoesNotExist:
        return redirect('submit_complaint')

    return render(request, 'complaints/success.html', {'complaint': complaint})


def track_complaint(request):
    """
    Public tracking page — no login required.
    Resident enters their tracking code to see status and responses.
    """
    complaint      = None
    status_history = []

    if request.method == 'POST':
        code = request.POST.get('tracking_code', '').strip().upper()
        try:
            complaint      = Complaint.objects.get(tracking_code=code)
            status_history = complaint.status_history.all()
        except Complaint.DoesNotExist:
            messages.error(request, f'No complaint found with code "{code}". Please check and try again.')

    return render(request, 'complaints/track.html', {
        'complaint':      complaint,
        'status_history': status_history,
    })
```

---

## 3.5 URL Configuration

```python
# complaints/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('submit/',              views.submit_complaint,  name='submit_complaint'),
    path('success/<str:code>/',  views.complaint_success, name='complaint_success'),
    path('track/',               views.track_complaint,   name='track_complaint'),
]
```

---

## 3.6 Complaint Submission Template

```html
<!-- templates/complaints/submit.html -->
{% extends 'base.html' %}
{% block title %}Submit a Complaint{% endblock %}

{% block extra_css %}
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
    #map { height: 340px; border-radius: 8px; border: 1px solid #ddd; margin-top: 8px; }
    .location-info { margin-top: 6px; font-size: 0.88em; color: #555; }
    #image-preview { display:none; margin-top:10px; }
    #image-preview img { max-width: 280px; border-radius: 8px; }
</style>
{% endblock %}

{% block content %}
<div class="form-page">
    <h2>Submit a Complaint</h2>
    <p>No account needed. Fill in your name and describe the issue.</p>

    <form method="POST" enctype="multipart/form-data" novalidate>
        {% csrf_token %}

        {% if form.errors %}
        <div class="alert alert-danger">Please fix the errors below.</div>
        {% endif %}

        <div class="form-group">
            <label>Full name <span class="required">*</span></label>
            {{ form.submitter_name }}
            {% if form.submitter_name.errors %}
            <span class="field-error">{{ form.submitter_name.errors.0 }}</span>
            {% endif %}
        </div>

        <div class="form-group">
            <label>Phone or email (optional)</label>
            {{ form.submitter_contact }}
            <small>Helps officials contact you if needed.</small>
        </div>

        <div class="form-group">
            <label>Category</label>
            {{ form.category }}
        </div>

        <div class="form-group">
            <label>Title <span class="required">*</span></label>
            {{ form.title }}
        </div>

        <div class="form-group">
            <label>Description <span class="required">*</span></label>
            {{ form.description }}
        </div>

        <!-- Image upload -->
        <div class="form-group">
            <label>Attach a photo (optional)</label>
            <input type="file" name="image" accept="image/*" id="imageInput" class="form-control">
            <small>Max 5MB · JPEG, PNG, or WebP only.</small>
            <div id="image-preview">
                <img id="preview-img" src="" alt="Preview">
            </div>
            {% if form.image.errors %}
            <span class="field-error">{{ form.image.errors.0 }}</span>
            {% endif %}
        </div>

        <!-- Map location picker -->
        <div class="form-group">
            <label>Pin location on map (optional)</label>
            <div id="map"></div>
            <p class="location-info" id="location-info">
                Click anywhere on the map to mark the exact location of the issue.
            </p>
        </div>

        <!-- Hidden location fields -->
        {{ form.latitude }}
        {{ form.longitude }}
        {{ form.location_address }}

        <button type="submit" class="btn btn-primary">Submit Complaint</button>
    </form>
</div>
{% endblock %}

{% block extra_js %}
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
// Image preview
document.getElementById('imageInput').addEventListener('change', function(e) {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = ev => {
        document.getElementById('preview-img').src = ev.target.result;
        document.getElementById('image-preview').style.display = 'block';
    };
    reader.readAsDataURL(file);
});

// Leaflet map
const map = L.map('map').setView([14.5995, 120.9842], 15);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors'
}).addTo(map);

let marker = null;

// Try to center on user's location
if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(pos => {
        map.setView([pos.coords.latitude, pos.coords.longitude], 17);
    });
}

map.on('click', async function(e) {
    const { lat, lng } = e.latlng;

    if (marker) map.removeLayer(marker);
    marker = L.marker([lat, lng]).addTo(map);

    document.querySelector('[name="latitude"]').value  = lat.toFixed(6);
    document.querySelector('[name="longitude"]').value = lng.toFixed(6);

    // Reverse geocode using Nominatim
    try {
        const res  = await fetch(
            `https://nominatim.openstreetmap.org/reverse?lat=${lat}&lon=${lng}&format=json`
        );
        const data = await res.json();
        const addr = data.display_name || `${lat.toFixed(5)}, ${lng.toFixed(5)}`;
        document.querySelector('[name="location_address"]').value = addr;
        document.getElementById('location-info').textContent = `Pinned: ${addr}`;
    } catch {
        document.getElementById('location-info').textContent =
            `Pinned: ${lat.toFixed(5)}, ${lng.toFixed(5)}`;
    }
});
</script>
{% endblock %}
```

---

## 3.7 Success Page Template

```html
<!-- templates/complaints/success.html -->
{% extends 'base.html' %}
{% block title %}Complaint Submitted{% endblock %}

{% block content %}
<div class="success-page">
    <div class="success-icon">✅</div>
    <h2>Complaint Submitted!</h2>
    <p>Thank you, <strong>{{ complaint.submitter_name }}</strong>.</p>

    <div class="tracking-box">
        <p>Your tracking code is:</p>
        <div class="tracking-code">{{ complaint.tracking_code }}</div>
        <p class="tracking-note">
            Save this code. You will need it to check the status of your complaint.
        </p>
    </div>

    <div class="next-steps">
        <a href="{% url 'track_complaint' %}" class="btn btn-primary">
            Track this complaint
        </a>
        <a href="{% url 'submit_complaint' %}" class="btn btn-outline">
            Submit another complaint
        </a>
    </div>
</div>
{% endblock %}
```

---

## 3.8 Tracking Page Template

```html
<!-- templates/complaints/track.html -->
{% extends 'base.html' %}
{% block title %}Track Complaint{% endblock %}

{% block extra_css %}
<style>
.timeline { padding-left: 24px; border-left: 2px solid var(--border); }
.timeline-item { margin-bottom: 20px; position: relative; }
.timeline-dot {
    width: 12px; height: 12px; border-radius: 50%;
    background: #4CAF50; position: absolute;
    left: -31px; top: 4px; border: 2px solid white;
}
.badge {
    display: inline-block; padding: 3px 10px;
    border-radius: 20px; font-size: 0.82em; font-weight: 600;
}
.badge-pending      { background:#FFF3CD; color:#856404; }
.badge-under_review { background:#D1ECF1; color:#0C5460; }
.badge-in_progress  { background:#CCE5FF; color:#004085; }
.badge-resolved     { background:#D4EDDA; color:#155724; }
.badge-rejected     { background:#F8D7DA; color:#721C24; }
</style>
{% endblock %}

{% block content %}
<div class="track-page">
    <h2>Track Your Complaint</h2>

    <form method="POST" class="track-form">
        {% csrf_token %}
        <input type="text" name="tracking_code"
               placeholder="Enter your tracking code (e.g. AB12CD34)"
               class="form-control" style="text-transform:uppercase;"
               {% if complaint %}value="{{ complaint.tracking_code }}"{% endif %}
               required>
        <button type="submit" class="btn btn-primary">Track</button>
    </form>

    {% if complaint %}
    <div class="complaint-result">

        <div class="result-header">
            <h3>{{ complaint.title }}</h3>
            <span class="badge badge-{{ complaint.status }}">
                {{ complaint.get_status_display }}
            </span>
        </div>

        <div class="result-meta">
            <p><strong>Submitted by:</strong> {{ complaint.submitter_name }}</p>
            <p><strong>Category:</strong> {{ complaint.category|default:"—" }}</p>
            <p><strong>Submitted:</strong> {{ complaint.submitted_at|date:"F d, Y g:i A" }}</p>
            {% if complaint.location_address %}
            <p><strong>Location:</strong> {{ complaint.location_address }}</p>
            {% endif %}
        </div>

        <div class="result-description">
            <strong>Description:</strong>
            <p>{{ complaint.description }}</p>
        </div>

        {% if complaint.image_url %}
        <div class="result-image">
            <img src="{{ complaint.image_url }}" alt="Complaint photo"
                 style="max-width:100%; border-radius:8px;">
        </div>
        {% endif %}

        <!-- Status timeline -->
        <h4>Status History</h4>
        <div class="timeline">
            <div class="timeline-item">
                <div class="timeline-dot"></div>
                <strong>{{ complaint.get_status_display }}</strong>
                <span style="color:#888; font-size:.85em; margin-left:8px;">
                    {{ complaint.updated_at|date:"M d, Y H:i" }}
                </span>
                <p>Current status</p>
            </div>
            {% for h in status_history %}
            <div class="timeline-item">
                <div class="timeline-dot" style="background:#aaa;"></div>
                <strong>{{ h.new_status|title }}</strong>
                <span style="color:#888; font-size:.85em; margin-left:8px;">
                    {{ h.changed_at|date:"M d, Y H:i" }}
                </span>
                {% if h.notes %}<p>{{ h.notes }}</p>{% endif %}
            </div>
            {% endfor %}
            <div class="timeline-item">
                <div class="timeline-dot" style="background:#ccc;"></div>
                <strong>Submitted</strong>
                <span style="color:#888; font-size:.85em; margin-left:8px;">
                    {{ complaint.submitted_at|date:"M d, Y H:i" }}
                </span>
            </div>
        </div>

        <!-- Official responses -->
        {% with responses=complaint.responses.filter(is_public=True) %}
        {% if complaint.responses.count %}
        <h4>Official Response</h4>
        {% for r in complaint.responses.all %}
        {% if r.is_public %}
        <div class="official-response">
            <strong>Barangay Official</strong>
            <span style="color:#888; font-size:.85em; margin-left:8px;">
                {{ r.created_at|date:"M d, Y" }}
            </span>
            <p>{{ r.message }}</p>
        </div>
        {% endif %}
        {% endfor %}
        {% endif %}
        {% endwith %}

    </div>
    {% endif %}
</div>
{% endblock %}
```

---

## 3.9 Supabase SQL — Complaints Table RLS

```sql
-- Enable RLS
ALTER TABLE complaints_complaint ENABLE ROW LEVEL SECURITY;

-- Anyone can INSERT a complaint (public submission)
CREATE POLICY "Public can submit complaints"
  ON complaints_complaint FOR INSERT
  WITH CHECK (true);

-- Only officials can SELECT all complaints
CREATE POLICY "Officials can view all complaints"
  ON complaints_complaint FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM accounts_user
      WHERE id = current_setting('app.current_user_id')::int
    )
  );

-- Only officials can UPDATE complaints (change status, assign, etc.)
CREATE POLICY "Officials can update complaints"
  ON complaints_complaint FOR UPDATE
  USING (
    EXISTS (
      SELECT 1 FROM accounts_user
      WHERE id = current_setting('app.current_user_id')::int
    )
  );

-- Storage bucket policy for public complaint images
-- (Allow upload from anyone, read by officials)
CREATE POLICY "Anyone can upload complaint images"
  ON storage.objects FOR INSERT
  WITH CHECK (bucket_id = 'complaint-images');

CREATE POLICY "Officials can view complaint images"
  ON storage.objects FOR SELECT
  USING (
    bucket_id = 'complaint-images'
    AND EXISTS (
      SELECT 1 FROM accounts_user
      WHERE id = current_setting('app.current_user_id')::int
    )
  );
```

---

## 3.10 Django Admin for Complaints

```python
# complaints/admin.py

from django.contrib import admin
from django.utils.html import format_html
from .models import Complaint, Category, ComplaintResponse

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display  = [
        'tracking_code', 'submitter_name', 'title',
        'category', 'status_badge', 'submitted_at'
    ]
    list_filter   = ['status', 'priority', 'category']
    search_fields = ['tracking_code', 'submitter_name', 'title']
    readonly_fields = ['tracking_code', 'submitted_at', 'updated_at', 'image_url']

    def status_badge(self, obj):
        colors = {
            'pending':      '#FFC107',
            'under_review': '#17A2B8',
            'in_progress':  '#007BFF',
            'resolved':     '#28A745',
            'rejected':     '#DC3545',
        }
        c = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;'
            'border-radius:10px;font-size:11px;">{}</span>',
            c, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

admin.site.register(Category)
admin.site.register(ComplaintResponse)
```

---

## 📦 Deliverables at End of Phase 3

| Deliverable | Status |
|---|---|
| Complaint model — submitter name stored directly | ✅ |
| No login required to submit | ✅ |
| Image upload to Supabase Storage | ✅ |
| Leaflet.js map + reverse geocoding | ✅ |
| Unique 8-char tracking code auto-generated | ✅ |
| Success page showing tracking code prominently | ✅ |
| Public tracking page (code → status + timeline) | ✅ |
| Supabase RLS: public insert, official-only select | ✅ |

---

*Next → Phase 4: Status Tracking & Notification System*
