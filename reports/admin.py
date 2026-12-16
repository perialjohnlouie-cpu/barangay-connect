from django.contrib import admin
from .models import BarangayRecord

@admin.register(BarangayRecord)
class BarangayRecordAdmin(admin.ModelAdmin):
    list_display = ['title', 'record_type', 'year', 'is_public', 'created_at']
    list_filter = ['record_type', 'year', 'is_public']
    search_fields = ['title', 'description']
