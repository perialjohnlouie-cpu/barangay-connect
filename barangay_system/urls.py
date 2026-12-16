"""
URL configuration for barangay_system project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('complaints/', include('complaints.urls')),
    path('announcements/', include('announcements.urls')),
    path('reports/', include('reports.urls')),
    # Finance & SK: officials manage under /finance/, residents read under /budget/
    path('finance/', include('finance.urls')),
    path('budget/', include('finance.public_urls')),
    # Root redirect to announcements (public landing page)
    path('', lambda request: redirect('announcement_list'), name='home'),
    path('transparency/', lambda request: redirect('transparency_board')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
