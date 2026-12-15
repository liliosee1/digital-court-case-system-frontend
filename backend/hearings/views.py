from rest_framework import viewsets

from accounts.permissions import HearingPermission

from .models import Hearing
from .serializers import HearingSerializer


class HearingViewSet(viewsets.ModelViewSet):
    serializer_class = HearingSerializer
    permission_classes = [HearingPermission]

    def get_queryset(self):
        qs = Hearing.objects.select_related('case', 'judge', 'courtroom')
        params = self.request.query_params
        role = self.request.user.role_name
        if role == 'judge':
            qs = qs.filter(judge=self.request.user)
        elif role == 'advocate':
            qs = qs.filter(case__advocates=self.request.user)
        if case := params.get('case'):
            qs = qs.filter(case_id=case)
        if judge := params.get('judge'):
            qs = qs.filter(judge_id=judge)
        if date_from := params.get('date_from'):
            qs = qs.filter(hearing_date__gte=date_from)
        if date_to := params.get('date_to'):
            qs = qs.filter(hearing_date__lte=date_to)
        if status := params.get('status'):
            qs = qs.filter(status=status)
        return qs.order_by('hearing_date', 'hearing_time')
