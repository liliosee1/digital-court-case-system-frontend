from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from django.core.cache import cache
from unittest.mock import patch
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Role, User


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()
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


class RegistrationAndApprovalTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin_role, _ = Role.objects.get_or_create(name=Role.ADMINISTRATOR)
        self.registrar_role, _ = Role.objects.get_or_create(name=Role.REGISTRAR)
        self.registrar = User.objects.create_user(email='reviewer@example.com', full_name='Court Registrar', password='Password123', role=self.registrar_role)
        self.admin = User.objects.create_user(email='admin@example.com', full_name='Court Admin', password='Password123', role=self.admin_role)
        self.payload = {'full_name':'New Applicant','email':'applicant@example.com','phone':'+250 788-123-456',
                        'requested_role':'judge','password':'SecurePass123','confirm_password':'SecurePass123'}

    def test_registration_creates_inactive_pending_user_with_hashed_password(self):
        response = self.client.post('/api/auth/register/', self.payload)
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(email='applicant@example.com')
        self.assertEqual(user.approval_status, User.PENDING)
        self.assertFalse(user.is_active)
        self.assertIsNone(user.role)
        self.assertEqual(user.requested_role.name, Role.JUDGE)
        self.assertTrue(user.check_password('SecurePass123'))
        self.assertNotEqual(user.password, 'SecurePass123')

    def test_registration_rejects_disallowed_roles_duplicate_and_weak_password(self):
        for role in ('administrator', 'litigant', 'unknown'):
            response = self.client.post('/api/auth/register/', {**self.payload, 'requested_role':role})
            self.assertEqual(response.status_code, 400)
        self.client.post('/api/auth/register/', self.payload)
        duplicate = self.client.post('/api/auth/register/', {**self.payload, 'email':'APPLICANT@example.com'})
        self.assertEqual(duplicate.status_code, 400)
        weak = self.client.post('/api/auth/register/', {**self.payload, 'email':'weak@example.com', 'password':'password', 'confirm_password':'password'})
        self.assertEqual(weak.status_code, 400)
        bad_email = self.client.post('/api/auth/register/', {**self.payload, 'email':'not-an-email'})
        bad_phone = self.client.post('/api/auth/register/', {**self.payload, 'email':'bad-phone@example.com', 'phone':'123'})
        self.assertEqual(bad_email.status_code, 400)
        self.assertEqual(bad_phone.status_code, 400)

    def test_pending_login_reveals_status_only_after_correct_password(self):
        self.client.post('/api/auth/register/', self.payload)
        wrong = self.client.post('/api/auth/token/', {'email':self.payload['email'], 'password':'wrong-password'})
        self.assertEqual(wrong.status_code, 401)
        correct = self.client.post('/api/auth/token/', {'email':self.payload['email'], 'password':self.payload['password']})
        self.assertEqual(correct.status_code, 403)
        self.assertEqual(correct.data['code'], 'account_pending')

    def test_inactive_account_cannot_refresh_a_token(self):
        self.client.post('/api/auth/register/', self.payload)
        applicant = User.objects.get(email=self.payload['email'])
        refresh = str(RefreshToken.for_user(applicant))
        response = self.client.post('/api/auth/token/refresh/', {'refresh':refresh})
        self.assertEqual(response.status_code, 401)

    def test_admin_approval_activates_user_with_requested_role(self):
        self.client.post('/api/auth/register/', self.payload)
        applicant = User.objects.get(email=self.payload['email'])
        self.client.force_authenticate(self.admin)
        response = self.client.post(f'/api/account-applications/{applicant.id}/approve/', {})
        self.assertEqual(response.status_code, 200, response.data)
        applicant.refresh_from_db()
        self.assertEqual(applicant.approval_status, User.APPROVED)
        self.assertTrue(applicant.is_active)
        self.assertEqual(applicant.role.name, Role.JUDGE)
        self.assertEqual(applicant.reviewed_by, self.admin)
        self.assertIsNotNone(applicant.reviewed_at)
        login = self.client.post('/api/auth/token/', {'email':self.payload['email'], 'password':self.payload['password']})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data['role'], Role.JUDGE)
        self.assertEqual(self.client.post(f'/api/account-applications/{applicant.id}/approve/', {}).status_code, 409)

    def test_registration_ignores_privilege_fields(self):
        response = self.client.post('/api/auth/register/', {**self.payload, 'is_active':True, 'is_staff':True,
                                     'is_superuser':True, 'approval_status':'approved', 'role':'administrator'})
        self.assertEqual(response.status_code, 201, response.data)
        applicant = User.objects.get(email=self.payload['email'])
        self.assertFalse(applicant.is_active)
        self.assertFalse(applicant.is_staff)
        self.assertFalse(applicant.is_superuser)
        self.assertEqual(applicant.approval_status, User.PENDING)

    @patch('accounts.views.RegistrationRateThrottle.get_rate', return_value='1/hour')
    def test_registration_throttle_applies(self, _mock_get_rate):
        first = self.client.post('/api/auth/register/', self.payload)
        second = self.client.post('/api/auth/register/', {**self.payload, 'email':'another@example.com'})
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 429)

    def test_preexisting_and_admin_created_users_remain_approved(self):
        self.assertEqual(self.admin.approval_status, User.APPROVED)
        self.client.force_authenticate(self.admin)
        with patch('accounts.views.send_invite_email'):
            response = self.client.post('/api/users/', {'full_name':'Invited User','email':'invited@example.com',
                                      'phone':'0788000000','role':'registrar'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['approval_status'], User.APPROVED)

    def test_reject_keeps_user_inactive_and_repeat_review_conflicts(self):
        self.client.post('/api/auth/register/', self.payload)
        applicant = User.objects.get(email=self.payload['email'])
        self.client.force_authenticate(self.admin)
        response = self.client.post(f'/api/account-applications/{applicant.id}/reject/', {'reason':'Role requirements not met.'})
        self.assertEqual(response.status_code, 200, response.data)
        applicant.refresh_from_db()
        self.assertEqual(applicant.approval_status, User.REJECTED)
        self.assertFalse(applicant.is_active)
        self.assertIsNone(applicant.role)
        self.assertEqual(applicant.rejection_reason, 'Role requirements not met.')
        rejected_login = self.client.post('/api/auth/token/', {'email':self.payload['email'], 'password':self.payload['password']})
        self.assertEqual(rejected_login.status_code, 403)
        self.assertEqual(rejected_login.data['code'], 'account_rejected')
        self.assertEqual(self.client.post(f'/api/account-applications/{applicant.id}/approve/', {}).status_code, 409)
        self.assertEqual(self.client.get('/api/account-applications/?status=pending').data['count'], 0)

    def test_non_admin_cannot_review_applications(self):
        self.client.post('/api/auth/register/', self.payload)
        applicant = User.objects.get(email=self.payload['email'])
        self.client.force_authenticate(self.registrar)
        self.assertEqual(self.client.post(f'/api/account-applications/{applicant.id}/approve/', {}).status_code, 403)

    def test_anonymous_cannot_list_applications(self):
        self.assertEqual(self.client.get('/api/account-applications/').status_code, 401)

    def test_judge_lookup_excludes_pending_and_inactive_users(self):
        judge, _ = Role.objects.get_or_create(name=Role.JUDGE)
        active = User.objects.create_user(email='active-judge@example.com', full_name='Active Judge', password='Password123', role=judge)
        inactive = User.objects.create_user(email='inactive-judge@example.com', full_name='Inactive Judge', password='Password123', role=judge, is_active=False)
        self.client.force_authenticate(self.admin)
        response = self.client.get('/api/lookups/judges/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.data], [active.id])
