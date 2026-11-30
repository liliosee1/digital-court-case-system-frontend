from rest_framework import serializers

from .models import Party


class PartySerializer(serializers.ModelSerializer):
    class Meta:
        model = Party
        fields = ['id', 'full_name', 'party_type', 'phone', 'email', 'address', 'created_at']
        read_only_fields = ['id', 'created_at']
