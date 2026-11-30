from rest_framework import serializers

from accounts.models import User
from hearings.models import Hearing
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
    next_hearing = serializers.SerializerMethodField()
    assigned_judge_id = serializers.PrimaryKeyRelatedField(source='assigned_judge', read_only=True)
    participant_ids = serializers.PrimaryKeyRelatedField(
        source='participants', queryset=Party.objects.all(), many=True, write_only=True, required=False
    )

    class Meta:
        model = Case
        fields = [
            'id', 'case_number', 'case_type', 'title', 'description', 'filing_date', 'status',
            'assigned_judge_id', 'judge', 'courtroom', 'parties', 'next_hearing', 'participant_ids',
            'created_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'case_number', 'status', 'created_by', 'created_at', 'updated_at']

    def get_judge(self, obj):
        return obj.assigned_judge.full_name if obj.assigned_judge else 'Not yet assigned'

    def get_courtroom(self, obj):
        room = obj.courtroom
        return room.name if room else '—'

    def get_parties(self, obj):
        return [p.full_name for p in obj.participants.all()]

    def get_next_hearing(self, obj):
        hearing = obj.next_hearing
        if not hearing:
            return None
        return f'{hearing.hearing_date}T{hearing.hearing_time}'

    def create(self, validated_data):
        participants = validated_data.pop('participants', [])
        request = self.context['request']
        case_number = self._generate_case_number()
        case = Case.objects.create(case_number=case_number, created_by=request.user, **validated_data)
        if participants:
            case.participants.set(participants)
        CaseHistory.objects.create(
            case=case, user=request.user, action='Case registered',
            description=f'{case.case_number} was registered.',
        )
        return case

    @staticmethod
    def _generate_case_number():
        import datetime
        year = datetime.date.today().year
        seq = Case.objects.count() + 123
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
    assigned_judge_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(role__name='judge'))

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
