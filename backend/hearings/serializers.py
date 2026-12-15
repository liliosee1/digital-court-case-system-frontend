from django.db.models import Q
from rest_framework import serializers

from accounts.models import User
from cases.models import Case
from courtrooms.models import Courtroom

from .models import Hearing


class HearingSerializer(serializers.ModelSerializer):
    case_id = serializers.PrimaryKeyRelatedField(source='case', queryset=Case.objects.all())
    judge_id = serializers.PrimaryKeyRelatedField(
        source='judge', queryset=User.objects.filter(role__name='judge', is_active=True, approval_status='approved')
    )
    courtroom_id = serializers.PrimaryKeyRelatedField(source='courtroom', queryset=Courtroom.objects.all())
    case_number = serializers.CharField(source='case.case_number', read_only=True)
    case_title = serializers.CharField(source='case.title', read_only=True)
    judge = serializers.CharField(source='judge.full_name', read_only=True)
    courtroom_name = serializers.CharField(source='courtroom.name', read_only=True)

    class Meta:
        model = Hearing
        fields = [
            'id', 'case_id', 'case_number', 'case_title', 'judge_id', 'judge', 'courtroom_id', 'courtroom_name',
            'hearing_date', 'hearing_time', 'status', 'notes', 'created_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['courtroom'] = data.pop('courtroom_name')
        return data

    def validate(self, attrs):
        if attrs.get('status') == Hearing.ADJOURNED and not (self.initial_data.get('reason') or '').strip():
            raise serializers.ValidationError({'reason': 'A reason is required when adjourned.'})
        judge = attrs.get('judge')
        courtroom = attrs.get('courtroom')
        hearing_date = attrs.get('hearing_date')
        hearing_time = attrs.get('hearing_time')
        conflict = Hearing.objects.filter(hearing_date=hearing_date, hearing_time=hearing_time).filter(
            Q(judge=judge) | Q(courtroom=courtroom)
        )
        if self.instance:
            conflict = conflict.exclude(pk=self.instance.pk)
        if conflict.exists():
            raise serializers.ValidationError(
                'Scheduling conflict: this judge or courtroom already has a hearing at that time.'
            )
        return attrs

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        hearing = super().create(validated_data)
        case = hearing.case
        if case.status == Case.REGISTERED:
            case.status = Case.ASSIGNED
            case.save(update_fields=['status', 'updated_at'])
        return hearing
