from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.official_dashboard, name='official_dashboard'),
    path('export/csv/', views.export_complaints_csv, name='export_complaints_csv'),
]
