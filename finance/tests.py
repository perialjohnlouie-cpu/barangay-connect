from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse

from accounts.models import User
from finance import services
from finance.forms import TransactionForm
from finance.models import (
    FUND_BARANGAY, FUND_SK,
    AccomplishmentReport, BudgetAllocation, FiscalYear, Project, Transaction,
)


class FinanceTestBase(TestCase):
    """One fiscal year, one budget line and one project per fund."""

    def setUp(self):
        self.official = User.objects.create_user(
            username='kapitan', password='pw12345', role='official',
            first_name='Ana', last_name='Reyes',
        )
        self.year = FiscalYear.objects.create(year=2026, is_active=True)

        self.brgy_line = BudgetAllocation.objects.create(
            fund=FUND_BARANGAY, fiscal_year=self.year, category='infrastructure',
            title='Road repairs', allocated_amount=Decimal('100000'), is_published=True,
        )
        self.sk_line = BudgetAllocation.objects.create(
            fund=FUND_SK, fiscal_year=self.year, category='sports_youth',
            title='Youth sports', allocated_amount=Decimal('50000'), is_published=True,
        )
        self.sk_project = Project.objects.create(
            fund=FUND_SK, fiscal_year=self.year, title='Basketball league',
            category='sports_youth', status=Project.STATUS_ONGOING,
            allocated_amount=Decimal('20000'), allocation=self.sk_line,
            is_published=True,
        )

    def expense(self, fund, amount, **kw):
        kw.setdefault('particulars', 'Test expense')
        kw.setdefault('date', '2026-03-01')
        return Transaction.objects.create(
            fund=fund, fiscal_year=self.year, txn_type=Transaction.TYPE_EXPENSE,
            amount=Decimal(amount), **kw
        )


class FiscalYearTest(FinanceTestBase):

    def test_only_one_year_can_be_active(self):
        newer = FiscalYear.objects.create(year=2027, is_active=True)
        self.year.refresh_from_db()
        self.assertTrue(newer.is_active)
        self.assertFalse(self.year.is_active)

    def test_current_prefers_the_active_year(self):
        FiscalYear.objects.create(year=2027, is_active=False)
        self.assertEqual(FiscalYear.current(), self.year)


class ProjectReferenceCodeTest(FinanceTestBase):

    def test_codes_are_prefixed_per_fund_and_sequential(self):
        second = Project.objects.create(
            fund=FUND_SK, fiscal_year=self.year, title='Clean-up drive',
            allocated_amount=Decimal('5000'),
        )
        brgy = Project.objects.create(
            fund=FUND_BARANGAY, fiscal_year=self.year, title='Drainage',
            allocated_amount=Decimal('5000'),
        )
        self.assertEqual(self.sk_project.reference_code, 'SK-2026-0001')
        self.assertEqual(second.reference_code, 'SK-2026-0002')
        self.assertEqual(brgy.reference_code, 'BRGY-2026-0001')

    def test_codes_are_unique(self):
        codes = {self.sk_project.reference_code}
        for i in range(3):
            p = Project.objects.create(
                fund=FUND_SK, fiscal_year=self.year, title='P%d' % i,
                allocated_amount=Decimal('1000'),
            )
            self.assertNotIn(p.reference_code, codes)
            codes.add(p.reference_code)


class BudgetMonitoringTest(FinanceTestBase):

    def test_spent_remaining_and_utilization(self):
        self.expense(FUND_BARANGAY, '25000', allocation=self.brgy_line)
        self.expense(FUND_BARANGAY, '15000', allocation=self.brgy_line)
        line = BudgetAllocation.objects.get(pk=self.brgy_line.pk)
        self.assertEqual(line.spent, Decimal('40000'))
        self.assertEqual(line.remaining, Decimal('60000'))
        self.assertEqual(line.utilization, Decimal('40.0'))
        self.assertFalse(line.is_over_budget)
        self.assertEqual(line.utilization_state, 'ok')

    def test_overspending_is_flagged_and_meter_is_capped(self):
        self.expense(FUND_BARANGAY, '120000', allocation=self.brgy_line)
        line = BudgetAllocation.objects.get(pk=self.brgy_line.pk)
        self.assertTrue(line.is_over_budget)
        self.assertEqual(line.utilization_state, 'over')
        # The bar can never render wider than its track.
        self.assertEqual(line.meter_width, 100)
        self.assertLess(line.remaining, 0)

    def test_severity_bands(self):
        self.assertEqual(services.utilization_state(10), 'ok')
        self.assertEqual(services.utilization_state(80), 'warning')
        self.assertEqual(services.utilization_state(95), 'critical')
        self.assertEqual(services.utilization_state(120), 'over')

    def test_zero_allocation_does_not_divide_by_zero(self):
        empty = BudgetAllocation.objects.create(
            fund=FUND_BARANGAY, fiscal_year=self.year, category='other',
            title='Unfunded', allocated_amount=Decimal('0'),
        )
        self.assertEqual(empty.utilization, 0)
        self.assertEqual(empty.meter_width, 0)

    def test_expenses_are_attributed_to_their_project(self):
        self.expense(FUND_SK, '8000', project=self.sk_project, allocation=self.sk_line)
        project = Project.objects.get(pk=self.sk_project.pk)
        self.assertEqual(project.spent, Decimal('8000'))
        self.assertEqual(project.remaining, Decimal('12000'))
        self.assertEqual(project.utilization, Decimal('40.0'))

    def test_annotated_and_unannotated_spend_agree(self):
        self.expense(FUND_SK, '5000', project=self.sk_project, allocation=self.sk_line)
        annotated = services.projects_with_spend(FUND_SK, self.year).get(pk=self.sk_project.pk)
        plain = Project.objects.get(pk=self.sk_project.pk)
        self.assertEqual(annotated.spent, plain.spent)


class FundSummaryTest(FinanceTestBase):

    def setUp(self):
        super().setUp()
        Transaction.objects.create(
            fund=FUND_SK, fiscal_year=self.year, txn_type=Transaction.TYPE_INCOME,
            date='2026-01-10', particulars='SK share', amount=Decimal('50000'),
            income_source='sk_share',
        )
        self.expense(FUND_SK, '12000', project=self.sk_project, allocation=self.sk_line)

    def test_headline_figures(self):
        s = services.fund_summary(FUND_SK, self.year)
        self.assertEqual(s['total_budget'], Decimal('50000'))
        self.assertEqual(s['total_income'], Decimal('50000'))
        self.assertEqual(s['total_expense'], Decimal('12000'))
        self.assertEqual(s['balance'], Decimal('38000'))
        self.assertEqual(s['unspent'], Decimal('38000'))
        self.assertEqual(s['utilization'], Decimal('24.0'))
        self.assertEqual(s['project_count'], 1)
        self.assertEqual(s['ongoing_count'], 1)

    def test_funds_are_reported_separately(self):
        sk = services.fund_summary(FUND_SK, self.year)
        brgy = services.fund_summary(FUND_BARANGAY, self.year)
        self.assertEqual(sk['total_budget'], Decimal('50000'))
        self.assertEqual(brgy['total_budget'], Decimal('100000'))
        self.assertEqual(brgy['total_expense'], Decimal('0.00'))

    def test_summary_without_a_fiscal_year_is_all_zero(self):
        s = services.fund_summary(FUND_SK, None)
        self.assertEqual(s['total_budget'], Decimal('0.00'))
        self.assertEqual(s['utilization'], 0)
        self.assertEqual(s['meter_width'], 0)

    def test_breakdown_shares_and_widths(self):
        rows, total = services.expense_breakdown(FUND_SK, self.year)
        self.assertEqual(total, Decimal('12000'))
        self.assertEqual(rows[0]['label'], 'Sports & Youth Development')
        self.assertEqual(rows[0]['share'], Decimal('100.0'))
        # Widths must be ints in 0..100 so they are always valid CSS.
        for r in rows:
            self.assertIsInstance(r['width'], int)
            self.assertGreaterEqual(r['width'], 0)
            self.assertLessEqual(r['width'], 100)


class TransactionValidationTest(FinanceTestBase):

    def base_data(self, **overrides):
        data = {
            'fiscal_year': self.year.pk, 'txn_type': Transaction.TYPE_EXPENSE,
            'date': '2026-03-01', 'particulars': 'Cement', 'amount': '1000',
            'income_source': '', 'allocation': '', 'project': '',
            'payee': '', 'reference_no': '',
        }
        data.update(overrides)
        return data

    def test_expense_can_be_charged_to_a_same_fund_project(self):
        """Regression: the form must pin the fund before model validation."""
        form = TransactionForm(
            data=self.base_data(project=self.sk_project.pk, allocation=self.sk_line.pk),
            fund=FUND_SK,
        )
        self.assertTrue(form.is_valid(), form.errors)
        txn = form.save()
        self.assertEqual(txn.fund, FUND_SK)
        self.assertEqual(txn.project, self.sk_project)

    def test_income_cannot_be_charged_to_a_budget_line_or_project(self):
        form = TransactionForm(
            data=self.base_data(
                txn_type=Transaction.TYPE_INCOME, income_source='donation',
                allocation=self.sk_line.pk, project=self.sk_project.pk,
            ),
            fund=FUND_SK,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('allocation', form.errors)
        self.assertIn('project', form.errors)

    def test_income_requires_a_source(self):
        form = TransactionForm(
            data=self.base_data(txn_type=Transaction.TYPE_INCOME), fund=FUND_SK
        )
        self.assertFalse(form.is_valid())
        self.assertIn('income_source', form.errors)

    def test_dropdowns_only_offer_the_current_fund(self):
        form = TransactionForm(fund=FUND_SK)
        self.assertEqual(
            list(form.fields['allocation'].queryset.values_list('fund', flat=True).distinct()),
            [FUND_SK],
        )
        self.assertEqual(
            list(form.fields['project'].queryset.values_list('fund', flat=True).distinct()),
            [FUND_SK],
        )

    def test_cross_fund_charge_is_rejected(self):
        form = TransactionForm(
            data=self.base_data(allocation=self.brgy_line.pk), fund=FUND_SK
        )
        self.assertFalse(form.is_valid())
        self.assertIn('allocation', form.errors)

    def test_form_pins_the_fund_from_the_url_not_the_payload(self):
        form = TransactionForm(data=self.base_data(fund=FUND_BARANGAY), fund=FUND_SK)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().fund, FUND_SK)


class PublishGatingTest(FinanceTestBase):
    """Only records officials have published may reach the public pages."""

    def setUp(self):
        super().setUp()
        self.secret_line = BudgetAllocation.objects.create(
            fund=FUND_BARANGAY, fiscal_year=self.year, category='disaster',
            title='Unapproved contingency', allocated_amount=Decimal('40000'),
            is_published=False,
        )
        self.secret_project = Project.objects.create(
            fund=FUND_BARANGAY, fiscal_year=self.year, title='Draft project',
            allocated_amount=Decimal('10000'), is_published=False,
        )
        self.public_expense = self.expense(
            FUND_BARANGAY, '30000', allocation=self.brgy_line, is_public=True,
            particulars='Published expense',
        )
        self.secret_expense = self.expense(
            FUND_BARANGAY, '7000', allocation=self.brgy_line, is_public=False,
            particulars='Internal expense',
        )
        self.client = Client()

    def test_published_summary_excludes_withheld_records(self):
        internal = services.fund_summary(FUND_BARANGAY, self.year)
        public = services.fund_summary(FUND_BARANGAY, self.year, published_only=True)
        self.assertEqual(internal['total_budget'], Decimal('140000'))
        self.assertEqual(public['total_budget'], Decimal('100000'))
        self.assertEqual(internal['total_expense'], Decimal('37000'))
        self.assertEqual(public['total_expense'], Decimal('30000'))
        self.assertEqual(internal['project_count'], 1)
        self.assertEqual(public['project_count'], 0)

    def test_public_fund_page_hides_withheld_records(self):
        resp = self.client.get(
            reverse('budget_fund', kwargs={'fund': FUND_BARANGAY}), {'year': 2026}
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode()
        self.assertIn('Road repairs', body)
        self.assertIn('Published expense', body)
        self.assertNotIn('Unapproved contingency', body)
        self.assertNotIn('Internal expense', body)
        self.assertNotIn('Draft project', body)

    def test_unpublished_project_is_not_publicly_reachable(self):
        resp = self.client.get(
            reverse('budget_project_detail', kwargs={'pk': self.secret_project.pk})
        )
        self.assertEqual(resp.status_code, 404)

    def test_published_project_is_publicly_reachable(self):
        resp = self.client.get(
            reverse('budget_project_detail', kwargs={'pk': self.sk_project.pk})
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Basketball league', resp.content.decode())

    def test_officials_can_see_unpublished_projects(self):
        self.client.force_login(self.official)
        resp = self.client.get(
            reverse('finance_project_detail', kwargs={'pk': self.secret_project.pk})
        )
        self.assertEqual(resp.status_code, 200)

    def test_only_public_accomplishment_reports_are_listed(self):
        AccomplishmentReport.objects.create(
            fund=FUND_SK, fiscal_year=self.year, title='Published report',
            period_covered='H1 2026', narrative='Done.', is_public=True,
        )
        AccomplishmentReport.objects.create(
            fund=FUND_SK, fiscal_year=self.year, title='Draft report',
            period_covered='H1 2026', narrative='Pending.', is_public=False,
        )
        resp = self.client.get(
            reverse('budget_reports', kwargs={'fund': FUND_SK}), {'year': 2026}
        )
        body = resp.content.decode()
        self.assertIn('Published report', body)
        self.assertNotIn('Draft report', body)


class AccessControlTest(FinanceTestBase):

    def test_management_pages_require_login(self):
        client = Client()
        for name, kwargs in [
            ('finance_dashboard', {'fund': FUND_BARANGAY}),
            ('finance_budget_list', {'fund': FUND_BARANGAY}),
            ('finance_transaction_list', {'fund': FUND_SK}),
            ('finance_project_list', {'fund': FUND_SK}),
            ('finance_report', {'fund': FUND_BARANGAY}),
            ('finance_report_csv', {'fund': FUND_BARANGAY}),
            ('finance_accomplishment_list', {'fund': FUND_SK}),
        ]:
            resp = client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(resp.status_code, 302, name)

    def test_public_pages_need_no_login(self):
        client = Client()
        for name, kwargs in [
            ('budget_transparency', {}),
            ('budget_fund', {'fund': FUND_BARANGAY}),
            ('budget_projects', {'fund': FUND_SK}),
            ('budget_reports', {'fund': FUND_SK}),
        ]:
            resp = client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(resp.status_code, 200, name)

    def test_unknown_fund_slug_is_404(self):
        client = Client()
        self.assertEqual(client.get('/budget/pulis/').status_code, 404)
        client.force_login(self.official)
        self.assertEqual(client.get('/finance/pulis/').status_code, 404)


class ReportExportTest(FinanceTestBase):

    def test_csv_export_is_utf8_with_bom_and_contains_the_figures(self):
        self.expense(FUND_SK, '9000', allocation=self.sk_line, project=self.sk_project)
        self.client.force_login(self.official)
        resp = self.client.get(
            reverse('finance_report_csv', kwargs={'fund': FUND_SK}), {'year': 2026}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('text/csv', resp['Content-Type'])
        self.assertIn('sk-financial-report-2026.csv', resp['Content-Disposition'])
        raw = resp.content
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
        text = raw.decode('utf-8-sig')
        self.assertIn('Total approved budget,50000', text)
        self.assertIn('Youth sports', text)
        self.assertIn(self.sk_project.reference_code, text)


class DashboardRenderTest(FinanceTestBase):

    def test_both_module_dashboards_render(self):
        self.client.force_login(self.official)
        for fund, heading in [
            (FUND_BARANGAY, 'Barangay Financial Module'),
            (FUND_SK, 'SK Financial Module'),
        ]:
            resp = self.client.get(reverse('finance_dashboard', kwargs={'fund': fund}))
            self.assertEqual(resp.status_code, 200)
            self.assertIn(heading, resp.content.decode())

    def test_public_overview_lists_both_funds(self):
        body = Client().get(reverse('budget_transparency')).content.decode()
        self.assertIn('Barangay General Fund', body)
        self.assertIn('Sangguniang Kabataan (SK) Fund', body)
