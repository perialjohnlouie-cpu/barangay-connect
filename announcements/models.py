import uuid
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils import timezone

class AnnouncementCategory(models.Model):
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#2196F3')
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

    cover_image = models.ImageField(
        upload_to='announcements/', blank=True, null=True
    )
    cover_image_url = models.URLField(blank=True)

    attachment = models.FileField(
        upload_to='announcements/docs/', blank=True, null=True
    )
    attachment_url = models.URLField(blank=True)
    attachment_name = models.CharField(max_length=255, blank=True)

    event_date = models.DateField(null=True, blank=True)
    event_location = models.CharField(max_length=255, blank=True)

    is_published = models.BooleanField(default=False)
    is_pinned = models.BooleanField(default=False)
    is_urgent = models.BooleanField(default=False)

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
            self.slug = slugify(self.title) + '-' + str(uuid.uuid4())[:6]
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
