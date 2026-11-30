from rest_framework import serializers

from .models import Courtroom


class CourtroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Courtroom
        fields = ['id', 'name', 'location', 'capacity', 'status']
        read_only_fields = ['id']
