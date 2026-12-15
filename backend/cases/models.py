from django.conf import settings
from django.db import models
from django.utils import timezone

from parties.models import Party


class Case(models.Model):
    REGISTERED = 'Registered'
    ASSIGNED = 'Assigned'
    IN_HEARING = 'In hearing'
    ADJOURNED = 'Adjourned'
    DECIDED = 'Decided'
    STATUS_CHOICES = [
        (REGISTERED, 'Registered'),
        (ASSIGNED, 'Assigned'),
        (IN_HEARING, 'In hearing'),
        (ADJOURNED, 'Adjourned'),
        (DECIDED, 'Decided'),
    ]
    CASE_TYPES = ['Civil', 'Criminal', 'Family', 'Commercial']

    case_number = models.CharField(max_length=40, unique=True)
    case_type = models.CharField(max_length=30)
    title = models.CharField(max_length=255)
    description = models.TextField()
    filing_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=REGISTERED)
    assigned_judge = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_cases'
    )
    participants = models.ManyToManyField(Party, through='CaseParticipant', related_name='cases')
    advocates = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='advocate_cases')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_cases')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.case_number} - {self.title}'

    @property
    def next_hearing(self):
        from hearings.models import Hearing
        upcoming = (
            self.hearings.filter(status=Hearing.SCHEDULED, hearing_date__gte=timezone.localdate())
            .order_by('hearing_date', 'hearing_time')
            .first()
        )
        return upcoming

    @property
    def courtroom(self):
        hearing = self.next_hearing or self.hearings.order_by('-hearing_date', '-hearing_time').first()
        return hearing.courtroom if hearing else None


class CaseParticipant(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='case_participants')
    party = models.ForeignKey(Party, on_delete=models.CASCADE, related_name='case_participants')

    class Meta:
        unique_together = ('case', 'party')


class CaseHistory(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='history')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='case_history_entries')
    action = models.CharField(max_length=100)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'case history'

    def __str__(self):
        return f'{self.case.case_number} · {self.action}'
