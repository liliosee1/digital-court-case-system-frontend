from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import ReportPermission
from cases.models import Case
from hearings.models import Hearing


class ReportSummaryView(APIView):
    permission_classes = [ReportPermission]

    def get(self, request):
        today = timezone.localdate()
        week_end = today + timedelta(days=7)
        total_cases = Case.objects.count()
        active_cases = Case.objects.exclude(status=Case.DECIDED).count()
        assigned_cases = Case.objects.filter(status=Case.ASSIGNED).count()
        adjourned_cases = Case.objects.filter(status=Case.ADJOURNED).count()
        decided_cases = Case.objects.filter(status=Case.DECIDED).count()
        hearings_this_week = Hearing.objects.filter(
            hearing_date__gte=today, hearing_date__lte=week_end, status=Hearing.SCHEDULED
        ).count()

        monthly_rows = (
            Case.objects.annotate(month=TruncMonth('filing_date'))
            .values('month')
            .annotate(total=Count('id'))
            .order_by('month')[:12]
        )
        monthly = [row['total'] for row in monthly_rows]

        return Response({
            'total_cases': total_cases,
            'active_cases': active_cases,
            'assigned_cases': assigned_cases,
            'adjourned_cases': adjourned_cases,
            'hearings_this_week': hearings_this_week,
            'decided_cases': decided_cases,
            'monthly': monthly,
        })
