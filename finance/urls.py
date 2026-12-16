"""
Official finance & SK management routes, mounted at /finance/.

`<fund>` is 'barangay' (Financial Module) or 'sk' (SK Module) — the same
views serve both. Detail routes key off the record's own pk and read the fund
from the record, so they need no fund segment.
"""
from django.urls import path

from . import views

FUND = '<slug:fund>'

urlpatterns = [
    # Fiscal years (shared by both funds)
    path('years/', views.fiscal_years, name='finance_fiscal_years'),
    path('years/<int:pk>/activate/', views.fiscal_year_activate,
         name='finance_fiscal_year_activate'),

    # Budget allocation
    path(f'{FUND}/budget/', views.budget_list, name='finance_budget_list'),
    path(f'{FUND}/budget/new/', views.budget_create, name='finance_budget_create'),
    path('budget/<int:pk>/edit/', views.budget_edit, name='finance_budget_edit'),
    path('budget/<int:pk>/delete/', views.budget_delete, name='finance_budget_delete'),

    # Income and expenses
    path(f'{FUND}/entries/', views.transaction_list, name='finance_transaction_list'),
    path(f'{FUND}/entries/new/', views.transaction_create, name='finance_transaction_create'),
    path('entries/<int:pk>/edit/', views.transaction_edit, name='finance_transaction_edit'),
    path('entries/<int:pk>/delete/', views.transaction_delete, name='finance_transaction_delete'),

    # Projects and budget monitoring
    path(f'{FUND}/projects/', views.project_list, name='finance_project_list'),
    path(f'{FUND}/projects/new/', views.project_create, name='finance_project_create'),
    path('projects/<int:pk>/', views.project_detail, name='finance_project_detail'),
    path('projects/<int:pk>/edit/', views.project_edit, name='finance_project_edit'),
    path('projects/<int:pk>/delete/', views.project_delete, name='finance_project_delete'),

    # Financial reports
    path(f'{FUND}/report/', views.financial_report, name='finance_report'),
    path(f'{FUND}/report/csv/', views.financial_report_csv, name='finance_report_csv'),

    # Accomplishment reports
    path(f'{FUND}/accomplishments/', views.accomplishment_list,
         name='finance_accomplishment_list'),
    path(f'{FUND}/accomplishments/new/', views.accomplishment_create,
         name='finance_accomplishment_create'),
    path('accomplishments/<int:pk>/edit/', views.accomplishment_edit,
         name='finance_accomplishment_edit'),
    path('accomplishments/<int:pk>/delete/', views.accomplishment_delete,
         name='finance_accomplishment_delete'),

    # Fund dashboard — last, so it doesn't shadow the routes above
    path(f'{FUND}/', views.finance_dashboard, name='finance_dashboard'),
]
