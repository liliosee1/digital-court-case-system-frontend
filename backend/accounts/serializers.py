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
    full_name = serializers.CharField(trim_whitespace=True, error_messages={'blank': 'Full name must contain at least 2 characters.', 'required': 'Full name must contain at least 2 characters.'})
    email = serializers.EmailField(error_messages={'invalid': 'Enter a valid email address.', 'blank': 'Enter a valid email address.', 'required': 'Enter a valid email address.'})
    phone = serializers.CharField(max_length=30, error_messages={'invalid': 'Enter a valid phone number using digits only.', 'blank': 'Enter a valid phone number using digits only.', 'required': 'Enter a valid phone number using digits only.'})
    requested_role = serializers.ChoiceField(choices=['judge', 'registrar', 'advocate'], error_messages={'required': 'Select a role.', 'invalid_choice': 'Select a role.'})
    password = serializers.CharField(write_only=True, trim_whitespace=False, error_messages={'required': 'Password must be at least 8 characters.'})
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False, error_messages={'required': 'Confirm your password.'})

    def validate_full_name(self, value):
        value = value.strip()
        allowed_separators = set(" '-.")
        if not any(character.isalpha() for character in value) or any(
            not character.isalpha() and character not in allowed_separators for character in value
        ):
            raise serializers.ValidationError('Full name must contain letters only. Numbers are not allowed.')
        if len(value) < 2:
            raise serializers.ValidationError('Full name must contain at least 2 characters.')
        if len(value) > 150:
            raise serializers.ValidationError('Full name must contain no more than 150 characters.')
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
        if not re.fullmatch(r'[0-9]{9,15}', value):
            raise serializers.ValidationError('Enter a valid phone number using digits only.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        password_errors = []
        if len(attrs['password']) < 8:
            password_errors.append('Password must be at least 8 characters.')
        if not any(character.isalpha() for character in attrs['password']):
            password_errors.append('Password must include at least one letter.')
        if not re.search(r'[0-9]', attrs['password']):
            password_errors.append('Password must include at least one number.')
        if password_errors:
            raise serializers.ValidationError({'password': password_errors})
        candidate = User(full_name=attrs['full_name'], email=attrs['email'])
        try:
            validate_password(attrs['password'], candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})
        return attrs
