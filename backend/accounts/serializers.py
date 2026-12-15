import re
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Role, User


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SlugRelatedField(slug_field='name', queryset=Role.objects.all())
    role_id = serializers.IntegerField(source='role.id', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'full_name', 'email', 'phone', 'role', 'role_id', 'approval_status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'approval_status', 'created_at', 'updated_at']


class RegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(min_length=2, max_length=150, trim_whitespace=True)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30)
    requested_role = serializers.ChoiceField(choices=['judge', 'registrar', 'advocate'])
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('Enter at least 2 characters.')
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('An account or application with this email already exists.')
        return value

    def validate_phone(self, value):
        value = value.strip().replace(' ', '').replace('-', '')
        if value.startswith('+'):
            value = value[1:]
        if not re.fullmatch(r'\d{9,15}', value):
            raise serializers.ValidationError('Enter a phone number with 9 to 15 digits.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        if len(attrs['password']) < 8 or not re.search(r'[A-Za-z]', attrs['password']) or not re.search(r'\d', attrs['password']):
            raise serializers.ValidationError({'password': 'Use at least 8 characters with a letter and a number.'})
        candidate = User(full_name=attrs['full_name'], email=attrs['email'])
        try:
            validate_password(attrs['password'], candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})
        return attrs
