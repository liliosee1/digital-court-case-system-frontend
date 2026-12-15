from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.contrib.auth.tokens import default_token_generator
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import serializers, status, viewsets
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .emails import send_invite_email
from .models import Role, User
from .permissions import IsAdminRegistrar, IsAdminRegistrarJudge, IsAdministrator, LookupPermission, UserPermission
from .serializers import RegistrationSerializer, UserSerializer


class LoginRateThrottle(AnonRateThrottle):
    scope = 'login'


class PasswordResetRateThrottle(AnonRateThrottle):
    scope = 'password_reset'


class RegistrationRateThrottle(AnonRateThrottle):
    scope = 'register'


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = User.USERNAME_FIELD

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role_name
        token['full_name'] = user.full_name
        return token

    def validate(self, attrs):
        email = attrs.get(User.USERNAME_FIELD, '').strip().lower()
        try:
            candidate = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            candidate = None
        if candidate and candidate.check_password(attrs.get('password', '')) and candidate.approval_status in (User.PENDING, User.REJECTED):
            class AccountApprovalError(APIException):
                status_code = 403
            error = AccountApprovalError()
            if candidate.approval_status == User.PENDING:
                error.detail = {'detail': 'Your account is awaiting administrator approval.', 'code': 'account_pending'}
            else:
                error.detail = {'detail': 'Your account application was not approved. Please contact the court administrator.', 'code': 'account_rejected'}
            raise error
        data = super().validate(attrs)
        data['role'] = self.user.role_name
        data['full_name'] = self.user.full_name
        return data


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegistrationRateThrottle]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        try:
            with transaction.atomic():
                role, _ = Role.objects.get_or_create(name=values['requested_role'])
                user = User(full_name=values['full_name'], email=values['email'], phone=values['phone'],
                            requested_role=role, approval_status=User.PENDING, is_active=False,
                            is_staff=False, is_superuser=False, role=None)
                user.set_password(values['password'])
                user.save()
        except IntegrityError:
            return Response({'detail': 'An account or application with this email already exists.', 'errors': {'email': ['An account or application with this email already exists.']}}, status=400)
        return Response({'detail': 'Your application has been submitted and is awaiting administrator approval.', 'status': 'pending'}, status=201)


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({'id': request.user.id, 'full_name': request.user.full_name,
                         'email': request.user.email, 'role': request.user.role_name})


class AccountApplicationsView(APIView):
    permission_classes = [IsAdministrator]

    def _item(self, user):
        return {'id': user.id, 'full_name': user.full_name, 'email': user.email, 'phone': user.phone,
                'requested_role': user.requested_role.name if user.requested_role else None,
                'approval_status': user.approval_status, 'submitted_at': user.created_at,
                'reviewed_by': user.reviewed_by.full_name if user.reviewed_by else None,
                'reviewed_at': user.reviewed_at, 'rejection_reason': user.rejection_reason}

    def get(self, request, pk=None, action=None):
        qs = User.objects.filter(requested_role__isnull=False).select_related('requested_role', 'reviewed_by').order_by('-created_at')
        pending_count = qs.filter(approval_status=User.PENDING).count()
        if pk is not None:
            user = self._get_application(pk)
            return Response(self._item(user))
        state = request.query_params.get('status', 'pending')
        if state != 'all':
            if state not in ('pending', 'approved', 'rejected'):
                return Response({'detail': 'Invalid status filter.'}, status=400)
            qs = qs.filter(approval_status=state)
        if search := request.query_params.get('search'):
            qs = qs.filter(full_name__icontains=search) | qs.filter(email__icontains=search)
        page = self.paginate_queryset(qs)
        return Response({'results': [self._item(u) for u in page], 'count': qs.count(), 'pending_count': pending_count})

    def paginate_queryset(self, qs):
        from rest_framework.pagination import PageNumberPagination
        pager = PageNumberPagination(); pager.page_size = 20
        return pager.paginate_queryset(qs, self.request, view=self)

    def _get_application(self, pk):
        try:
            return User.objects.select_related('requested_role', 'reviewed_by').get(pk=pk, requested_role__isnull=False)
        except User.DoesNotExist:
            from rest_framework.exceptions import NotFound
            raise NotFound('Application not found.')

    def post(self, request, pk=None, action=None):
        reason = request.data.get('reason', '')
        if not isinstance(reason, str) or len(reason) > 500:
            return Response({'reason': ['Ensure this field has no more than 500 characters.']}, status=400)
        with transaction.atomic():
            try:
                applicant = User.objects.select_for_update().get(pk=pk, requested_role__isnull=False)
            except User.DoesNotExist:
                from rest_framework.exceptions import NotFound
                raise NotFound('Application not found.')
            if applicant.approval_status != User.PENDING:
                return Response({'detail': 'This application has already been reviewed.'}, status=409)
            applicant.reviewed_by = request.user
            applicant.reviewed_at = timezone.now()
            if action == 'approve':
                applicant.role = applicant.requested_role
                applicant.is_active = True
                applicant.approval_status = User.APPROVED
                applicant.rejection_reason = ''
            elif action == 'reject':
                applicant.role = None
                applicant.is_active = False
                applicant.approval_status = User.REJECTED
                applicant.rejection_reason = reason
            else:
                return Response({'detail': 'Invalid action.'}, status=404)
            applicant.save(update_fields=['role', 'is_active', 'approval_status', 'reviewed_by', 'reviewed_at', 'rejection_reason', 'updated_at'])
        return Response(self._item(applicant))


class JudgeLookup(APIView):
    permission_classes = [IsAdminRegistrar]
    def get(self, request):
        if request.user.role_name not in ('administrator', 'registrar') and not request.user.is_superuser:
            return Response(status=403)
        rows = User.objects.filter(role__name='judge', is_active=True, approval_status=User.APPROVED).values('id', 'full_name')
        return Response(list(rows))


class AdvocateLookup(APIView):
    permission_classes = [IsAdminRegistrar]
    def get(self, request):
        if request.user.role_name not in ('administrator', 'registrar') and not request.user.is_superuser:
            return Response(status=403)
        return Response(list(User.objects.filter(role__name='advocate', is_active=True, approval_status=User.APPROVED).values('id', 'full_name')))


class PartyLookup(APIView):
    permission_classes = [IsAdminRegistrar]
    def get(self, request):
        from parties.models import Party
        return Response(list(Party.objects.order_by('full_name').values('id', 'full_name', 'party_type')))


class CourtroomLookup(APIView):
    permission_classes = [IsAdminRegistrarJudge]
    def get(self, request):
        from courtrooms.models import Courtroom
        return Response(list(Courtroom.objects.order_by('name').values('id', 'name', 'status')))


class CaseLookup(APIView):
    permission_classes = [IsAdminRegistrarJudge]
    def get(self, request):
        from cases.models import Case
        return Response(list(Case.objects.exclude(status=Case.DECIDED).order_by('-created_at').values('id', 'case_number', 'title', 'status')))


class LogoutView(APIView):
    def post(self, request):
        refresh = request.data.get('refresh')
        if refresh:
            try:
                RefreshToken(refresh).blacklist()
            except TokenError:
                pass
        return Response(status=205)


class SetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetRateThrottle]

    def post(self, request):
        uid, token, password = request.data.get('uid'), request.data.get('token'), request.data.get('password')
        if not uid or not token or not password:
            return Response({'detail': 'uid, token and password are required.'}, status=400)
        if len(password) < 8:
            return Response({'detail': 'Password must be at least 8 characters.'}, status=400)
        try:
            user = User.objects.get(pk=urlsafe_base64_decode(uid).decode())
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            return Response({'detail': 'This link is invalid.'}, status=400)
        if not default_token_generator.check_token(user, token):
            return Response({'detail': 'This link is invalid or has expired.'}, status=400)
        user.set_password(password)
        user.save(update_fields=['password'])
        return Response({'detail': 'Password set successfully.'})


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [UserPermission]
    filter_backends = []

    def get_queryset(self):
        qs = User.objects.select_related('role').order_by('-created_at')
        params = self.request.query_params
        if role := params.get('role'):
            qs = qs.filter(role__name=role)
        if search := params.get('search'):
            qs = qs.filter(full_name__icontains=search) | qs.filter(email__icontains=search)
        return qs

    def perform_create(self, serializer):
        user = serializer.save()
        user.set_unusable_password()
        user.save(update_fields=['password'])
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_link = f'{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}'
        send_invite_email(user.email, user.full_name, reset_link)
