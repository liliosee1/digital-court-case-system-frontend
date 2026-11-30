from django.db import models


class Party(models.Model):
    PARTY_TYPES = ['Plaintiff', 'Defendant', 'Petitioner', 'Respondent', 'Witness', 'Organisation']

    full_name = models.CharField(max_length=200)
    party_type = models.CharField(max_length=30)
    phone = models.CharField(max_length=30, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    address = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name
