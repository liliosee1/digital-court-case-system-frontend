from rest_framework.test import APITestCase

from accounts.models import Role, User

from .models import Courtroom


class CourtroomTests(APITestCase):
    def setUp(self):
        self.admin_role = Role.objects.create(name=Role.ADMINISTRATOR)
        self.registrar_role = Role.objects.create(name=Role.REGISTRAR)
        self.admin = User.objects.create_user(
            email='admin@example.com', full_name='Admin Istrator', password='pass12345', role=self.admin_role
        )
        self.registrar = User.objects.create_user(
            email='registrar@example.com', full_name='Reg Istrar', password='pass12345', role=self.registrar_role
        )

    def test_administrator_can_list_and_create_courtrooms(self):
        Courtroom.objects.create(name='Courtroom 1', location='Ground floor', capacity=40)
        self.client.force_authenticate(self.admin)
        res = self.client.get('/api/courtrooms/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['count'], 1)
        res = self.client.post('/api/courtrooms/', {'name': 'Courtroom 2', 'location': 'First floor', 'capacity': 30})
        self.assertEqual(res.status_code, 201, res.data)

    def test_registrar_cannot_access_courtrooms(self):
        self.client.force_authenticate(self.registrar)
        res = self.client.get('/api/courtrooms/')
        self.assertEqual(res.status_code, 403)
