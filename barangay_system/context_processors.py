import os
from django.conf import settings


def site_info(request):
    """Expose configurable barangay contact info to all templates."""
    support_email = os.getenv('BARANGAY_SUPPORT_EMAIL', '').strip() or settings.EMAIL_HOST_USER
    hotline = os.getenv('BARANGAY_HOTLINE', '').strip()
    return {
        'BARANGAY_SUPPORT_EMAIL': support_email,
        'BARANGAY_HOTLINE': hotline,
    }
