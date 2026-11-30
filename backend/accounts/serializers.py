from rest_framework import serializers

from .models import Role, User


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SlugRelatedField(slug_field='name', queryset=Role.objects.all())
    role_id = serializers.IntegerField(source='role.id', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'full_name', 'email', 'phone', 'role', 'role_id', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
