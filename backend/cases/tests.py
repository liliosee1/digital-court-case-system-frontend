from datetime import date
from django.utils import timezone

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

    def test_advocate_cannot_view_unlinked_cases(self):
        Case.objects.create(
            case_number='RC 00001/2026', case_type='Civil', title='Sample case', description='x',
            filing_date=date(2026, 1, 1), created_by=self.registrar,
        )
        self.client.force_authenticate(self.advocate)
        res = self.client.get('/api/cases/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['count'], 0)

    def test_advocate_sees_only_linked_cases(self):
        case = Case.objects.create(case_number='RC 00004/2026', case_type='Civil', title='Linked case', description='x',
                                   filing_date=date(2026, 1, 1), created_by=self.registrar)
        case.advocates.add(self.advocate)
        self.client.force_authenticate(self.advocate)
        response = self.client.get('/api/cases/')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], case.id)

    def test_mine_filters_to_authenticated_judge(self):
        assigned = Case.objects.create(case_number='RC 00005/2026', case_type='Civil', title='My case', description='x',
                                       filing_date=date(2026, 1, 1), assigned_judge=self.judge)
        Case.objects.create(case_number='RC 00006/2026', case_type='Civil', title='Other case', description='x',
                            filing_date=date(2026, 1, 1))
        self.client.force_authenticate(self.judge)
        response = self.client.get('/api/cases/?mine=true')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], assigned.id)

    def test_judge_filter_accepts_user_id(self):
        assigned = Case.objects.create(case_number='RC 00008/2026', case_type='Civil', title='Filtered case', description='x',
                                       filing_date=date(2026, 1, 1), assigned_judge=self.judge)
        self.client.force_authenticate(self.registrar)
        response = self.client.get(f'/api/cases/?assigned_judge={self.judge.id}')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], assigned.id)

    def test_edit_case_writes_history(self):
        case = Case.objects.create(case_number='RC 00007/2026', case_type='Civil', title='Before', description='x',
                                   filing_date=date(2026, 1, 1), created_by=self.registrar)
        self.client.force_authenticate(self.registrar)
        response = self.client.patch(f'/api/cases/{case.id}/', {'title':'After'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(case.history.first().action, 'Case updated')

    def test_case_numbers_increment_after_deletion_and_repeated_creation(self):
        year = timezone.localdate().year
        prior = Case.objects.create(case_number=f'RC 00123/{year}', case_type='Civil', title='Prior', description='x', filing_date=date(year, 1, 1), created_by=self.registrar)
        prior.delete()
        self.client.force_authenticate(self.registrar)
        payload = {'title':'New case','case_type':'Civil','description':'A sufficiently long description.','filing_date':f'{year}-01-02'}
        first = self.client.post('/api/cases/', payload)
        second = self.client.post('/api/cases/', payload)
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(second.status_code, 201, second.data)
        self.assertNotEqual(first.data['case_number'], second.data['case_number'])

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
