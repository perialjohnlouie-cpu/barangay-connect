import uuid
from django.db import models
from django.conf import settings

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

    @staticmethod
    def _label(value):
        """Human-readable label for a status value (e.g. 'under_review' -> 'Under Review')."""
        return dict(Complaint.STATUS_CHOICES).get(value, (value or '').replace('_', ' ').title())

    @property
    def new_status_label(self):
        return self._label(self.new_status)

    @property
    def old_status_label(self):
        return self._label(self.old_status)
        verbose_name_plural = "Status Histories"

    def __str__(self):
        return (
            f"{self.complaint.tracking_code}: "
            f"{self.old_status} → {self.new_status}"
        )
