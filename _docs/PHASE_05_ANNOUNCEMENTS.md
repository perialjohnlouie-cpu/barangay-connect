# Phase 5 — Announcements & Transparency Module

> **Duration:** Week 6
> **Goal:** Allow barangay officials to publish announcements, public notices, and documents. Residents can view these without logging in.

---

## ✅ Phase 5 Checklist

- [ ] Announcement model (title, body, type, attachments)
- [ ] Official: create / edit / delete announcements
- [ ] Public announcement listing (no login)
- [ ] Announcement detail page
- [ ] Category/type filtering (news, events, notices, ordinances)
- [ ] File attachment support (PDF, DOCX) via Supabase Storage
- [ ] Featured/pinned announcements
- [ ] Transparency board (public information)
- [ ] Pagination for announcement list

---

## 5.1 Announcement Model

```python
# announcements/models.py

from django.db import models
from django.conf import settings

class AnnouncementCategory(models.Model):
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#2196F3')  # Hex color
    icon = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Announcement Categories"

class Announcement(models.Model):
    TYPE_CHOICES = [
        ('news', 'News'),
        ('event', 'Event'),
        ('notice', 'Public Notice'),
        ('ordinance', 'Ordinance'),
        ('project', 'Barangay Project'),
        ('health', 'Health & Safety'),
    ]

    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    category = models.ForeignKey(
        AnnouncementCategory,
        on_delete=models.SET_NULL,
        null=True, blank=True
    )
    announcement_type = models.CharField(
        max_length=20, choices=TYPE_CHOICES, default='news'
    )
    content = models.TextField()
    summary = models.CharField(max_length=300, blank=True)

    # Cover image
    cover_image = models.ImageField(
        upload_to='announcements/', blank=True, null=True
    )
    cover_image_url = models.URLField(blank=True)

    # Attached document (PDF, etc.)
    attachment = models.FileField(
        upload_to='announcements/docs/', blank=True, null=True
    )
    attachment_url = models.URLField(blank=True)
    attachment_name = models.CharField(max_length=255, blank=True)

    # Event-specific fields
    event_date = models.DateField(null=True, blank=True)
    event_location = models.CharField(max_length=255, blank=True)

    # Display options
    is_published = models.BooleanField(default=False)
    is_pinned = models.BooleanField(default=False)  # Featured on top
    is_urgent = models.BooleanField(default=False)

    # Meta
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    view_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-is_pinned', '-published_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            import uuid
            self.slug = slugify(self.title) + '-' + str(uuid.uuid4())[:6]
        if self.is_published and not self.published_at:
            from django.utils import timezone
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
```

---

## 5.2 Announcement Form (Official)

```python
# announcements/forms.py

from django import forms
from .models import Announcement

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = [
            'title', 'announcement_type', 'category', 'summary',
            'content', 'cover_image', 'attachment', 'attachment_name',
            'event_date', 'event_location',
            'is_published', 'is_pinned', 'is_urgent'
        ]
        widgets = {
            'content': forms.Textarea(attrs={'rows': 10, 'id': 'richEditor'}),
            'summary': forms.Textarea(attrs={'rows': 2}),
            'event_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_cover_image(self):
        image = self.cleaned_data.get('cover_image')
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Cover image must be under 5MB.')
        return image

    def clean_attachment(self):
        file = self.cleaned_data.get('attachment')
        if file:
            allowed = ['application/pdf', 'application/msword',
                       'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
            if file.content_type not in allowed:
                raise forms.ValidationError('Only PDF and Word documents are allowed.')
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('Attachment must be under 10MB.')
        return file
```

---

## 5.3 Announcement Views

```python
# announcements/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Announcement
from .forms import AnnouncementForm
from accounts.decorators import official_required
from complaints.supabase_storage import upload_image_to_supabase

# --- PUBLIC VIEWS ---

def announcement_list(request):
    """Public listing — no login required."""
    ann_type = request.GET.get('type', '')
    announcements = Announcement.objects.filter(is_published=True)
    if ann_type:
        announcements = announcements.filter(announcement_type=ann_type)

    paginator = Paginator(announcements, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'announcements/list.html', {
        'page_obj': page_obj,
        'active_type': ann_type,
        'type_choices': Announcement.TYPE_CHOICES,
    })

def announcement_detail(request, slug):
    """Public detail view."""
    ann = get_object_or_404(Announcement, slug=slug, is_published=True)
    # Increment view count
    Announcement.objects.filter(pk=ann.pk).update(view_count=ann.view_count + 1)
    return render(request, 'announcements/detail.html', {'announcement': ann})

# --- OFFICIAL VIEWS ---

@official_required
def create_announcement(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.posted_by = request.user

            # Upload cover image to Supabase
            if 'cover_image' in request.FILES:
                ann.cover_image_url = upload_image_to_supabase(
                    request.FILES['cover_image'], folder='announcements'
                )

            ann.save()
            messages.success(request, 'Announcement published!')
            return redirect('announcement_detail', slug=ann.slug)
    else:
        form = AnnouncementForm()
    return render(request, 'announcements/form.html', {
        'form': form, 'action': 'Create'
    })

@official_required
def edit_announcement(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES, instance=ann)
        if form.is_valid():
            form.save()
            messages.success(request, 'Announcement updated!')
            return redirect('announcement_detail', slug=ann.slug)
    else:
        form = AnnouncementForm(instance=ann)
    return render(request, 'announcements/form.html', {
        'form': form, 'action': 'Edit', 'announcement': ann
    })

@official_required
def delete_announcement(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        ann.delete()
        messages.success(request, 'Announcement deleted.')
        return redirect('announcement_list')
    return render(request, 'announcements/confirm_delete.html', {'ann': ann})
```

---

## 5.4 Transparency Board View

```python
# announcements/views.py (additional)

def transparency_board(request):
    """
    Public-facing transparency page showing:
    - Official ordinances
    - Barangay projects
    - Public notices
    - Budget information (static or uploaded)
    """
    ordinances = Announcement.objects.filter(
        is_published=True, announcement_type='ordinance'
    )[:5]
    projects = Announcement.objects.filter(
        is_published=True, announcement_type='project'
    )[:5]
    notices = Announcement.objects.filter(
        is_published=True, announcement_type='notice'
    )[:5]

    return render(request, 'announcements/transparency.html', {
        'ordinances': ordinances,
        'projects': projects,
        'notices': notices,
    })
```

---

## 5.5 Announcement List Template

```html
<!-- templates/announcements/list.html -->
{% extends 'base.html' %}
{% block title %}Announcements — Barangay System{% endblock %}

{% block content %}
<div class="announcements-container">
    <div class="page-header">
        <h2>📢 Barangay Announcements</h2>

        <!-- Type Filter -->
        <div class="filter-tabs">
            <a href="?" class="tab {% if not active_type %}active{% endif %}">All</a>
            {% for value, label in type_choices %}
            <a href="?type={{ value }}"
               class="tab {% if active_type == value %}active{% endif %}">
                {{ label }}
            </a>
            {% endfor %}
        </div>
    </div>

    <!-- Pinned / Urgent Announcements -->
    {% for ann in page_obj %}
        {% if ann.is_pinned or ann.is_urgent %}
        <div class="announcement-card {% if ann.is_urgent %}urgent{% endif %}">
            {% if ann.is_urgent %}
            <span class="urgent-badge">🚨 URGENT</span>
            {% elif ann.is_pinned %}
            <span class="pinned-badge">📌 PINNED</span>
            {% endif %}

            {% if ann.cover_image_url %}
            <img src="{{ ann.cover_image_url }}" alt="" class="card-cover">
            {% endif %}

            <div class="card-body">
                <span class="type-tag type-{{ ann.announcement_type }}">
                    {{ ann.get_announcement_type_display }}
                </span>
                <h3><a href="{% url 'announcement_detail' ann.slug %}">{{ ann.title }}</a></h3>
                <p>{{ ann.summary|default:ann.content|truncatewords:30 }}</p>
                <div class="card-meta">
                    <span>📅 {{ ann.published_at|date:"M d, Y" }}</span>
                    <span>👁 {{ ann.view_count }} views</span>
                </div>
            </div>
        </div>
        {% endif %}
    {% endfor %}

    <!-- Regular Announcements -->
    <div class="announcements-grid">
        {% for ann in page_obj %}
        {% if not ann.is_pinned and not ann.is_urgent %}
        <div class="announcement-card">
            <div class="card-body">
                <span class="type-tag type-{{ ann.announcement_type }}">
                    {{ ann.get_announcement_type_display }}
                </span>
                <h3><a href="{% url 'announcement_detail' ann.slug %}">{{ ann.title }}</a></h3>
                <p>{{ ann.summary|default:ann.content|truncatewords:20 }}</p>
                <div class="card-meta">
                    <span>📅 {{ ann.published_at|date:"M d, Y" }}</span>
                </div>
            </div>
        </div>
        {% endif %}
        {% endfor %}
    </div>

    <!-- Pagination -->
    <div class="pagination">
        {% if page_obj.has_previous %}
        <a href="?page={{ page_obj.previous_page_number }}&type={{ active_type }}">← Previous</a>
        {% endif %}
        <span>Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>
        {% if page_obj.has_next %}
        <a href="?page={{ page_obj.next_page_number }}&type={{ active_type }}">Next →</a>
        {% endif %}
    </div>
</div>
{% endblock %}
```

---

## 5.6 URL Configuration

```python
# announcements/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.announcement_list, name='announcement_list'),
    path('transparency/', views.transparency_board, name='transparency_board'),
    path('create/', views.create_announcement, name='create_announcement'),
    path('<slug:slug>/', views.announcement_detail, name='announcement_detail'),
    path('<int:pk>/edit/', views.edit_announcement, name='edit_announcement'),
    path('<int:pk>/delete/', views.delete_announcement, name='delete_announcement'),
]
```

---

## 5.7 Supabase SQL — Announcements RLS

```sql
-- Enable RLS
ALTER TABLE announcements_announcement ENABLE ROW LEVEL SECURITY;

-- Anyone can view published announcements
CREATE POLICY "Public can view published"
  ON announcements_announcement FOR SELECT
  USING (is_published = true);

-- Only officials can insert
CREATE POLICY "Officials can create announcements"
  ON announcements_announcement FOR INSERT
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM accounts_user
      WHERE id = current_setting('app.current_user_id')::int
      AND role IN ('official', 'admin')
    )
  );

-- Officials can update/delete their own announcements
CREATE POLICY "Officials manage announcements"
  ON announcements_announcement FOR UPDATE
  USING (
    EXISTS (
      SELECT 1 FROM accounts_user
      WHERE id = current_setting('app.current_user_id')::int
      AND role IN ('official', 'admin')
    )
  );
```

---

## 📦 Deliverables at End of Phase 5

| Deliverable | Status |
|---|---|
| Announcement model with all fields | ✅ |
| Public announcement listing (no login) | ✅ |
| Pinned and urgent announcement display | ✅ |
| Type/category filtering | ✅ |
| File attachment support (PDF) via Supabase | ✅ |
| Transparency board page | ✅ |
| Official create/edit/delete announcements | ✅ |
| Supabase RLS policies for announcements | ✅ |

---

*Next → Phase 6: Official Dashboard & Records Management*
