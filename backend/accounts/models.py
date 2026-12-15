from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class Role(models.Model):
    ADMINISTRATOR = 'administrator'
    REGISTRAR = 'registrar'
    JUDGE = 'judge'
    ADVOCATE = 'advocate'
    LITIGANT = 'litigant'
    NAME_CHOICES = [
        (ADMINISTRATOR, 'Administrator'),
        (REGISTRAR, 'Registrar'),
        (JUDGE, 'Judge'),
        (ADVOCATE, 'Advocate'),
        (LITIGANT, 'Litigant'),
    ]

    name = models.CharField(max_length=20, choices=NAME_CHOICES, unique=True)

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, full_name, password=None, role=None, **extra_fields):
        if not email:
            raise ValueError('Users must have an email address')
        user = self.model(email=self.normalize_email(email), full_name=full_name, role=role, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        role, _ = Role.objects.get_or_create(name=Role.ADMINISTRATOR)
        return self.create_user(email, full_name, password, role=role, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    APPROVAL_CHOICES = [(PENDING, 'Pending'), (APPROVED, 'Approved'), (REJECTED, 'Rejected')]
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True, default='')
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name='users', null=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approval_status = models.CharField(max_length=10, choices=APPROVAL_CHOICES, default=APPROVED, db_index=True)
    requested_role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    reviewed_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True, default='')

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    def __str__(self):
        return f'{self.full_name} <{self.email}>'

    @property
    def role_name(self):
        return self.role.name if self.role else None
