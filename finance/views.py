"""
Views for the finance and SK modules.

Officials manage records under /finance/<fund>/…; residents read the published
subset under /budget/…. Both sides call the same helpers in services.py, so
the public figures are the internal figures — that is the whole point of the
transparency requirement.
"""
import csv

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import official_required

from . import services
from .forms import (
    AccomplishmentReportForm, BudgetAllocationForm, FiscalYearForm,
    ProjectForm, TransactionForm,
)
from .models import (
    FUND_BARANGAY, FUND_SK, CATEGORY_CHOICES,
    AccomplishmentReport, BudgetAllocation, FiscalYear, Project, Transaction,
)


def _fund_context(fund, fiscal_year):
    """Context every fund-scoped page needs: labels, year picker, sibling fund."""
    fund, label, short = services.resolve_fund(fund)
    return {
        'fund': fund,
        'fund_label': label,
        'fund_short': short,
        'is_sk': fund == FUND_SK,
        'fiscal_year': fiscal_year,
        'fiscal_years': services.fiscal_year_options(),
        'other_fund': FUND_SK if fund == FUND_BARANGAY else FUND_BARANGAY,
        'other_fund_short': 'SK' if fund == FUND_BARANGAY else 'Barangay',
    }


# ---------------------------------------------------------------------------
# Official — dashboard
# ---------------------------------------------------------------------------

@official_required
def finance_dashboard(request, fund):
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    ctx['summary'] = services.fund_summary(ctx['fund'], fiscal_year)
    ctx['summary_state'] = services.utilization_state(
        ctx['summary']['utilization'], ctx['summary']['is_over_budget']
    )

    if fiscal_year is not None:
        ctx['allocations'] = services.allocations_with_spend(ctx['fund'], fiscal_year)
        ctx['expense_rows'], ctx['expense_total'] = services.expense_breakdown(
            ctx['fund'], fiscal_year
        )
        ctx['income_rows'], ctx['income_total'] = services.income_breakdown(
            ctx['fund'], fiscal_year
        )
        ctx['recent_transactions'] = (
            Transaction.objects.filter(fund=ctx['fund'], fiscal_year=fiscal_year)
            .select_related('allocation', 'project')[:8]
        )
        ctx['active_projects'] = services.projects_with_spend(
            ctx['fund'], fiscal_year
        ).exclude(status=Project.STATUS_CANCELLED)[:6]
    else:
        ctx.update({
            'allocations': [], 'expense_rows': [], 'income_rows': [],
            'expense_total': 0, 'income_total': 0,
            'recent_transactions': [], 'active_projects': [],
        })

    return render(request, 'finance/dashboard.html', ctx)


# ---------------------------------------------------------------------------
# Official — budget allocations
# ---------------------------------------------------------------------------

@official_required
def budget_list(request, fund):
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    allocations = (
        services.allocations_with_spend(ctx['fund'], fiscal_year)
        if fiscal_year else BudgetAllocation.objects.none()
    )
    category = request.GET.get('category', '')
    if category:
        allocations = allocations.filter(category=category)

    ctx.update({
        'allocations': allocations,
        'summary': services.fund_summary(ctx['fund'], fiscal_year),
        'category_choices': CATEGORY_CHOICES,
        'active_category': category,
    })
    return render(request, 'finance/budget_list.html', ctx)


@official_required
def budget_create(request, fund):
    ctx = _fund_context(fund, services.resolve_fiscal_year(request))
    form = BudgetAllocationForm(request.POST or None, fund=ctx['fund'])
    if request.method == 'POST' and form.is_valid():
        allocation = form.save(commit=False)
        allocation.created_by = request.user
        allocation.save()
        messages.success(request, f'Budget line "{allocation.title}" added.')
        return redirect('finance_budget_list', fund=ctx['fund'])
    ctx.update({'form': form, 'action': 'Add', 'object_label': 'Budget Line'})
    return render(request, 'finance/budget_form.html', ctx)


@official_required
def budget_edit(request, pk):
    allocation = get_object_or_404(BudgetAllocation, pk=pk)
    ctx = _fund_context(allocation.fund, allocation.fiscal_year)
    form = BudgetAllocationForm(
        request.POST or None, instance=allocation, fund=allocation.fund
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Budget line "{allocation.title}" updated.')
        return redirect('finance_budget_list', fund=allocation.fund)
    ctx.update({
        'form': form, 'action': 'Edit', 'object_label': 'Budget Line',
        'instance': allocation,
    })
    return render(request, 'finance/budget_form.html', ctx)


@official_required
def budget_delete(request, pk):
    allocation = get_object_or_404(BudgetAllocation, pk=pk)
    ctx = _fund_context(allocation.fund, allocation.fiscal_year)
    linked = allocation.transactions.count()
    if request.method == 'POST':
        fund = allocation.fund
        allocation.delete()
        messages.success(request, 'Budget line deleted.')
        return redirect('finance_budget_list', fund=fund)
    ctx.update({
        'object': allocation,
        'object_label': 'Budget Line',
        'object_name': allocation.title,
        'warning': (
            f'{linked} expense entr{"y" if linked == 1 else "ies"} '
            'will be left unassigned to any budget line.'
        ) if linked else '',
        'cancel_url': 'finance_budget_list',
    })
    return render(request, 'finance/confirm_delete.html', ctx)


# ---------------------------------------------------------------------------
# Official — income & expenses
# ---------------------------------------------------------------------------

@official_required
def transaction_list(request, fund):
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    transactions = Transaction.objects.filter(fund=ctx['fund']).select_related(
        'allocation', 'project', 'fiscal_year', 'recorded_by'
    )
    if fiscal_year is not None:
        transactions = transactions.filter(fiscal_year=fiscal_year)

    txn_type = request.GET.get('type', '')
    if txn_type in dict(Transaction.TYPE_CHOICES):
        transactions = transactions.filter(txn_type=txn_type)

    search = request.GET.get('q', '').strip()
    if search:
        transactions = transactions.filter(
            Q(particulars__icontains=search)
            | Q(payee__icontains=search)
            | Q(reference_no__icontains=search)
        )

    paginator = Paginator(transactions, 25)
    ctx.update({
        'page_obj': paginator.get_page(request.GET.get('page')),
        'summary': services.fund_summary(ctx['fund'], fiscal_year),
        'type_choices': Transaction.TYPE_CHOICES,
        'active_type': txn_type,
        'search': search,
    })
    return render(request, 'finance/transaction_list.html', ctx)


@official_required
def transaction_create(request, fund):
    ctx = _fund_context(fund, services.resolve_fiscal_year(request))
    form = TransactionForm(request.POST or None, request.FILES or None, fund=ctx['fund'])
    if request.method == 'POST' and form.is_valid():
        txn = form.save(commit=False)
        txn.recorded_by = request.user
        txn.save()
        messages.success(request, f'{txn.get_txn_type_display()} recorded.')
        return redirect('finance_transaction_list', fund=ctx['fund'])
    ctx.update({'form': form, 'action': 'Record', 'object_label': 'Entry'})
    return render(request, 'finance/transaction_form.html', ctx)


@official_required
def transaction_edit(request, pk):
    txn = get_object_or_404(Transaction, pk=pk)
    ctx = _fund_context(txn.fund, txn.fiscal_year)
    form = TransactionForm(
        request.POST or None, request.FILES or None, instance=txn, fund=txn.fund
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Entry updated.')
        return redirect('finance_transaction_list', fund=txn.fund)
    ctx.update({
        'form': form, 'action': 'Edit', 'object_label': 'Entry', 'instance': txn,
    })
    return render(request, 'finance/transaction_form.html', ctx)


@official_required
def transaction_delete(request, pk):
    txn = get_object_or_404(Transaction, pk=pk)
    ctx = _fund_context(txn.fund, txn.fiscal_year)
    if request.method == 'POST':
        fund = txn.fund
        txn.delete()
        messages.success(request, 'Entry deleted.')
        return redirect('finance_transaction_list', fund=fund)
    ctx.update({
        'object': txn,
        'object_label': 'Entry',
        'object_name': f'{txn.particulars} (₱{txn.amount})',
        'warning': 'This changes the recorded totals and the public expenditure listing.',
        'cancel_url': 'finance_transaction_list',
    })
    return render(request, 'finance/confirm_delete.html', ctx)


# ---------------------------------------------------------------------------
# Official — projects
# ---------------------------------------------------------------------------

@official_required
def project_list(request, fund):
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    status = request.GET.get('status', '')
    projects = services.projects_with_spend(
        ctx['fund'], fiscal_year,
        status=status if status in dict(Project.STATUS_CHOICES) else None,
    )

    ctx.update({
        'projects': projects,
        'summary': services.fund_summary(ctx['fund'], fiscal_year),
        'status_choices': Project.STATUS_CHOICES,
        'active_status': status,
    })
    return render(request, 'finance/project_list.html', ctx)


@official_required
def project_detail(request, pk):
    """Project budget monitoring: allocated vs. spent, plus every expense."""
    project = get_object_or_404(
        Project.objects.select_related('fiscal_year', 'allocation', 'created_by'), pk=pk
    )
    ctx = _fund_context(project.fund, project.fiscal_year)
    ctx.update({
        'project': project,
        'expenses': project.transactions.filter(
            txn_type=Transaction.TYPE_EXPENSE
        ).select_related('allocation'),
        'reports': project.accomplishment_reports.all(),
    })
    return render(request, 'finance/project_detail.html', ctx)


@official_required
def project_create(request, fund):
    ctx = _fund_context(fund, services.resolve_fiscal_year(request))
    form = ProjectForm(request.POST or None, fund=ctx['fund'])
    if request.method == 'POST' and form.is_valid():
        project = form.save(commit=False)
        project.created_by = request.user
        project.save()
        messages.success(request, f'Project "{project.title}" created as {project.reference_code}.')
        return redirect('finance_project_detail', pk=project.pk)
    ctx.update({'form': form, 'action': 'Create', 'object_label': 'Project'})
    return render(request, 'finance/project_form.html', ctx)


@official_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    ctx = _fund_context(project.fund, project.fiscal_year)
    form = ProjectForm(request.POST or None, instance=project, fund=project.fund)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Project "{project.title}" updated.')
        return redirect('finance_project_detail', pk=project.pk)
    ctx.update({
        'form': form, 'action': 'Edit', 'object_label': 'Project', 'instance': project,
    })
    return render(request, 'finance/project_form.html', ctx)


@official_required
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    ctx = _fund_context(project.fund, project.fiscal_year)
    linked = project.transactions.count()
    if request.method == 'POST':
        fund = project.fund
        project.delete()
        messages.success(request, 'Project deleted.')
        return redirect('finance_project_list', fund=fund)
    ctx.update({
        'object': project,
        'object_label': 'Project',
        'object_name': f'{project.reference_code} — {project.title}',
        'warning': (
            f'{linked} expense entr{"y" if linked == 1 else "ies"} '
            'will be left unassigned to any project.'
        ) if linked else '',
        'cancel_url': 'finance_project_list',
    })
    return render(request, 'finance/confirm_delete.html', ctx)


# ---------------------------------------------------------------------------
# Official — financial reports
# ---------------------------------------------------------------------------

@official_required
def financial_report(request, fund):
    """Statement of income and expenditures for one fund and year."""
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    ctx['summary'] = services.fund_summary(ctx['fund'], fiscal_year)
    if fiscal_year is not None:
        ctx['income_rows'], ctx['income_total'] = services.income_breakdown(
            ctx['fund'], fiscal_year
        )
        ctx['expense_rows'], ctx['expense_total'] = services.expense_breakdown(
            ctx['fund'], fiscal_year
        )
        ctx['allocations'] = services.allocations_with_spend(ctx['fund'], fiscal_year)
        ctx['projects'] = services.projects_with_spend(ctx['fund'], fiscal_year)
    else:
        ctx.update({
            'income_rows': [], 'expense_rows': [], 'allocations': [], 'projects': [],
            'income_total': 0, 'expense_total': 0,
        })
    return render(request, 'finance/report.html', ctx)


@official_required
def financial_report_csv(request, fund):
    fund, label, short = services.resolve_fund(fund)
    fiscal_year = services.resolve_fiscal_year(request)
    year = fiscal_year.year if fiscal_year else 'all'

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = (
        f'attachment; filename="{short.lower()}-financial-report-{year}.csv"'
    )
    # BOM so Excel on Windows reads it as UTF-8 rather than the ANSI codepage.
    response.write('﻿')

    writer = csv.writer(response)
    writer.writerow([f'{label} - Statement of Income and Expenditures', f'FY {year}'])
    writer.writerow([])

    summary = services.fund_summary(fund, fiscal_year)
    writer.writerow(['Total approved budget', summary['total_budget']])
    writer.writerow(['Total income', summary['total_income']])
    writer.writerow(['Total expenditures', summary['total_expense']])
    writer.writerow(['Unspent budget', summary['unspent']])
    writer.writerow(['Budget utilization (%)', summary['utilization']])
    writer.writerow([])

    writer.writerow(['Budget line', 'Category', 'Allocated', 'Spent', 'Remaining', 'Utilization %'])
    if fiscal_year is not None:
        for a in services.allocations_with_spend(fund, fiscal_year):
            writer.writerow([
                a.title, a.get_category_display(),
                a.allocated_amount, a.spent, a.remaining, a.utilization,
            ])
    writer.writerow([])

    writer.writerow([
        'Date', 'Type', 'Particulars', 'Category / Source', 'Payee / Payer',
        'Budget line', 'Project', 'Reference no.', 'Amount',
    ])
    transactions = Transaction.objects.filter(fund=fund).select_related(
        'allocation', 'project'
    )
    if fiscal_year is not None:
        transactions = transactions.filter(fiscal_year=fiscal_year)
    for t in transactions.order_by('date'):
        writer.writerow([
            t.date.strftime('%Y-%m-%d'),
            t.get_txn_type_display(),
            t.particulars,
            t.category_label,
            t.payee,
            t.allocation.title if t.allocation else '',
            t.project.reference_code if t.project else '',
            t.reference_no,
            t.amount,
        ])

    return response


# ---------------------------------------------------------------------------
# Official — accomplishment reports
# ---------------------------------------------------------------------------

@official_required
def accomplishment_list(request, fund):
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)
    ctx['reports'] = services.accomplishment_reports(ctx['fund'], fiscal_year)
    return render(request, 'finance/accomplishment_list.html', ctx)


@official_required
def accomplishment_create(request, fund):
    ctx = _fund_context(fund, services.resolve_fiscal_year(request))
    form = AccomplishmentReportForm(
        request.POST or None, request.FILES or None, fund=ctx['fund']
    )
    if request.method == 'POST' and form.is_valid():
        report = form.save(commit=False)
        report.submitted_by = request.user
        report.save()
        messages.success(request, f'Accomplishment report "{report.title}" saved.')
        return redirect('finance_accomplishment_list', fund=ctx['fund'])
    ctx.update({'form': form, 'action': 'Add', 'object_label': 'Accomplishment Report'})
    return render(request, 'finance/accomplishment_form.html', ctx)


@official_required
def accomplishment_edit(request, pk):
    report = get_object_or_404(AccomplishmentReport, pk=pk)
    ctx = _fund_context(report.fund, report.fiscal_year)
    form = AccomplishmentReportForm(
        request.POST or None, request.FILES or None, instance=report, fund=report.fund
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Accomplishment report updated.')
        return redirect('finance_accomplishment_list', fund=report.fund)
    ctx.update({
        'form': form, 'action': 'Edit',
        'object_label': 'Accomplishment Report', 'instance': report,
    })
    return render(request, 'finance/accomplishment_form.html', ctx)


@official_required
def accomplishment_delete(request, pk):
    report = get_object_or_404(AccomplishmentReport, pk=pk)
    ctx = _fund_context(report.fund, report.fiscal_year)
    if request.method == 'POST':
        fund = report.fund
        report.delete()
        messages.success(request, 'Accomplishment report deleted.')
        return redirect('finance_accomplishment_list', fund=fund)
    ctx.update({
        'object': report,
        'object_label': 'Accomplishment Report',
        'object_name': report.title,
        'warning': '',
        'cancel_url': 'finance_accomplishment_list',
    })
    return render(request, 'finance/confirm_delete.html', ctx)


# ---------------------------------------------------------------------------
# Official — fiscal years
# ---------------------------------------------------------------------------

@official_required
def fiscal_years(request):
    form = FiscalYearForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        year = form.save()
        messages.success(request, f'Fiscal year {year.year} added.')
        return redirect('finance_fiscal_years')
    return render(request, 'finance/fiscal_years.html', {
        'form': form,
        'years': FiscalYear.objects.all(),
    })


@official_required
def fiscal_year_activate(request, pk):
    year = get_object_or_404(FiscalYear, pk=pk)
    if request.method == 'POST':
        year.is_active = True
        year.save()
        messages.success(request, f'Fiscal year {year.year} is now the default.')
    return redirect('finance_fiscal_years')


# ---------------------------------------------------------------------------
# Public — transparency portal (no login required)
# ---------------------------------------------------------------------------

def public_overview(request):
    """Landing page: barangay and SK funds side by side."""
    fiscal_year = services.resolve_fiscal_year(request)
    funds = []
    for slug in (FUND_BARANGAY, FUND_SK):
        _, label, short = services.resolve_fund(slug)
        summary = services.fund_summary(slug, fiscal_year, published_only=True)
        funds.append({
            'slug': slug,
            'label': label,
            'short': short,
            'summary': summary,
            'state': services.utilization_state(
                summary['utilization'], summary['is_over_budget']
            ),
        })
    return render(request, 'finance/public/overview.html', {
        'funds': funds,
        'fiscal_year': fiscal_year,
        'fiscal_years': services.fiscal_year_options(),
    })


def public_fund(request, fund):
    """Where one fund's money came from and where it went."""
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    summary = services.fund_summary(ctx['fund'], fiscal_year, published_only=True)
    ctx['summary'] = summary
    ctx['summary_state'] = services.utilization_state(
        summary['utilization'], summary['is_over_budget']
    )

    if fiscal_year is not None:
        ctx['allocations'] = services.allocations_with_spend(
            ctx['fund'], fiscal_year, published_only=True
        )
        ctx['income_rows'], ctx['income_total'] = services.income_breakdown(
            ctx['fund'], fiscal_year, published_only=True
        )
        ctx['expense_rows'], ctx['expense_total'] = services.expense_breakdown(
            ctx['fund'], fiscal_year, published_only=True
        )
        expenses = Transaction.objects.filter(
            fund=ctx['fund'], fiscal_year=fiscal_year,
            txn_type=Transaction.TYPE_EXPENSE, is_public=True,
        ).select_related('allocation', 'project')
        paginator = Paginator(expenses, 20)
        ctx['page_obj'] = paginator.get_page(request.GET.get('page'))
        ctx['projects'] = services.projects_with_spend(
            ctx['fund'], fiscal_year, published_only=True
        )[:6]
    else:
        ctx.update({
            'allocations': [], 'income_rows': [], 'expense_rows': [],
            'income_total': 0, 'expense_total': 0, 'page_obj': None, 'projects': [],
        })

    return render(request, 'finance/public/fund.html', ctx)


def public_projects(request, fund):
    """Approved projects and their status."""
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)

    status = request.GET.get('status', '')
    projects = services.projects_with_spend(
        ctx['fund'], fiscal_year, published_only=True,
        status=status if status in dict(Project.STATUS_CHOICES) else None,
    )

    paginator = Paginator(projects, 12)
    ctx.update({
        'page_obj': paginator.get_page(request.GET.get('page')),
        'status_choices': Project.STATUS_CHOICES,
        'active_status': status,
        'summary': services.fund_summary(ctx['fund'], fiscal_year, published_only=True),
    })
    return render(request, 'finance/public/projects.html', ctx)


def public_project(request, pk):
    """One project: budget, what has been spent, status and reports."""
    project = get_object_or_404(
        Project.objects.select_related('fiscal_year', 'allocation'),
        pk=pk, is_published=True,
    )
    ctx = _fund_context(project.fund, project.fiscal_year)
    ctx.update({
        'project': project,
        'expenses': project.transactions.filter(
            txn_type=Transaction.TYPE_EXPENSE, is_public=True
        ).select_related('allocation'),
        'reports': project.accomplishment_reports.filter(is_public=True),
    })
    return render(request, 'finance/public/project.html', ctx)


def public_reports(request, fund):
    """Published accomplishment reports for one fund."""
    fiscal_year = services.resolve_fiscal_year(request)
    ctx = _fund_context(fund, fiscal_year)
    ctx['reports'] = services.accomplishment_reports(
        ctx['fund'], fiscal_year, public_only=True
    )
    ctx['summary'] = services.fund_summary(ctx['fund'], fiscal_year, published_only=True)
    return render(request, 'finance/public/reports.html', ctx)
