from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class OfficialAdmin(UserAdmin):
    list_display = ['username', 'get_full_name', 'position', 'role', 'is_active']
    list_filter  = ['role', 'is_active']
    search_fields = ['username', 'first_name', 'last_name', 'position']

    fieldsets = UserAdmin.fieldsets + (
        ('Barangay Info', {
            'fields': ('role', 'position', 'phone_number', 'profile_picture')
        }),
    )
