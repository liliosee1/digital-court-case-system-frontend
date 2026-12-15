from datetime import date

from rest_framework.test import APITestCase

from accounts.models import Role, User
from cases.models import Case
from courtrooms.models import Courtroom

from .models import Hearing


class HearingTests(APITestCase):
    def setUp(self):
        self.registrar_role = Role.objects.create(name=Role.REGISTRAR)
        self.judge_role = Role.objects.create(name=Role.JUDGE)
        self.registrar = User.objects.create_user(
            email='registrar@example.com', full_name='Reg Istrar', password='pass12345', role=self.registrar_role
        )
        self.judge = User.objects.create_user(
            email='judge@example.com', full_name='Honourable Judge', password='pass12345', role=self.judge_role
        )
        self.courtroom = Courtroom.objects.create(name='Courtroom 1', location='Ground floor', capacity=40)
        self.case_a = Case.objects.create(
            case_number='RC 00001/2026', case_type='Civil', title='Case A', description='x',
            filing_date=date(2026, 1, 1), created_by=self.registrar,
        )
        self.case_b = Case.objects.create(
            case_number='RC 00002/2026', case_type='Civil', title='Case B', description='x',
            filing_date=date(2026, 1, 1), created_by=self.registrar,
        )

    def test_create_hearing_succeeds(self):
        self.client.force_authenticate(self.registrar)
        res = self.client.post('/api/hearings/', {
            'case_id': self.case_a.id, 'judge_id': self.judge.id, 'courtroom_id': self.courtroom.id,
            'hearing_date': '2026-02-01', 'hearing_time': '09:00:00', 'status': 'Scheduled', 'notes': '',
        })
        self.assertEqual(res.status_code, 201, res.data)
        self.case_a.refresh_from_db()
        self.assertEqual(self.case_a.status, 'Assigned')

    def test_conflicting_hearing_for_same_judge_is_rejected(self):
        Hearing.objects.create(
            case=self.case_a, judge=self.judge, courtroom=self.courtroom,
            hearing_date=date(2026, 2, 1), hearing_time='09:00', created_by=self.registrar,
        )
        self.client.force_authenticate(self.registrar)
        res = self.client.post('/api/hearings/', {
            'case_id': self.case_b.id, 'judge_id': self.judge.id, 'courtroom_id': self.courtroom.id,
            'hearing_date': '2026-02-01', 'hearing_time': '09:00:00', 'status': 'Scheduled', 'notes': '',
        })
        self.assertEqual(res.status_code, 400)

    def test_adjourned_hearing_requires_reason(self):
        self.client.force_authenticate(self.registrar)
        res = self.client.post('/api/hearings/', {
            'case_id': self.case_a.id, 'judge_id': self.judge.id, 'courtroom_id': self.courtroom.id,
            'hearing_date': '2026-02-01', 'hearing_time': '09:00:00', 'status': 'Adjourned', 'notes': '',
        })
        self.assertEqual(res.status_code, 400)

    def test_judge_only_sees_their_own_hearings(self):
        other_judge = User.objects.create_user(email='other-judge@example.com', full_name='Other Judge', password='pass12345', role=self.judge_role)
        own = Hearing.objects.create(case=self.case_a, judge=self.judge, courtroom=self.courtroom,
                                     hearing_date=date(2026, 2, 1), hearing_time='09:00', created_by=self.registrar)
        Hearing.objects.create(case=self.case_b, judge=other_judge, courtroom=self.courtroom,
                               hearing_date=date(2026, 2, 2), hearing_time='09:00', created_by=self.registrar)
        self.client.force_authenticate(self.judge)
        response = self.client.get('/api/hearings/')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], own.id)
