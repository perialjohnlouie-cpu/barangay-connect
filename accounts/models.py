from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('official', 'Barangay Official'),
        ('admin', 'System Admin'),
    ]

    role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default='official'
    )
    phone_number = models.CharField(max_length=15, blank=True)
    position = models.CharField(
        max_length=100, blank=True,
        help_text='e.g. Barangay Captain, Secretary, Kagawad'
    )
    profile_picture = models.ImageField(
        upload_to='profiles/', blank=True, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def is_admin(self):
        return self.role == 'admin'

    def __str__(self):
        return f"{self.get_full_name()} — {self.position or self.role}"
