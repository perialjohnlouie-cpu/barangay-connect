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
    file_url = models.URLField(blank=True)
    is_public = models.BooleanField(default=False)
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
