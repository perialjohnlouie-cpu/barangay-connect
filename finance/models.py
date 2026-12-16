"""
Finance & SK models.

Both the Barangay General Fund and the Sangguniang Kabataan (SK) Fund are
tracked by the same machinery — every record carries a `fund` discriminator.
The "Financial Module" is this app filtered to fund='barangay'; the
"SK Module" is the same app filtered to fund='sk'. Keeping one set of models
means budget monitoring, expense tracking and the public transparency pages
behave identically for both funds.
"""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Sum

ZERO = Decimal('0.00')

FUND_BARANGAY = 'barangay'
FUND_SK = 'sk'

FUND_CHOICES = [
    (FUND_BARANGAY, 'Barangay General Fund'),
    (FUND_SK, 'Sangguniang Kabataan (SK) Fund'),
]

# Short labels for headings, badges and breadcrumbs.
FUND_SHORT_LABELS = {
    FUND_BARANGAY: 'Barangay',
    FUND_SK: 'SK',
}

# Shared expenditure classification, used by both budget lines and projects.
CATEGORY_CHOICES = [
    ('infrastructure', 'Infrastructure & Public Works'),
    ('health',         'Health & Sanitation'),
    ('education',      'Education & Scholarship'),
    ('peace_order',    'Peace & Order'),
    ('disaster',       'Disaster Risk Reduction'),
    ('sports_youth',   'Sports & Youth Development'),
    ('livelihood',     'Livelihood & Economic Development'),
    ('environment',    'Environment & Waste Management'),
    ('social',         'Social Services'),
    ('admin',          'Administrative & Personnel'),
    ('other',          'Other'),
]


def utilization_state(percent, over_budget=False):
    """
    Severity band for a utilization meter. Always rendered beside the numeric
    percentage, so colour is never the only signal.
    """
    if over_budget or percent > 100:
        return 'over'
    if percent >= 90:
        return 'critical'
    if percent >= 75:
        return 'warning'
    return 'ok'


class FiscalYear(models.Model):
    """A budget year. Everything financial is filed under one."""
    year = models.PositiveIntegerField(unique=True)
    is_active = models.BooleanField(
        default=False,
        help_text='The year shown by default across the finance and SK pages. Only one year can be active.'
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-year']

    def __str__(self):
        return str(self.year)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_active:
            # Exactly one active year — demote the rest.
            FiscalYear.objects.exclude(pk=self.pk).filter(is_active=True).update(is_active=False)

    @staticmethod
    def current():
        """Active year, else the most recent one, else None."""
        return (
            FiscalYear.objects.filter(is_active=True).first()
            or FiscalYear.objects.order_by('-year').first()
        )


class FundRecord(models.Model):
    """Shared base: every financial record belongs to a fund and a fiscal year."""
    fund = models.CharField(max_length=20, choices=FUND_CHOICES, default=FUND_BARANGAY)
    fiscal_year = models.ForeignKey(
        FiscalYear, on_delete=models.PROTECT, related_name='%(class)ss'
    )

    class Meta:
        abstract = True

    @property
    def fund_short(self):
        return FUND_SHORT_LABELS.get(self.fund, self.fund)


class BudgetAllocation(FundRecord):
    """
    One line of the approved annual budget — e.g. "Health & Sanitation:
    medicine procurement, ₱250,000". Expenses are charged against it, which
    is what makes utilization monitoring possible.
    """
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    allocated_amount = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(ZERO)]
    )
    is_published = models.BooleanField(
        default=False,
        help_text='Approved for public viewing. Unpublished lines stay internal.'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['fund', 'category', 'title']

    def __str__(self):
        return f"{self.get_category_display()} — {self.title} ({self.fiscal_year})"

    @property
    def spent(self):
        """Total expenses charged to this line.

        Uses the `spent_amount` annotation when a view supplied one, so list
        pages stay at one query instead of one per row.
        """
        amount = getattr(self, 'spent_amount', None)
        if amount is None:
            amount = self.transactions.filter(
                txn_type=Transaction.TYPE_EXPENSE
            ).aggregate(total=Sum('amount'))['total']
        return amount or ZERO

    @property
    def remaining(self):
        return self.allocated_amount - self.spent

    @property
    def utilization(self):
        """Percent of the allocation spent. Can exceed 100 when overspent."""
        if not self.allocated_amount:
            return 0
        return round(self.spent / self.allocated_amount * 100, 1)

    @property
    def is_over_budget(self):
        return self.spent > self.allocated_amount

    @property
    def utilization_state(self):
        return utilization_state(self.utilization, self.is_over_budget)

    @property
    def meter_width(self):
        """Capped integer percentage — always a valid CSS length."""
        return min(int(self.utilization), 100)


class Project(FundRecord):
    """
    A barangay project or an SK project/activity. Carries its own budget so
    residents can see allocated vs. spent and how far along it is.
    """
    STATUS_PLANNED = 'planned'
    STATUS_ONGOING = 'ongoing'
    STATUS_COMPLETED = 'completed'
    STATUS_ON_HOLD = 'on_hold'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_PLANNED,   'Planned'),
        (STATUS_ONGOING,   'Ongoing'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_ON_HOLD,   'On Hold'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    reference_code = models.CharField(max_length=24, unique=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='other')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PLANNED)

    allocation = models.ForeignKey(
        BudgetAllocation, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='projects',
        help_text='Budget line funding this project (optional).'
    )
    allocated_amount = models.DecimalField(
        max_digits=14, decimal_places=2, default=ZERO,
        validators=[MinValueValidator(ZERO)],
        help_text='Project budget.'
    )
    progress_percent = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(100)],
        help_text='Physical accomplishment, 0–100%.'
    )

    location = models.CharField(max_length=255, blank=True)
    implementer = models.CharField(
        max_length=150, blank=True,
        help_text='Contractor, committee or office implementing the project.'
    )

    start_date = models.DateField(null=True, blank=True)
    target_completion_date = models.DateField(null=True, blank=True)
    actual_completion_date = models.DateField(null=True, blank=True)

    is_published = models.BooleanField(
        default=False,
        help_text='Approved for public viewing on the transparency portal.'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fiscal_year__year', 'status', 'title']

    def __str__(self):
        return f"[{self.reference_code}] {self.title}"

    def save(self, *args, **kwargs):
        if not self.reference_code:
            self.reference_code = self._next_reference_code()
        super().save(*args, **kwargs)

    def _next_reference_code(self):
        """Human-quotable code, e.g. BRGY-2026-0007 / SK-2026-0003."""
        prefix = 'SK' if self.fund == FUND_SK else 'BRGY'
        year = self.fiscal_year.year if self.fiscal_year_id else 0
        stem = f"{prefix}-{year}-"
        last = (
            Project.objects.filter(reference_code__startswith=stem)
            .order_by('-reference_code')
            .values_list('reference_code', flat=True)
            .first()
        )
        nxt = 1
        if last:
            try:
                nxt = int(last.rsplit('-', 1)[1]) + 1
            except (IndexError, ValueError):
                nxt = Project.objects.filter(reference_code__startswith=stem).count() + 1
        return f"{stem}{nxt:04d}"

    def clean(self):
        if self.allocation and self.allocation.fund != self.fund:
            raise ValidationError(
                {'allocation': 'The budget line must belong to the same fund as the project.'}
            )
        if (self.start_date and self.target_completion_date
                and self.target_completion_date < self.start_date):
            raise ValidationError(
                {'target_completion_date': 'Target completion cannot be before the start date.'}
            )

    @property
    def spent(self):
        """Total expenses booked against this project (annotation-aware)."""
        amount = getattr(self, 'spent_amount', None)
        if amount is None:
            amount = self.transactions.filter(
                txn_type=Transaction.TYPE_EXPENSE
            ).aggregate(total=Sum('amount'))['total']
        return amount or ZERO

    @property
    def remaining(self):
        return self.allocated_amount - self.spent

    @property
    def utilization(self):
        if not self.allocated_amount:
            return 0
        return round(self.spent / self.allocated_amount * 100, 1)

    @property
    def is_over_budget(self):
        return self.spent > self.allocated_amount

    @property
    def utilization_state(self):
        return utilization_state(self.utilization, self.is_over_budget)

    @property
    def meter_width(self):
        """Capped integer percentage — always a valid CSS length."""
        return min(int(self.utilization), 100)


class Transaction(FundRecord):
    """
    A single receipt or disbursement. Expenses may be charged to a budget
    line and/or a project, which is what drives utilization monitoring and
    the per-project expense breakdown.
    """
    TYPE_INCOME = 'income'
    TYPE_EXPENSE = 'expense'

    TYPE_CHOICES = [
        (TYPE_INCOME,  'Income / Receipt'),
        (TYPE_EXPENSE, 'Expense / Disbursement'),
    ]

    INCOME_SOURCE_CHOICES = [
        ('ira',       'IRA / National Tax Allotment'),
        ('local_tax', 'Local Taxes & Fees'),
        ('clearance', 'Barangay Clearance & Permits'),
        ('donation',  'Donation / Grant'),
        ('sk_share',  'SK Fund Share (10% of General Fund)'),
        ('other',     'Other Receipts'),
    ]

    txn_type = models.CharField(
        max_length=10, choices=TYPE_CHOICES, default=TYPE_EXPENSE, verbose_name='Type'
    )
    date = models.DateField()
    particulars = models.CharField(
        max_length=255, help_text='What the money was received for or spent on.'
    )
    amount = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))]
    )

    # Expense-only links
    allocation = models.ForeignKey(
        BudgetAllocation, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='transactions',
        help_text='Budget line this expense is charged to.'
    )
    project = models.ForeignKey(
        Project, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='transactions',
        help_text='Project this expense belongs to.'
    )
    payee = models.CharField(
        max_length=150, blank=True, help_text='Payee for an expense, or payer for income.'
    )

    # Income-only classification
    income_source = models.CharField(
        max_length=20, choices=INCOME_SOURCE_CHOICES, blank=True
    )

    reference_no = models.CharField(
        max_length=50, blank=True, help_text='OR / voucher / cheque number.'
    )
    receipt = models.FileField(upload_to='finance/receipts/', blank=True, null=True)

    is_public = models.BooleanField(
        default=True,
        help_text='Show this entry in the public expenditure listing.'
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['fund', 'txn_type', 'date']),
        ]

    def __str__(self):
        return f"{self.get_txn_type_display()} · {self.particulars} · {self.amount}"

    def clean(self):
        errors = {}
        if self.txn_type == self.TYPE_INCOME:
            if self.allocation_id:
                errors['allocation'] = 'Income is not charged to a budget line.'
            if self.project_id:
                errors['project'] = 'Income is not charged to a project.'
        else:
            if self.income_source:
                errors['income_source'] = 'Income source applies to income entries only.'

        for field, related in (('allocation', self.allocation), ('project', self.project)):
            if related and related.fund != self.fund:
                errors[field] = 'Must belong to the same fund as this entry.'
            if related and self.fiscal_year_id and related.fiscal_year_id != self.fiscal_year_id:
                errors[field] = 'Must belong to the same fiscal year as this entry.'

        if errors:
            raise ValidationError(errors)

    @property
    def category_label(self):
        """Best available classification for reports and public listings."""
        if self.txn_type == self.TYPE_INCOME:
            return self.get_income_source_display() or 'Other Receipts'
        if self.allocation:
            return self.allocation.get_category_display()
        if self.project:
            return self.project.get_category_display()
        return 'Unclassified'


class AccomplishmentReport(FundRecord):
    """
    Narrative accomplishment report — required of SK councils each period,
    and useful for barangay project reporting too.
    """
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, null=True, blank=True,
        related_name='accomplishment_reports',
        help_text='Leave blank for a fund-wide (all projects) report.'
    )
    title = models.CharField(max_length=200)
    period_covered = models.CharField(
        max_length=100, help_text='e.g. "1st Semester 2026" or "January–June 2026".'
    )
    narrative = models.TextField(help_text='What was accomplished during the period.')
    file = models.FileField(
        upload_to='finance/accomplishments/', blank=True, null=True,
        help_text='Optional signed PDF or scanned copy.'
    )
    is_public = models.BooleanField(
        default=False, help_text='Publish to the transparency portal.'
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fiscal_year__year', '-created_at']

    def __str__(self):
        return f"{self.title} ({self.period_covered})"

    def clean(self):
        if self.project and self.project.fund != self.fund:
            raise ValidationError(
                {'project': 'The project must belong to the same fund as this report.'}
            )
