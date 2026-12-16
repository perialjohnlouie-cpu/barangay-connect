# Phase 6 — Official Dashboard & Records Management

> **Duration:** Week 7
> **Goal:** Build the barangay official's centralized dashboard for managing complaints, viewing analytics, and maintaining records.

---

## ✅ Phase 6 Checklist

- [ ] Official dashboard with summary statistics
- [ ] Complaint management table (filter, sort, search)
- [ ] Complaint map view (all complaints on a map)
- [ ] Assign complaints to officials
- [ ] Resident management list
- [ ] Analytics charts (complaints by category, status, date)
- [ ] Export complaints to CSV
- [ ] Barangay records module (documents)
- [ ] Admin panel customization

---

## 6.1 Official Dashboard View

```python
# reports/views.py

from django.shortcuts import render
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from complaints.models import Complaint
from announcements.models import Announcement
from accounts.models import User
from accounts.decorators import official_required

@official_required
def official_dashboard(request):
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)

    # Complaint stats
    all_complaints = Complaint.objects.all()
    stats = {
        'total': all_complaints.count(),
        'pending': all_complaints.filter(status='pending').count(),
        'in_progress': all_complaints.filter(status='in_progress').count(),
        'resolved': all_complaints.filter(status='resolved').count(),
        'this_month': all_complaints.filter(
            submitted_at__date__gte=thirty_days_ago
        ).count(),
    }

    # Recent complaints (latest 10)
    recent_complaints = all_complaints.order_by('-submitted_at')[:10]

    # Complaints by category
    by_category = (
        all_complaints.values('category__name')
        .annotate(count=Count('id'))
        .order_by('-count')[:6]
    )

    # Complaints by status
    by_status = (
        all_complaints.values('status')
        .annotate(count=Count('id'))
    )

    # Resident count
    resident_count = User.objects.filter(role='resident').count()

    # Recent announcements
    recent_announcements = (
        Announcement.objects.filter(is_published=True)
        .order_by('-published_at')[:5]
    )

    context = {
        'stats': stats,
        'recent_complaints': recent_complaints,
        'by_category': list(by_category),
        'by_status': list(by_status),
        'resident_count': resident_count,
        'recent_announcements': recent_announcements,
    }
    return render(request, 'reports/dashboard.html', context)
```

---

## 6.2 Complaint Management View (Officials)

```python
# complaints/views.py (official views)

from accounts.decorators import official_required
from django.db.models import Q

@official_required
def official_complaints_list(request):
    """All complaints with search and filter."""
    complaints = Complaint.objects.select_related('resident', 'category')

    # Search
    search = request.GET.get('search', '')
    if search:
        complaints = complaints.filter(
            Q(title__icontains=search) |
            Q(tracking_code__icontains=search) |
            Q(resident__first_name__icontains=search) |
            Q(resident__last_name__icontains=search)
        )

    # Filter by status
    status = request.GET.get('status', '')
    if status:
        complaints = complaints.filter(status=status)

    # Filter by category
    category = request.GET.get('category', '')
    if category:
        complaints = complaints.filter(category__id=category)

    # Sort
    sort = request.GET.get('sort', '-submitted_at')
    complaints = complaints.order_by(sort)

    # Paginate
    from django.core.paginator import Paginator
    paginator = Paginator(complaints, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    from complaints.models import Category
    return render(request, 'complaints/official_list.html', {
        'page_obj': page_obj,
        'status_choices': Complaint.STATUS_CHOICES,
        'categories': Category.objects.all(),
        'search': search,
        'active_status': status,
    })

@official_required
def official_complaint_detail(request, pk):
    """Full complaint detail for officials with response form."""
    from .models import ComplaintResponse
    complaint = get_object_or_404(Complaint, pk=pk)
    responses = complaint.responses.all()
    history = complaint.status_history.all()

    return render(request, 'complaints/official_detail.html', {
        'complaint': complaint,
        'responses': responses,
        'history': history,
        'status_choices': Complaint.STATUS_CHOICES,
    })
```

---

## 6.3 Map View for All Complaints

```python
# complaints/views.py

import json
from django.http import JsonResponse

@official_required
def complaints_map_view(request):
    """Map showing all geo-tagged complaints."""
    return render(request, 'complaints/map.html')

@official_required
def complaints_geojson(request):
    """API endpoint: return complaints as GeoJSON."""
    complaints = Complaint.objects.exclude(
        latitude=None, longitude=None
    ).select_related('category', 'resident')

    features = []
    for c in complaints:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [float(c.longitude), float(c.latitude)]
            },
            "properties": {
                "id": c.pk,
                "title": c.title,
                "status": c.status,
                "category": str(c.category) if c.category else "Uncategorized",
                "submitted": c.submitted_at.strftime("%Y-%m-%d"),
                "tracking_code": c.tracking_code,
                "url": f"/complaints/official/{c.pk}/",
            }
        })

    return JsonResponse({"type": "FeatureCollection", "features": features})
```

Map template:

```html
<!-- templates/complaints/map.html -->
{% extends 'base.html' %}
{% block title %}Complaint Map{% endblock %}

{% block extra_css %}
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<style>
    #map { height: calc(100vh - 150px); }
</style>
{% endblock %}

{% block content %}
<h2>📍 Complaint Location Map</h2>
<div id="map"></div>
{% endblock %}

{% block extra_js %}
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const map = L.map('map').setView([14.5995, 120.9842], 14);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);

const statusColors = {
    pending: '#FFC107',
    under_review: '#17A2B8',
    in_progress: '#007BFF',
    resolved: '#28A745',
    rejected: '#DC3545',
};

fetch('/complaints/geojson/')
    .then(r => r.json())
    .then(data => {
        data.features.forEach(f => {
            const [lng, lat] = f.geometry.coordinates;
            const p = f.properties;
            const color = statusColors[p.status] || '#999';

            const marker = L.circleMarker([lat, lng], {
                radius: 10,
                fillColor: color,
                color: '#fff',
                weight: 2,
                fillOpacity: 0.85
            }).addTo(map);

            marker.bindPopup(`
                <strong>${p.title}</strong><br>
                Category: ${p.category}<br>
                Status: <b style="color:${color}">${p.status}</b><br>
                Submitted: ${p.submitted}<br>
                <a href="${p.url}">View Details →</a>
            `);
        });
    });
</script>
{% endblock %}
```

---

## 6.4 Export to CSV

```python
# reports/views.py

import csv
from django.http import HttpResponse
from accounts.decorators import official_required
from complaints.models import Complaint

@official_required
def export_complaints_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="complaints.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Tracking Code', 'Title', 'Category', 'Status',
        'Priority', 'Resident', 'Email', 'Phone',
        'Latitude', 'Longitude', 'Location Address',
        'Submitted At', 'Resolved At'
    ])

    for c in Complaint.objects.select_related('resident', 'category').all():
        writer.writerow([
            c.tracking_code,
            c.title,
            c.category.name if c.category else '',
            c.get_status_display(),
            c.get_priority_display(),
            c.resident.get_full_name(),
            c.resident.email,
            c.resident.phone_number,
            c.latitude or '',
            c.longitude or '',
            c.location_address,
            c.submitted_at.strftime('%Y-%m-%d %H:%M'),
            c.resolved_at.strftime('%Y-%m-%d %H:%M') if c.resolved_at else '',
        ])

    return response
```

---

## 6.5 Barangay Records Model

```python
# reports/models.py

from django.db import models
from django.conf import settings

class BarangayRecord(models.Model):
    RECORD_TYPE_CHOICES = [
        ('budget', 'Budget Report'),
        ('minutes', 'Meeting Minutes'),
        ('resolution', 'Resolution'),
        ('ordinance', 'Ordinance'),
        ('program', 'Barangay Program'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=255)
    record_type = models.CharField(
        max_length=20, choices=RECORD_TYPE_CHOICES
    )
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='records/', blank=True, null=True)
    file_url = models.URLField(blank=True)  # Supabase URL
    is_public = models.BooleanField(default=False)  # Show on transparency page
    year = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-year', '-created_at']

    def __str__(self):
        return f"{self.title} ({self.year})"
```

---

## 6.6 Django Admin Customization

```python
# complaints/admin.py

from django.contrib import admin
from django.utils.html import format_html
from .models import Complaint, Category, ComplaintResponse, StatusHistory

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = [
        'tracking_code', 'title', 'resident', 'category',
        'status_badge', 'priority', 'submitted_at'
    ]
    list_filter = ['status', 'priority', 'category', 'submitted_at']
    search_fields = ['tracking_code', 'title', 'resident__username']
    readonly_fields = ['tracking_code', 'submitted_at', 'updated_at']
    ordering = ['-submitted_at']

    def status_badge(self, obj):
        colors = {
            'pending': '#FFC107',
            'under_review': '#17A2B8',
            'in_progress': '#007BFF',
            'resolved': '#28A745',
            'rejected': '#DC3545',
        }
        color = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;'
            'border-radius:12px;font-size:11px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

admin.site.register(Category)
admin.site.register(ComplaintResponse)
admin.site.register(StatusHistory)
```

---

## 6.7 Dashboard Template (Summary Cards)

```html
<!-- templates/reports/dashboard.html -->
{% extends 'base.html' %}
{% block title %}Official Dashboard{% endblock %}

{% block content %}
<div class="dashboard">
    <h2>🏛️ Barangay Dashboard</h2>

    <!-- Stats Cards -->
    <div class="stats-grid">
        <div class="stat-card total">
            <span class="stat-number">{{ stats.total }}</span>
            <span class="stat-label">Total Complaints</span>
        </div>
        <div class="stat-card pending">
            <span class="stat-number">{{ stats.pending }}</span>
            <span class="stat-label">Pending</span>
        </div>
        <div class="stat-card in-progress">
            <span class="stat-number">{{ stats.in_progress }}</span>
            <span class="stat-label">In Progress</span>
        </div>
        <div class="stat-card resolved">
            <span class="stat-number">{{ stats.resolved }}</span>
            <span class="stat-label">Resolved</span>
        </div>
        <div class="stat-card residents">
            <span class="stat-number">{{ resident_count }}</span>
            <span class="stat-label">Registered Residents</span>
        </div>
        <div class="stat-card monthly">
            <span class="stat-number">{{ stats.this_month }}</span>
            <span class="stat-label">This Month</span>
        </div>
    </div>

    <!-- Quick Actions -->
    <div class="quick-actions">
        <a href="{% url 'official_complaints_list' %}" class="action-btn">📋 Manage Complaints</a>
        <a href="{% url 'complaints_map' %}" class="action-btn">🗺️ View Map</a>
        <a href="{% url 'create_announcement' %}" class="action-btn">📢 New Announcement</a>
        <a href="{% url 'export_complaints_csv' %}" class="action-btn">📥 Export CSV</a>
    </div>

    <!-- Recent Complaints Table -->
    <h3>Recent Complaints</h3>
    <table class="data-table">
        <thead>
            <tr>
                <th>Code</th><th>Title</th><th>Resident</th>
                <th>Category</th><th>Status</th><th>Date</th>
            </tr>
        </thead>
        <tbody>
        {% for c in recent_complaints %}
            <tr>
                <td><code>{{ c.tracking_code }}</code></td>
                <td><a href="{% url 'official_complaint_detail' c.pk %}">{{ c.title|truncatechars:40 }}</a></td>
                <td>{{ c.resident.get_full_name }}</td>
                <td>{{ c.category|default:"—" }}</td>
                <td><span class="badge badge-{{ c.status }}">{{ c.get_status_display }}</span></td>
                <td>{{ c.submitted_at|date:"M d, Y" }}</td>
            </tr>
        {% endfor %}
        </tbody>
    </table>
</div>
{% endblock %}
```

---

## 📦 Deliverables at End of Phase 6

| Deliverable | Status |
|---|---|
| Official summary dashboard with stats | ✅ |
| Complaint management list (search/filter) | ✅ |
| Complaint map view (GeoJSON + Leaflet) | ✅ |
| Export complaints to CSV | ✅ |
| Barangay records model | ✅ |
| Django Admin customized for complaints | ✅ |

---

*Next → Phase 7: Testing, Security & Deployment*
