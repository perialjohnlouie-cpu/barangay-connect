"""
Forms for the finance and SK modules.

Every form is bound to one fund: the fund comes from the URL, never from a
user-editable field, so an SK entry can't be filed against the barangay fund
by tampering with the form. Related-object dropdowns are narrowed to the same
fund for the same reason.
"""
from django import forms

from .models import (
    AccomplishmentReport, BudgetAllocation, FiscalYear, Project, Transaction,
)

MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_DOC_EXTENSIONS = ('.pdf', '.jpg', '.jpeg', '.png', '.webp', '.doc', '.docx')


def _validate_document(file):
    """Shared guard for receipt and report uploads."""
    if not file:
        return file
    if file.size > MAX_UPLOAD_SIZE:
        raise forms.ValidationError('File must be smaller than 10MB.')
    if not str(file.name).lower().endswith(ALLOWED_DOC_EXTENSIONS):
        raise forms.ValidationError(
            'Only PDF, Word or image files (JPG, PNG, WebP) are accepted.'
        )
    return file


class FundScopedForm(forms.ModelForm):
    """Base form that pins every saved record to the fund from the URL."""

    def __init__(self, *args, fund=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fund = fund or (self.instance.fund if self.instance.pk else None)
        # Pin the fund on the instance *before* validation, not just on save:
        # the models' clean() checks that a linked budget line or project
        # belongs to the same fund, and _post_clean() runs full_clean() on
        # this instance. Left unset, it would still hold the field default and
        # reject correctly-matched records.
        if self.fund:
            self.instance.fund = self.fund
        # Newest year first, and default to the active one on a fresh form.
        self.fields['fiscal_year'].queryset = FiscalYear.objects.all()
        if not self.instance.pk:
            current = FiscalYear.current()
            if current:
                self.fields['fiscal_year'].initial = current.pk

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.fund:
            obj.fund = self.fund
        if commit:
            obj.save()
        return obj


class BudgetAllocationForm(FundScopedForm):
    class Meta:
        model = BudgetAllocation
        fields = [
            'fiscal_year', 'category', 'title', 'description',
            'allocated_amount', 'is_published',
        ]
        widgets = {
            'title': forms.TextInput(
                attrs={'placeholder': 'e.g. Medicine procurement for the health center'}
            ),
            'description': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'What this budget line covers…'}
            ),
            'allocated_amount': forms.NumberInput(
                attrs={'step': '0.01', 'min': '0', 'placeholder': '0.00'}
            ),
        }
        labels = {
            'allocated_amount': 'Allocated amount (₱)',
            'is_published': 'Publish to the transparency portal',
        }


class ProjectForm(FundScopedForm):
    class Meta:
        model = Project
        fields = [
            'fiscal_year', 'title', 'category', 'status', 'description',
            'allocation', 'allocated_amount', 'progress_percent',
            'location', 'implementer',
            'start_date', 'target_completion_date', 'actual_completion_date',
            'is_published',
        ]
        widgets = {
            'title': forms.TextInput(
                attrs={'placeholder': 'e.g. Barangay Basketball Court Rehabilitation'}
            ),
            'description': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Scope of work, beneficiaries, objectives…'}
            ),
            'allocated_amount': forms.NumberInput(
                attrs={'step': '0.01', 'min': '0', 'placeholder': '0.00'}
            ),
            'progress_percent': forms.NumberInput(attrs={'min': 0, 'max': 100}),
            'location': forms.TextInput(attrs={'placeholder': 'e.g. Purok 3, near the covered court'}),
            'implementer': forms.TextInput(attrs={'placeholder': 'e.g. SK Committee on Sports'}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'target_completion_date': forms.DateInput(attrs={'type': 'date'}),
            'actual_completion_date': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'allocated_amount': 'Project budget (₱)',
            'allocation': 'Charged to budget line',
            'progress_percent': 'Physical accomplishment (%)',
            'is_published': 'Approved for public viewing',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only budget lines from the same fund may fund this project.
        allocations = BudgetAllocation.objects.select_related('fiscal_year')
        if self.fund:
            allocations = allocations.filter(fund=self.fund)
        self.fields['allocation'].queryset = allocations
        self.fields['allocation'].empty_label = '— Not charged to a specific line —'


class TransactionForm(FundScopedForm):
    class Meta:
        model = Transaction
        fields = [
            'fiscal_year', 'txn_type', 'date', 'particulars', 'amount',
            'income_source', 'allocation', 'project',
            'payee', 'reference_no', 'receipt', 'is_public',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'particulars': forms.TextInput(
                attrs={'placeholder': 'e.g. Purchase of 20 sacks of cement'}
            ),
            'amount': forms.NumberInput(
                attrs={'step': '0.01', 'min': '0.01', 'placeholder': '0.00'}
            ),
            'payee': forms.TextInput(attrs={'placeholder': 'e.g. Dela Cruz Hardware'}),
            'reference_no': forms.TextInput(attrs={'placeholder': 'e.g. DV-2026-0142'}),
        }
        labels = {
            'amount': 'Amount (₱)',
            'txn_type': 'Entry type',
            'income_source': 'Income source (income entries only)',
            'allocation': 'Charge to budget line (expenses only)',
            'project': 'Charge to project (expenses only)',
            'payee': 'Payee / payer',
            'reference_no': 'Reference number',
            'receipt': 'Receipt or voucher scan',
            'is_public': 'Show in the public expenditure listing',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        allocations = BudgetAllocation.objects.select_related('fiscal_year')
        projects = Project.objects.select_related('fiscal_year')
        if self.fund:
            allocations = allocations.filter(fund=self.fund)
            projects = projects.filter(fund=self.fund)
        self.fields['allocation'].queryset = allocations
        self.fields['project'].queryset = projects
        self.fields['allocation'].required = False
        self.fields['project'].required = False
        self.fields['allocation'].empty_label = '— None —'
        self.fields['project'].empty_label = '— None —'

    def clean_receipt(self):
        return _validate_document(self.cleaned_data.get('receipt'))

    def clean(self):
        cleaned = super().clean()
        # Mirror the model's rules here so the user sees them inline rather
        # than as a 500 from full_clean().
        txn_type = cleaned.get('txn_type')
        if txn_type == Transaction.TYPE_INCOME:
            if cleaned.get('allocation'):
                self.add_error('allocation', 'Income is not charged to a budget line.')
            if cleaned.get('project'):
                self.add_error('project', 'Income is not charged to a project.')
            if not cleaned.get('income_source'):
                self.add_error('income_source', 'Choose where this income came from.')
        elif txn_type == Transaction.TYPE_EXPENSE and cleaned.get('income_source'):
            self.add_error('income_source', 'Income source applies to income entries only.')

        fiscal_year = cleaned.get('fiscal_year')
        for field in ('allocation', 'project'):
            related = cleaned.get(field)
            if related and fiscal_year and related.fiscal_year_id != fiscal_year.pk:
                self.add_error(
                    field, f'Belongs to {related.fiscal_year} — pick one from {fiscal_year}.'
                )
        return cleaned


class AccomplishmentReportForm(FundScopedForm):
    class Meta:
        model = AccomplishmentReport
        fields = [
            'fiscal_year', 'title', 'period_covered', 'project',
            'narrative', 'file', 'is_public',
        ]
        widgets = {
            'title': forms.TextInput(
                attrs={'placeholder': 'e.g. SK Accomplishment Report — 1st Semester 2026'}
            ),
            'period_covered': forms.TextInput(attrs={'placeholder': 'e.g. January–June 2026'}),
            'narrative': forms.Textarea(
                attrs={'rows': 8, 'placeholder': 'Activities conducted, beneficiaries reached, outcomes…'}
            ),
        }
        labels = {
            'project': 'Related project (optional)',
            'file': 'Signed copy (PDF, Word or image)',
            'is_public': 'Publish to the transparency portal',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        projects = Project.objects.select_related('fiscal_year')
        if self.fund:
            projects = projects.filter(fund=self.fund)
        self.fields['project'].queryset = projects
        self.fields['project'].empty_label = '— Fund-wide report (all projects) —'

    def clean_file(self):
        return _validate_document(self.cleaned_data.get('file'))


class FiscalYearForm(forms.ModelForm):
    class Meta:
        model = FiscalYear
        fields = ['year', 'is_active', 'notes']
        widgets = {
            'year': forms.NumberInput(attrs={'min': 2000, 'max': 2100, 'placeholder': '2026'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional notes…'}),
        }
        labels = {'is_active': 'Make this the default year shown'}
