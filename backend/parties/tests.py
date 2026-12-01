from rest_framework.test import APITestCase

from accounts.models import Role, User

from .models import Party


class PartyTests(APITestCase):
    def setUp(self):
        self.registrar_role = Role.objects.create(name=Role.REGISTRAR)
        self.advocate_role = Role.objects.create(name=Role.ADVOCATE)
        self.registrar = User.objects.create_user(
            email='registrar@example.com', full_name='Reg Istrar', password='pass12345', role=self.registrar_role
        )
        self.advocate = User.objects.create_user(
            email='advocate@example.com', full_name='Advo Cate', password='pass12345', role=self.advocate_role
        )

    def test_registrar_can_list_and_create_parties(self):
        Party.objects.create(full_name='Party A', party_type='Individual')
        self.client.force_authenticate(self.registrar)
        res = self.client.get('/api/parties/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['count'], 1)
        res = self.client.post('/api/parties/', {'full_name': 'Party B', 'party_type': 'Individual'})
        self.assertEqual(res.status_code, 201, res.data)

    def test_advocate_cannot_access_parties(self):
        self.client.force_authenticate(self.advocate)
        res = self.client.get('/api/parties/')
        self.assertEqual(res.status_code, 403)
