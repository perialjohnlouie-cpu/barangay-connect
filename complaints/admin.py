from django.contrib import admin
from django.utils.html import format_html
from .models import Complaint, Category, ComplaintResponse, StatusHistory

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display  = [
        'tracking_code', 'submitter_name', 'title',
        'category', 'status_badge', 'submitted_at'
    ]
    list_filter   = ['status', 'priority', 'category']
    search_fields = ['tracking_code', 'submitter_name', 'title']
    readonly_fields = ['tracking_code', 'submitted_at', 'updated_at', 'image_url']
    ordering = ['-submitted_at']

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
admin.site.register(StatusHistory)
