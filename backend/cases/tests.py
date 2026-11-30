from datetime import date

from rest_framework.test import APITestCase

from accounts.models import Role, User
from parties.models import Party

from .models import Case


class CaseTests(APITestCase):
    def setUp(self):
        self.admin_role = Role.objects.create(name=Role.ADMINISTRATOR)
        self.registrar_role = Role.objects.create(name=Role.REGISTRAR)
        self.judge_role = Role.objects.create(name=Role.JUDGE)
        self.advocate_role = Role.objects.create(name=Role.ADVOCATE)

        self.registrar = User.objects.create_user(
            email='registrar@example.com', full_name='Reg Istrar', password='pass12345', role=self.registrar_role
        )
        self.judge = User.objects.create_user(
            email='judge@example.com', full_name='Honourable Judge', password='pass12345', role=self.judge_role
        )
        self.advocate = User.objects.create_user(
            email='advocate@example.com', full_name='Advo Cate', password='pass12345', role=self.advocate_role
        )
        self.party_a = Party.objects.create(full_name='Party A', party_type='Individual')
        self.party_b = Party.objects.create(full_name='Party B', party_type='Individual')

    def test_registrar_can_create_case(self):
        self.client.force_authenticate(self.registrar)
        res = self.client.post('/api/cases/', {
            'title': 'Boundary dispute', 'case_type': 'Civil', 'description': 'A land boundary matter.',
            'filing_date': '2026-01-01', 'participant_ids': [self.party_a.id, self.party_b.id],
        })
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data['status'], 'Registered')
        self.assertEqual(set(res.data['parties']), {'Party A', 'Party B'})

    def test_advocate_cannot_create_case(self):
        self.client.force_authenticate(self.advocate)
        res = self.client.post('/api/cases/', {
            'title': 'Boundary dispute', 'case_type': 'Civil', 'description': 'A land boundary matter.',
            'filing_date': '2026-01-01',
        })
        self.assertEqual(res.status_code, 403)

    def test_advocate_can_view_cases(self):
        Case.objects.create(
            case_number='RC 00001/2026', case_type='Civil', title='Sample case', description='x',
            filing_date=date(2026, 1, 1), created_by=self.registrar,
        )
        self.client.force_authenticate(self.advocate)
        res = self.client.get('/api/cases/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['count'], 1)

    def test_assign_judge_moves_status_to_assigned_and_logs_history(self):
        case = Case.objects.create(
            case_number='RC 00002/2026', case_type='Civil', title='Sample case', description='x',
            filing_date=date(2026, 1, 1), created_by=self.registrar,
        )
        self.client.force_authenticate(self.registrar)
        res = self.client.post(f'/api/cases/{case.id}/assign-judge/', {'assigned_judge_id': self.judge.id})
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['status'], 'Assigned')
        history = self.client.get(f'/api/cases/{case.id}/history/')
        self.assertEqual(len(history.data), 1)
        self.assertEqual(history.data[0]['action'], 'Judge assigned')

    def test_status_update_requires_reason_of_minimum_length(self):
        case = Case.objects.create(
            case_number='RC 00003/2026', case_type='Civil', title='Sample case', description='x',
            filing_date=date(2026, 1, 1), created_by=self.registrar,
        )
        self.client.force_authenticate(self.registrar)
        res = self.client.patch(f'/api/cases/{case.id}/status/', {'status': 'Decided', 'reason': 'ok'})
        self.assertEqual(res.status_code, 400)
