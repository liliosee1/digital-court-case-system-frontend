from rest_framework.test import APITestCase
from datetime import timedelta
from django.utils import timezone

from accounts.models import Role, User
from cases.models import Case
from hearings.models import Hearing
from courtrooms.models import Courtroom


class ReportSummaryTests(APITestCase):
    def setUp(self):
        self.admin_role = Role.objects.create(name=Role.ADMINISTRATOR)
        self.registrar_role = Role.objects.create(name=Role.REGISTRAR)
        self.admin = User.objects.create_user(
            email='admin@example.com', full_name='Admin Istrator', password='pass12345', role=self.admin_role
        )
        self.registrar = User.objects.create_user(
            email='registrar@example.com', full_name='Reg Istrar', password='pass12345', role=self.registrar_role
        )

    def test_administrator_can_view_summary(self):
        self.client.force_authenticate(self.admin)
        res = self.client.get('/api/reports/summary/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('total_cases', res.data)

    def test_registrar_cannot_view_summary(self):
        self.client.force_authenticate(self.registrar)
        res = self.client.get('/api/reports/summary/')
        self.assertEqual(res.status_code, 403)

    def test_dashboard_counts_real_records_and_limits_user_block_to_admin(self):
        today = timezone.localdate()
        case = Case.objects.create(case_number='RC DASH/2026', case_type='Civil', title='Dashboard case', description='x',
                                   filing_date=today, status=Case.REGISTERED, created_by=self.registrar)
        room = Courtroom.objects.create(name='Dashboard courtroom', location='Court', capacity=20)
        Hearing.objects.create(case=case, judge=None, courtroom=room, hearing_date=today + timedelta(days=1),
                               hearing_time='09:00', status=Hearing.SCHEDULED, created_by=self.registrar)
        Hearing.objects.create(case=case, judge=None, courtroom=room, hearing_date=today - timedelta(days=1),
                               hearing_time='09:00', status=Hearing.SCHEDULED, created_by=self.registrar)
        self.client.force_authenticate(self.admin)
        admin_response = self.client.get('/api/dashboard/summary/')
        self.assertEqual(admin_response.status_code, 200)
        self.assertEqual(admin_response.data['cases']['total'], 1)
        self.assertEqual(admin_response.data['cases']['pending'], 1)
        self.assertEqual(admin_response.data['hearings']['upcoming_count'], 1)
        self.assertIn('users', admin_response.data)
        self.client.force_authenticate(self.registrar)
        registrar_response = self.client.get('/api/dashboard/summary/')
        self.assertEqual(registrar_response.status_code, 200)
        self.assertNotIn('users', registrar_response.data)

    def test_dashboard_denies_other_roles(self):
        judge_role = Role.objects.create(name=Role.JUDGE)
        judge = User.objects.create_user(email='dashboard-judge@example.com', full_name='Judge', password='pass12345', role=judge_role)
        self.client.force_authenticate(judge)
        self.assertEqual(self.client.get('/api/dashboard/summary/').status_code, 403)
