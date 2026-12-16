from django.contrib import admin

from .models import (
    AccomplishmentReport, BudgetAllocation, FiscalYear, Project, Transaction,
)


@admin.register(FiscalYear)
class FiscalYearAdmin(admin.ModelAdmin):
    list_display = ('year', 'is_active', 'created_at')
    list_filter = ('is_active',)


@admin.register(BudgetAllocation)
class BudgetAllocationAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'fund', 'fiscal_year', 'category',
        'allocated_amount', 'spent', 'remaining', 'is_published',
    )
    list_filter = ('fund', 'fiscal_year', 'category', 'is_published')
    search_fields = ('title', 'description')


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'reference_code', 'title', 'fund', 'fiscal_year', 'status',
        'allocated_amount', 'spent', 'progress_percent', 'is_published',
    )
    list_filter = ('fund', 'fiscal_year', 'status', 'category', 'is_published')
    search_fields = ('reference_code', 'title', 'description', 'location')
    readonly_fields = ('reference_code',)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'date', 'fund', 'txn_type', 'particulars', 'amount',
        'allocation', 'project', 'is_public',
    )
    list_filter = ('fund', 'txn_type', 'fiscal_year', 'is_public')
    search_fields = ('particulars', 'payee', 'reference_no')
    date_hierarchy = 'date'


@admin.register(AccomplishmentReport)
class AccomplishmentReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'fund', 'fiscal_year', 'period_covered', 'project', 'is_public')
    list_filter = ('fund', 'fiscal_year', 'is_public')
    search_fields = ('title', 'narrative', 'period_covered')
