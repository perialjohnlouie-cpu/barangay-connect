# Phase 4 — Status Tracking & Notification System

> **Duration:** Week 5
> **Goal:** Allow residents to track the status of their complaints in real-time and receive email notifications when status changes.

---

## ✅ Phase 4 Checklist

- [ ] Status update view for officials
- [ ] Status history/audit trail model
- [ ] Public tracking page (no login required)
- [ ] Visual status timeline for residents
- [ ] Email notification on status change
- [ ] Official response/comment system
- [ ] Supabase Realtime (optional live updates)
- [ ] Status badge colors and icons

---

## 4.1 Status History Model

```python
# complaints/models.py (add to existing file)

class StatusHistory(models.Model):
    """Audit trail for complaint status changes."""
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='status_history'
    )
    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    notes = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-changed_at']
        verbose_name_plural = "Status Histories"

    def __str__(self):
        return (
            f"{self.complaint.tracking_code}: "
            f"{self.old_status} → {self.new_status}"
        )
```

---

## 4.2 Notification Service

```python
# complaints/notifications.py

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

STATUS_MESSAGES = {
    'pending': 'Your complaint has been received and is awaiting review.',
    'under_review': 'Your complaint is now being reviewed by barangay officials.',
    'in_progress': 'Action is being taken on your complaint.',
    'resolved': 'Your complaint has been resolved. Thank you for reporting.',
    'rejected': 'Your complaint could not be processed. Please see the official response.',
}

def send_status_notification(complaint, new_status: str):
    """Send an email notification to the resident when status changes."""
    resident = complaint.resident
    if not resident.email:
        return  # No email, skip

    subject = f"Barangay Update — Complaint #{complaint.tracking_code}"
    status_message = STATUS_MESSAGES.get(new_status, 'Your complaint status has been updated.')

    html_message = render_to_string('emails/status_update.html', {
        'resident_name': resident.get_full_name() or resident.username,
        'tracking_code': complaint.tracking_code,
        'complaint_title': complaint.title,
        'new_status': new_status.replace('_', ' ').title(),
        'status_message': status_message,
        'complaint_url': f"{settings.SITE_URL}/complaints/{complaint.pk}/",
    })

    send_mail(
        subject=subject,
        message=status_message,  # Plain text fallback
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[resident.email],
        html_message=html_message,
        fail_silently=True  # Don't crash if email fails
    )
```

Email settings in `settings.py`:

```python
# Email Configuration (use Gmail SMTP or any SMTP)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = 'Barangay System <noreply@barangay.gov.ph>'
SITE_URL = os.getenv('SITE_URL', 'http://localhost:8000')
```

---

## 4.3 Status Update View (Officials Only)

```python
# complaints/views.py (additions)

from .models import Complaint, StatusHistory
from .notifications import send_status_notification
from accounts.decorators import official_required
from django.utils import timezone

@official_required
def update_complaint_status(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        response_message = request.POST.get('response_message', '')

        # Save status history
        old_status = complaint.status
        if new_status != old_status:
            StatusHistory.objects.create(
                complaint=complaint,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user,
                notes=notes
            )

            complaint.status = new_status
            if new_status == 'resolved':
                complaint.resolved_at = timezone.now()
            complaint.save()

            # Add official response if provided
            if response_message:
                ComplaintResponse.objects.create(
                    complaint=complaint,
                    official=request.user,
                    message=response_message,
                    is_public=True
                )

            # Send email notification to resident
            send_status_notification(complaint, new_status)
            messages.success(request, 'Status updated and resident notified.')

        return redirect('official_complaint_detail', pk=pk)

    return render(request, 'complaints/update_status.html', {
        'complaint': complaint,
        'status_choices': Complaint.STATUS_CHOICES
    })
```

---

## 4.4 Public Tracking View (No Login Required)

```python
# complaints/views.py (update track_complaint)

def track_complaint(request):
    complaint = None
    status_history = []

    if request.method == 'POST':
        code = request.POST.get('tracking_code', '').strip().upper()
        try:
            complaint = Complaint.objects.get(tracking_code=code)
            status_history = complaint.status_history.all()
        except Complaint.DoesNotExist:
            messages.error(request, 'No complaint found with that tracking code.')

    return render(request, 'complaints/track.html', {
        'complaint': complaint,
        'status_history': status_history,
    })
```

---

## 4.5 Status Timeline Template

```html
<!-- templates/complaints/track.html -->
{% extends 'base.html' %}
{% block title %}Track Complaint{% endblock %}

{% block extra_css %}
<style>
.timeline { position: relative; padding-left: 30px; }
.timeline::before {
    content: ''; position: absolute; left: 10px;
    top: 0; bottom: 0; width: 2px; background: #e0e0e0;
}
.timeline-item { position: relative; margin-bottom: 24px; }
.timeline-dot {
    position: absolute; left: -26px; top: 4px;
    width: 14px; height: 14px; border-radius: 50%;
    background: #4CAF50; border: 2px solid white;
    box-shadow: 0 0 0 2px #4CAF50;
}
.status-badge {
    display: inline-block; padding: 4px 12px;
    border-radius: 20px; font-size: 0.85em; font-weight: 600;
}
.badge-pending    { background: #FFF3CD; color: #856404; }
.badge-under_review { background: #D1ECF1; color: #0C5460; }
.badge-in_progress  { background: #CCE5FF; color: #004085; }
.badge-resolved     { background: #D4EDDA; color: #155724; }
.badge-rejected     { background: #F8D7DA; color: #721C24; }
</style>
{% endblock %}

{% block content %}
<div class="track-container">
    <h2>🔍 Track Your Complaint</h2>

    <form method="POST">
        {% csrf_token %}
        <div class="track-form">
            <input type="text" name="tracking_code"
                   placeholder="Enter tracking code (e.g., AB1C2D3E)"
                   class="form-control" style="text-transform:uppercase;" required>
            <button type="submit" class="btn btn-primary">Track</button>
        </div>
    </form>

    {% if complaint %}
    <div class="complaint-result">
        <div class="result-header">
            <h3>{{ complaint.title }}</h3>
            <span class="status-badge badge-{{ complaint.status }}">
                {{ complaint.get_status_display }}
            </span>
        </div>

        <div class="result-meta">
            <p><strong>Category:</strong> {{ complaint.category }}</p>
            <p><strong>Submitted:</strong> {{ complaint.submitted_at|date:"M d, Y" }}</p>
            {% if complaint.location_address %}
            <p><strong>Location:</strong> 📍 {{ complaint.location_address }}</p>
            {% endif %}
        </div>

        {% if complaint.image_url %}
        <div class="complaint-image">
            <img src="{{ complaint.image_url }}" alt="Complaint image"
                 style="max-width:100%; border-radius:8px;">
        </div>
        {% endif %}

        <!-- Status Timeline -->
        <h4>Status History</h4>
        <div class="timeline">
            <!-- Current status -->
            <div class="timeline-item">
                <div class="timeline-dot"></div>
                <strong>{{ complaint.get_status_display }}</strong>
                <span style="color:#888; font-size:0.85em;">
                    {{ complaint.updated_at|date:"M d, Y H:i" }}
                </span>
                <p>Current status</p>
            </div>

            {% for history in status_history %}
            <div class="timeline-item">
                <div class="timeline-dot" style="background:#999;"></div>
                <strong>{{ history.new_status|title }}</strong>
                <span style="color:#888; font-size:0.85em;">
                    {{ history.changed_at|date:"M d, Y H:i" }}
                </span>
                {% if history.notes %}<p>{{ history.notes }}</p>{% endif %}
            </div>
            {% endfor %}

            <div class="timeline-item">
                <div class="timeline-dot" style="background:#aaa;"></div>
                <strong>Submitted</strong>
                <span style="color:#888; font-size:0.85em;">
                    {{ complaint.submitted_at|date:"M d, Y H:i" }}
                </span>
            </div>
        </div>

        <!-- Public Responses -->
        {% with responses=complaint.responses.all %}
        {% if responses %}
        <h4>Official Responses</h4>
        {% for response in responses %}
        <div class="official-response">
            <strong>Barangay Official</strong>
            <span>{{ response.created_at|date:"M d, Y" }}</span>
            <p>{{ response.message }}</p>
        </div>
        {% endfor %}
        {% endif %}
        {% endwith %}
    </div>
    {% endif %}
</div>
{% endblock %}
```

---

## 4.6 Email Template

```html
<!-- templates/emails/status_update.html -->
<!DOCTYPE html>
<html>
<head>
<style>
    body { font-family: Arial, sans-serif; color: #333; }
    .container { max-width: 600px; margin: auto; padding: 30px; }
    .badge { background: #0078D4; color: white; padding: 6px 16px;
             border-radius: 20px; font-size: 14px; }
    .footer { margin-top: 30px; font-size: 12px; color: #888; }
</style>
</head>
<body>
<div class="container">
    <h2>🏛️ Barangay Complaint Update</h2>
    <p>Dear <strong>{{ resident_name }}</strong>,</p>
    <p>Your complaint <strong>#{{ tracking_code }}</strong>
       — <em>{{ complaint_title }}</em> — has been updated.</p>

    <p>New Status: <span class="badge">{{ new_status }}</span></p>
    <p>{{ status_message }}</p>

    <p>
        <a href="{{ complaint_url }}"
           style="background:#0078D4;color:white;padding:10px 20px;
                  text-decoration:none;border-radius:5px;">
            View Complaint Details
        </a>
    </p>

    <div class="footer">
        <p>This is an automated message from the Barangay Online System.
           Please do not reply to this email.</p>
    </div>
</div>
</body>
</html>
```

---

## 4.7 Supabase Realtime (Optional Enhancement)

Enable real-time status updates in the browser without page refresh:

```javascript
// static/js/realtime.js
// Add this to the complaint detail page for residents

import { createClient } from 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js/+esm'

const supabase = createClient(
    '{{ SUPABASE_URL }}',   // inject via Django template
    '{{ SUPABASE_ANON_KEY }}'
)

// Subscribe to changes on a specific complaint
const channel = supabase
    .channel('complaint-status')
    .on(
        'postgres_changes',
        {
            event: 'UPDATE',
            schema: 'public',
            table: 'complaints_complaint',
            filter: `id=eq.{{ complaint.id }}`
        },
        (payload) => {
            const newStatus = payload.new.status;
            document.getElementById('status-badge').textContent = newStatus;
            showToast(`Status updated to: ${newStatus}`);
        }
    )
    .subscribe()
```

---

## 📦 Deliverables at End of Phase 4

| Deliverable | Status |
|---|---|
| StatusHistory model (audit trail) | ✅ |
| Officials can update status with notes | ✅ |
| Email notifications on status change | ✅ |
| Public complaint tracking page | ✅ |
| Visual timeline of status history | ✅ |
| Official response/comment system | ✅ |
| Optional Supabase Realtime integration | ✅ |

---

*Next → Phase 5: Announcements & Transparency Module*
