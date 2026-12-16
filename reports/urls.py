from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.official_dashboard, name='official_dashboard'),
    path('export/csv/', views.export_complaints_csv, name='export_complaints_csv'),
    path('records/', views.records_manage, name='records_manage'),
    path('records/<int:pk>/toggle/', views.record_toggle_public, name='record_toggle_public'),
    path('records/<int:pk>/delete/', views.record_delete, name='record_delete'),
]
