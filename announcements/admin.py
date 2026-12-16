from django.contrib import admin
from .models import Announcement, AnnouncementCategory

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ['title', 'announcement_type', 'is_published', 'is_pinned', 'is_urgent', 'published_at', 'view_count']
    list_filter = ['announcement_type', 'is_published', 'is_pinned', 'is_urgent']
    search_fields = ['title', 'content']
    prepopulated_fields = {'slug': ('title',)}

admin.site.register(AnnouncementCategory)
