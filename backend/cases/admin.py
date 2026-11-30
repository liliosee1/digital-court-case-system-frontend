from django.contrib import admin

from .models import Case, CaseHistory, CaseParticipant

admin.site.register(Case)
admin.site.register(CaseParticipant)
admin.site.register(CaseHistory)
