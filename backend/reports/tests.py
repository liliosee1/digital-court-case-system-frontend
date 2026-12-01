from rest_framework.test import APITestCase

from accounts.models import Role, User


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
