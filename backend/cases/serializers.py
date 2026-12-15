import re
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from accounts.models import User
from parties.models import Party

from .models import Case, CaseHistory


class CaseHistorySerializer(serializers.ModelSerializer):
    case_id = serializers.IntegerField(read_only=True)
    user_id = serializers.IntegerField(read_only=True)
    user = serializers.CharField(source='user.full_name', default=None, read_only=True)

    class Meta:
        model = CaseHistory
        fields = ['id', 'case_id', 'user_id', 'action', 'description', 'created_at', 'user']


class CaseSerializer(serializers.ModelSerializer):
    judge = serializers.SerializerMethodField()
    courtroom = serializers.SerializerMethodField()
    parties = serializers.SerializerMethodField()
    party_details = serializers.SerializerMethodField()
    next_hearing = serializers.SerializerMethodField()
    assigned_judge_id = serializers.PrimaryKeyRelatedField(source='assigned_judge', read_only=True)
    participant_ids = serializers.PrimaryKeyRelatedField(
        source='participants', queryset=Party.objects.all(), many=True, write_only=True, required=False
    )
    advocate_ids = serializers.PrimaryKeyRelatedField(source='advocates', queryset=User.objects.filter(role__name='advocate', is_active=True, approval_status='approved'), many=True, write_only=True, required=False)
    current_advocate_ids = serializers.PrimaryKeyRelatedField(source='advocates', many=True, read_only=True)

    class Meta:
        model = Case
        fields = [
            'id', 'case_number', 'case_type', 'title', 'description', 'filing_date', 'status',
            'assigned_judge_id', 'judge', 'courtroom', 'parties', 'party_details', 'next_hearing', 'participant_ids', 'advocate_ids', 'current_advocate_ids',
            'created_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'case_number', 'status', 'created_by', 'created_at', 'updated_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            data.pop('current_advocate_ids', None)
        return data

    def get_judge(self, obj):
        return obj.assigned_judge.full_name if obj.assigned_judge else 'Not yet assigned'

    def get_courtroom(self, obj):
        room = obj.courtroom
        return room.name if room else '—'

    def get_parties(self, obj):
        return [p.full_name for p in obj.participants.all()]

    def get_party_details(self, obj):
        return [{'id': p.id, 'full_name': p.full_name, 'party_type': p.party_type} for p in obj.participants.all()]

    def get_next_hearing(self, obj):
        hearing = obj.next_hearing
        if not hearing:
            return None
        return f'{hearing.hearing_date}T{hearing.hearing_time}'

    def create(self, validated_data):
        participants = validated_data.pop('participants', [])
        advocates = validated_data.pop('advocates', [])
        request = self.context['request']
        with transaction.atomic():
            for attempt in range(5):
                try:
                    with transaction.atomic():
                        case = Case.objects.create(case_number=self._generate_case_number(), created_by=request.user, **validated_data)
                    break
                except IntegrityError:
                    if attempt == 4:
                        raise
            case.participants.set(participants)
            case.advocates.set(advocates)
            CaseHistory.objects.create(case=case, user=request.user, action='Case registered', description=f'{case.case_number} was registered.')
        return case

    def update(self, instance, validated_data):
        participants = validated_data.pop('participants', None)
        advocates = validated_data.pop('advocates', None)
        case = super().update(instance, validated_data)
        if participants is not None:
            case.participants.set(participants)
        if advocates is not None:
            case.advocates.set(advocates)
        CaseHistory.objects.create(case=case, user=self.context['request'].user, action='Case updated', description='Case details were updated.')
        return case

    @staticmethod
    def _generate_case_number():
        year = timezone.localdate().year
        seqs = []
        for number in Case.objects.values_list('case_number', flat=True):
            match = re.fullmatch(r'RC\s+(\d+)/' + str(year), number.strip(), re.IGNORECASE)
            if match:
                seqs.append(int(match.group(1)))
        seq = max(seqs) + 1 if seqs else (123 if not Case.objects.exists() else 1)
        return f'RC {seq:05d}/{year}'


class CaseStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Case.STATUS_CHOICES)
    reason = serializers.CharField(min_length=5)

    def save(self, case, user):
        case.status = self.validated_data['status']
        case.save(update_fields=['status', 'updated_at'])
        CaseHistory.objects.create(
            case=case, user=user, action='Status updated', description=self.validated_data['reason'],
        )
        return case


class AssignJudgeSerializer(serializers.Serializer):
    assigned_judge_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(role__name='judge', is_active=True, approval_status='approved'))

    def save(self, case, user):
        judge = self.validated_data['assigned_judge_id']
        case.assigned_judge = judge
        if case.status == Case.REGISTERED:
            case.status = Case.ASSIGNED
        case.save(update_fields=['assigned_judge', 'status', 'updated_at'])
        CaseHistory.objects.create(
            case=case, user=user, action='Judge assigned',
            description=f'{judge.full_name} was assigned to this matter.',
        )
        return case
