from rest_framework.test import APITestCase

from .models import Role, User


class AuthTests(APITestCase):
    def setUp(self):
        self.role = Role.objects.create(name=Role.REGISTRAR)
        self.user = User.objects.create_user(
            email='clerk@example.com', full_name='Test Clerk', password='correct-pass', role=self.role
        )

    def test_login_succeeds_with_correct_credentials(self):
        res = self.client.post('/api/auth/token/', {'email': 'clerk@example.com', 'password': 'correct-pass'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['role'], 'registrar')
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)

    def test_login_fails_with_wrong_password(self):
        res = self.client.post('/api/auth/token/', {'email': 'clerk@example.com', 'password': 'wrong'})
        self.assertEqual(res.status_code, 401)
        self.assertIn('detail', res.data)

    def test_logout_blacklists_refresh_token(self):
        login = self.client.post('/api/auth/token/', {'email': 'clerk@example.com', 'password': 'correct-pass'})
        refresh = login.data['refresh']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {login.data["access"]}')
        logout = self.client.post('/api/auth/logout/', {'refresh': refresh})
        self.assertEqual(logout.status_code, 205)
        refreshed = self.client.post('/api/auth/token/refresh/', {'refresh': refresh})
        self.assertEqual(refreshed.status_code, 401)

    def test_users_endpoint_requires_administrator(self):
        self.client.force_authenticate(self.user)
        res = self.client.get('/api/users/')
        self.assertEqual(res.status_code, 403)
