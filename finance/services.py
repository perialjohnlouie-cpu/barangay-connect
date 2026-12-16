"""
Aggregation helpers for the finance and SK modules.

Views stay thin: every number shown on a dashboard, report or public page is
computed here, from a single query per figure, so official and public pages
can never disagree about the same fund.
"""
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404

from .models import (
    ZERO, CATEGORY_CHOICES, FUND_CHOICES, FUND_SHORT_LABELS,
    AccomplishmentReport, BudgetAllocation, FiscalYear, Project, Transaction,
    utilization_state,  # re-exported: views and templates read it off the models
)

VALID_FUNDS = dict(FUND_CHOICES)


def resolve_fund(fund):
    """Validate a fund slug from the URL, returning (slug, full label, short label)."""
    if fund not in VALID_FUNDS:
        raise Http404(f"Unknown fund '{fund}'.")
    return fund, VALID_FUNDS[fund], FUND_SHORT_LABELS[fund]


def resolve_fiscal_year(request):
    """
    Fiscal year for this request: ?year=NNNN when given and known,
    otherwise the active year (falling back to the most recent).
    """
    requested = request.GET.get('year')
    if requested:
        year = FiscalYear.objects.filter(year=requested).first()
        if year:
            return year
    return FiscalYear.current()


def _sum(queryset, field='amount'):
    return queryset.aggregate(total=Sum(field))['total'] or ZERO


def fund_summary(fund, fiscal_year, published_only=False):
    """Headline figures for one fund in one year — the KPI row."""
    if fiscal_year is None:
        return {
            'total_budget': ZERO, 'total_income': ZERO, 'total_expense': ZERO,
            'balance': ZERO, 'unspent': ZERO, 'utilization': 0, 'meter_width': 0,
            'project_count': 0, 'ongoing_count': 0, 'completed_count': 0,
            'is_over_budget': False,
        }

    allocations = BudgetAllocation.objects.filter(fund=fund, fiscal_year=fiscal_year)
    transactions = Transaction.objects.filter(fund=fund, fiscal_year=fiscal_year)
    projects = Project.objects.filter(fund=fund, fiscal_year=fiscal_year)

    if published_only:
        allocations = allocations.filter(is_published=True)
        transactions = transactions.filter(is_public=True)
        projects = projects.filter(is_published=True)

    total_budget = _sum(allocations, 'allocated_amount')
    total_income = _sum(transactions.filter(txn_type=Transaction.TYPE_INCOME))
    total_expense = _sum(transactions.filter(txn_type=Transaction.TYPE_EXPENSE))

    utilization = (
        round(total_expense / total_budget * 100, 1) if total_budget else 0
    )

    status_counts = projects.aggregate(
        total=Count('id'),
        ongoing=Count('id', filter=Q(status=Project.STATUS_ONGOING)),
        completed=Count('id', filter=Q(status=Project.STATUS_COMPLETED)),
    )

    return {
        'total_budget': total_budget,
        'total_income': total_income,
        'total_expense': total_expense,
        # Cash position: what came in less what went out.
        'balance': total_income - total_expense,
        # Budget position: how much of the approved budget is still unspent.
        'unspent': total_budget - total_expense,
        'utilization': utilization,
        # Capped int for the meter fill's CSS width.
        'meter_width': min(int(utilization), 100),
        'project_count': status_counts['total'],
        'ongoing_count': status_counts['ongoing'],
        'completed_count': status_counts['completed'],
        'is_over_budget': total_expense > total_budget,
    }


def allocations_with_spend(fund, fiscal_year, published_only=False):
    """Budget lines annotated with expenses charged to them (one query)."""
    qs = BudgetAllocation.objects.filter(fund=fund, fiscal_year=fiscal_year)
    if published_only:
        qs = qs.filter(is_published=True)
    return qs.annotate(
        spent_amount=Sum(
            'transactions__amount',
            filter=Q(transactions__txn_type=Transaction.TYPE_EXPENSE),
        )
    ).order_by('category', 'title')


def projects_with_spend(fund, fiscal_year=None, published_only=False, status=None):
    """Projects annotated with their booked expenses (one query)."""
    qs = Project.objects.filter(fund=fund)
    if fiscal_year is not None:
        qs = qs.filter(fiscal_year=fiscal_year)
    if published_only:
        qs = qs.filter(is_published=True)
    if status:
        qs = qs.filter(status=status)
    return qs.select_related('fiscal_year', 'allocation').annotate(
        spent_amount=Sum(
            'transactions__amount',
            filter=Q(transactions__txn_type=Transaction.TYPE_EXPENSE),
        )
    # Explicit ordering: annotate() drops Meta.ordering here, and an
    # unordered queryset paginates inconsistently.
    ).order_by('-fiscal_year__year', 'status', 'title')


def _breakdown(rows, label_map=None):
    """
    Turn grouped sums into bar-chart rows: each gets its share of the total
    and its width relative to the largest row, so bars are comparable.
    """
    total = sum((r['total'] or ZERO) for r in rows) or ZERO
    largest = max((r['total'] or ZERO) for r in rows) if rows else ZERO
    out = []
    for r in rows:
        amount = r['total'] or ZERO
        key = r['key'] or ''
        out.append({
            'key': key,
            'label': (label_map or {}).get(key, key or 'Unclassified'),
            'amount': amount,
            # Share of the whole, for the value label.
            'share': round(amount / total * 100, 1) if total else 0,
            # Width relative to the biggest bar, for the mark itself.
            # Kept an int so it is always a valid CSS length.
            'width': int(amount / largest * 100) if largest else 0,
        })
    return out, total


def expense_breakdown(fund, fiscal_year, published_only=False):
    """Expenses grouped by budget category — magnitude comparison."""
    qs = Transaction.objects.filter(
        fund=fund, fiscal_year=fiscal_year, txn_type=Transaction.TYPE_EXPENSE
    )
    if published_only:
        qs = qs.filter(is_public=True)
    rows = list(
        # Classify by the budget line; fall back to the project's category
        # for expenses booked straight to a project.
        qs.values(
            key=Coalesce('allocation__category', 'project__category')
        )
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )
    return _breakdown(rows, dict(CATEGORY_CHOICES))


def income_breakdown(fund, fiscal_year, published_only=False):
    """Income grouped by source — magnitude comparison."""
    qs = Transaction.objects.filter(
        fund=fund, fiscal_year=fiscal_year, txn_type=Transaction.TYPE_INCOME
    )
    if published_only:
        qs = qs.filter(is_public=True)
    rows = list(
        qs.values(key=F('income_source'))
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )
    return _breakdown(rows, dict(Transaction.INCOME_SOURCE_CHOICES))


def accomplishment_reports(fund, fiscal_year=None, public_only=False):
    qs = AccomplishmentReport.objects.filter(fund=fund).select_related(
        'project', 'fiscal_year', 'submitted_by'
    )
    if fiscal_year is not None:
        qs = qs.filter(fiscal_year=fiscal_year)
    if public_only:
        qs = qs.filter(is_public=True)
    return qs


def fiscal_year_options():
    return FiscalYear.objects.all()
