"""
Demo data for the finance and SK modules.

Run with:  python seed_finance_data.py
Remove with the companion helper at the bottom of this file, or by deleting
fiscal year 2026 in the Django admin (which cascades to its records).
"""
import os
import sys
from decimal import Decimal
from datetime import date

import django

# Setup django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'barangay_system.settings')
django.setup()

from django.contrib.auth import get_user_model
from finance.models import (
    FiscalYear, BudgetAllocation, Project, Transaction, AccomplishmentReport,
    FUND_BARANGAY, FUND_SK,
)

user = get_user_model().objects.filter(is_staff=True).first()
fy, _ = FiscalYear.objects.get_or_create(year=2026, defaults={'is_active': True})
fy.is_active = True
fy.save()


def alloc(fund, category, title, amount, published=True):
    return BudgetAllocation.objects.get_or_create(
        fund=fund, fiscal_year=fy, category=category, title=title,
        defaults={
            'allocated_amount': Decimal(amount),
            'is_published': published,
            'created_by': user,
            'description': 'Approved allocation for FY %s.' % fy.year,
        },
    )[0]


# --- Barangay General Fund ---
b_infra = alloc(FUND_BARANGAY, 'infrastructure', 'Road and drainage repairs', '1200000')
b_health = alloc(FUND_BARANGAY, 'health', 'Medicine and health center supplies', '450000')
b_peace = alloc(FUND_BARANGAY, 'peace_order', 'Barangay tanod honoraria', '360000')
b_admin = alloc(FUND_BARANGAY, 'admin', 'Office supplies and utilities', '240000')
alloc(FUND_BARANGAY, 'disaster', 'Contingency (not yet approved)', '150000', published=False)

# --- SK Fund (10% share of the general fund) ---
s_youth = alloc(FUND_SK, 'sports_youth', 'Youth sports league', '120000')
s_educ = alloc(FUND_SK, 'education', 'SK scholarship assistance', '90000')
s_env = alloc(FUND_SK, 'environment', 'Coastal and street clean-up drive', '45000')


def project(fund, title, category, status, amount, progress, allocation, **kw):
    existing = Project.objects.filter(fund=fund, fiscal_year=fy, title=title).first()
    if existing:
        return existing
    return Project.objects.create(
        fund=fund, fiscal_year=fy, title=title, category=category, status=status,
        allocated_amount=Decimal(amount), progress_percent=progress,
        allocation=allocation, created_by=user, **kw
    )


p_road = project(
    FUND_BARANGAY, 'Purok 3 drainage rehabilitation', 'infrastructure',
    Project.STATUS_ONGOING, '650000', 60, b_infra, is_published=True,
    location='Purok 3, along Mabini Street', implementer='JDC Construction',
    start_date=date(2026, 2, 1), target_completion_date=date(2026, 8, 30),
    description='Rehabilitation of 320 linear metres of open canal, including desilting and concrete covers.',
)
p_health = project(
    FUND_BARANGAY, 'Barangay health station upgrade', 'health',
    Project.STATUS_COMPLETED, '280000', 100, b_health, is_published=True,
    location='Barangay Hall compound', implementer='Barangay Health Committee',
    start_date=date(2026, 1, 15), target_completion_date=date(2026, 4, 30),
    actual_completion_date=date(2026, 4, 22),
    description='New examination room, storage cabinets and a refrigerator for vaccines.',
)
project(
    FUND_BARANGAY, 'Covered court roof replacement', 'infrastructure',
    Project.STATUS_PLANNED, '400000', 0, b_infra, is_published=False,
    location='Barangay covered court',
    description='Replacement of corroded roofing sheets. Awaiting council approval.',
)

p_league = project(
    FUND_SK, 'SK Summer Basketball League 2026', 'sports_youth',
    Project.STATUS_ONGOING, '85000', 70, s_youth, is_published=True,
    location='Barangay covered court', implementer='SK Committee on Sports',
    start_date=date(2026, 4, 1), target_completion_date=date(2026, 6, 15),
    description='16-team league for residents aged 15 to 24, including referees, trophies and medical standby.',
)
p_schol = project(
    FUND_SK, 'SK educational assistance grants', 'education',
    Project.STATUS_ONGOING, '90000', 50, s_educ, is_published=True,
    implementer='SK Committee on Education',
    start_date=date(2026, 6, 1), target_completion_date=date(2026, 11, 30),
    description='Assistance of 3,000 pesos each for 30 college students from the barangay.',
)
p_clean = project(
    FUND_SK, 'Linis-Barangay clean-up drive', 'environment',
    Project.STATUS_COMPLETED, '42000', 100, s_env, is_published=True,
    implementer='SK Committee on Environment',
    start_date=date(2026, 3, 7), actual_completion_date=date(2026, 3, 8),
    description='One-day clean-up with 180 youth volunteers across five puroks.',
)


def txn(fund, ttype, d, particulars, amount, **kw):
    if Transaction.objects.filter(fund=fund, fiscal_year=fy, particulars=particulars).exists():
        return
    Transaction.objects.create(
        fund=fund, fiscal_year=fy, txn_type=ttype, date=d,
        particulars=particulars, amount=Decimal(amount), recorded_by=user, **kw
    )


# Income
txn(FUND_BARANGAY, 'income', date(2026, 1, 10), 'IRA first quarter release', '1800000', income_source='ira')
txn(FUND_BARANGAY, 'income', date(2026, 4, 10), 'IRA second quarter release', '1800000', income_source='ira')
txn(FUND_BARANGAY, 'income', date(2026, 2, 28), 'Barangay clearance fees, February', '48500', income_source='clearance')
txn(FUND_BARANGAY, 'income', date(2026, 3, 15), 'Donation from local cooperative', '75000', income_source='donation')
txn(FUND_SK, 'income', date(2026, 1, 20), 'SK share of the general fund', '360000', income_source='sk_share')

# Barangay expenses
txn(FUND_BARANGAY, 'expense', date(2026, 2, 14), 'Desilting works, Purok 3 canal', '185000',
    allocation=b_infra, project=p_road, payee='JDC Construction', reference_no='DV-2026-0031')
txn(FUND_BARANGAY, 'expense', date(2026, 3, 20), 'Concrete canal covers, 120 units', '212000',
    allocation=b_infra, project=p_road, payee='Dela Cruz Hardware', reference_no='DV-2026-0058')
txn(FUND_BARANGAY, 'expense', date(2026, 5, 6), 'Reinforcing steel and cement', '96500',
    allocation=b_infra, project=p_road, payee='Dela Cruz Hardware', reference_no='DV-2026-0091')
txn(FUND_BARANGAY, 'expense', date(2026, 2, 3), 'Examination room fit-out', '154000',
    allocation=b_health, project=p_health, payee='Sto. Nino Builders', reference_no='DV-2026-0022')
txn(FUND_BARANGAY, 'expense', date(2026, 4, 18), 'Vaccine refrigerator', '68000',
    allocation=b_health, project=p_health, payee='MedCool Appliances', reference_no='DV-2026-0074')
txn(FUND_BARANGAY, 'expense', date(2026, 3, 31), 'Tanod honoraria, first quarter', '90000',
    allocation=b_peace, payee='Barangay tanod (12 personnel)', reference_no='DV-2026-0063')
txn(FUND_BARANGAY, 'expense', date(2026, 6, 30), 'Tanod honoraria, second quarter', '90000',
    allocation=b_peace, payee='Barangay tanod (12 personnel)', reference_no='DV-2026-0128')
txn(FUND_BARANGAY, 'expense', date(2026, 5, 29), 'Electricity and water, May', '31400',
    allocation=b_admin, payee='MERALCO / Water District', reference_no='DV-2026-0105')
txn(FUND_BARANGAY, 'expense', date(2026, 7, 2), 'Internal audit honorarium (internal only)', '12000',
    allocation=b_admin, payee='Municipal auditor', reference_no='DV-2026-0140', is_public=False)

# SK expenses
txn(FUND_SK, 'expense', date(2026, 4, 4), 'League jerseys and basketballs', '38500',
    allocation=s_youth, project=p_league, payee='Sportshaus Supply', reference_no='SK-DV-0009')
txn(FUND_SK, 'expense', date(2026, 5, 16), 'Referees and medical standby', '21000',
    allocation=s_youth, project=p_league, payee='Various', reference_no='SK-DV-0017')
txn(FUND_SK, 'expense', date(2026, 6, 20), 'Trophies and medals', '14500',
    allocation=s_youth, project=p_league, payee='Trophy Center', reference_no='SK-DV-0024')
txn(FUND_SK, 'expense', date(2026, 6, 12), 'Educational assistance, first batch of 15 students', '45000',
    allocation=s_educ, project=p_schol, payee='15 student beneficiaries', reference_no='SK-DV-0021')
txn(FUND_SK, 'expense', date(2026, 3, 7), 'Clean-up drive supplies and meals', '42000',
    allocation=s_env, project=p_clean, payee='Various suppliers', reference_no='SK-DV-0005')


def report(fund, title, period, narrative, proj=None, public=True):
    AccomplishmentReport.objects.get_or_create(
        fund=fund, fiscal_year=fy, title=title,
        defaults={
            'period_covered': period, 'narrative': narrative,
            'project': proj, 'is_public': public, 'submitted_by': user,
        },
    )


report(FUND_SK, 'SK Accomplishment Report, 1st Semester 2026', 'January to June 2026',
       'Conducted the Summer Basketball League with 16 teams and 192 registered youth players; '
       'released educational assistance to 15 of 30 target beneficiaries; and completed the '
       'Linis-Barangay clean-up drive with 180 volunteers across five puroks.')
report(FUND_SK, 'Linis-Barangay clean-up drive report', 'March 2026',
       'One-day clean-up across five puroks. 180 youth volunteers collected an estimated 2.4 tonnes '
       'of waste, of which 620kg was segregated for recycling.', proj=p_clean)
report(FUND_BARANGAY, 'Barangay health station upgrade, completion report', 'January to April 2026',
       'The health station now has a dedicated examination room, lockable medicine storage and a '
       'vaccine refrigerator. Completed 8 days ahead of the target date and under budget.',
       proj=p_health)
report(FUND_BARANGAY, 'Draft mid-year infrastructure report', 'January to June 2026',
       'Draft pending review by the Committee on Infrastructure.', public=False)

print('Seeded finance demo data.')
print('  Fiscal year:', fy.year, '| active:', fy.is_active)
print('  Budget lines:', BudgetAllocation.objects.count())
print('  Projects:    ', Project.objects.count())
print('  Entries:     ', Transaction.objects.count())
print('  Reports:     ', AccomplishmentReport.objects.count())
print()
print('Officials:  /finance/barangay/  and  /finance/sk/')
print('Residents:  /budget/')
