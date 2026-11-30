from django.conf import settings
from django.db import models

from cases.models import Case
from courtrooms.models import Courtroom


class Hearing(models.Model):
    SCHEDULED = 'Scheduled'
    ADJOURNED = 'Adjourned'
    COMPLETED = 'Completed'
    STATUS_CHOICES = [
        (SCHEDULED, 'Scheduled'),
        (ADJOURNED, 'Adjourned'),
        (COMPLETED, 'Completed'),
    ]

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='hearings')
    judge = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='hearings')
    courtroom = models.ForeignKey(Courtroom, on_delete=models.SET_NULL, null=True, related_name='hearings')
    hearing_date = models.DateField()
    hearing_time = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=SCHEDULED)
    notes = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_hearings')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['hearing_date', 'hearing_time']

    def __str__(self):
        return f'{self.case.case_number} @ {self.hearing_date} {self.hearing_time}'
