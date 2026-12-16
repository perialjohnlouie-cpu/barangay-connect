"""
Public transparency routes, mounted at /budget/.

No login required — these pages show only records officials have explicitly
published, and they are the resident-facing answer to "where did the barangay
and SK budget go, and what is the status of our projects?"
"""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.public_overview, name='budget_transparency'),
    path('project/<int:pk>/', views.public_project, name='budget_project_detail'),
    path('<slug:fund>/', views.public_fund, name='budget_fund'),
    path('<slug:fund>/projects/', views.public_projects, name='budget_projects'),
    path('<slug:fund>/reports/', views.public_reports, name='budget_reports'),
]
