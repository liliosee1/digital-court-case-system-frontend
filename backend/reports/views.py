from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import BasePermission
from django.utils.cache import patch_cache_control

from accounts.permissions import ReportPermission
from cases.models import Case
from hearings.models import Hearing
from accounts.models import User
from cases.models import CaseHistory


class DashboardPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and
                    (request.user.is_superuser or request.user.role_name in ('administrator', 'registrar')))


class DashboardSummaryView(APIView):
    permission_classes = [DashboardPermission]

    def get(self, request):
        today = timezone.localdate()
        week_end = today + timedelta(days=7)
        by_status = {key: Case.objects.filter(status=key).count() for key, _ in Case.STATUS_CHOICES}
        upcoming_qs = Hearing.objects.filter(status=Hearing.SCHEDULED, hearing_date__gte=today).select_related('case', 'courtroom', 'judge').order_by('hearing_date', 'hearing_time')
        upcoming = [{'id': h.id, 'case_id': h.case_id, 'case_number': h.case.case_number,
                     'hearing_date': h.hearing_date, 'hearing_time': h.hearing_time,
                     'courtroom': h.courtroom.name if h.courtroom else None,
                     'judge': h.judge.full_name if h.judge else None, 'status': h.status} for h in upcoming_qs[:5]]
        month_start = (today.replace(day=1) - timedelta(days=335)).replace(day=1)
        month_counts = {}
        for filed in Case.objects.filter(filing_date__gte=month_start).values_list('filing_date', flat=True):
            key = filed.strftime('%Y-%m')
            month_counts[key] = month_counts.get(key, 0) + 1
        months, cursor = [], month_start
        for _ in range(12):
            key = cursor.strftime('%Y-%m')
            months.append({'month': key, 'count': month_counts.get(key, 0)})
            cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        data = {
            'cases': {'total': Case.objects.count(), 'by_status': by_status,
                      'pending': by_status.get(Case.REGISTERED, 0),
                      'active': sum(by_status.get(s, 0) for s in (Case.ASSIGNED, Case.IN_HEARING, Case.ADJOURNED)),
                      'closed': by_status.get(Case.DECIDED, 0),
                      'with_judge': Case.objects.filter(assigned_judge__isnull=False).count()},
            'hearings': {'upcoming_count': upcoming_qs.count(),
                         'this_week': upcoming_qs.filter(hearing_date__lte=week_end).count(), 'upcoming': upcoming},
            'recent_activity': [{'case_id': h.case_id, 'case_number': h.case.case_number, 'action': h.action,
                                 'description': h.description, 'user': h.user.full_name if h.user else None,
                                 'created_at': h.created_at}
                                for h in CaseHistory.objects.select_related('case', 'user').order_by('-created_at')[:8]],
            'monthly': months,
        }
        if request.user.is_superuser or request.user.role_name == 'administrator':
            approved = User.objects.filter(approval_status=User.APPROVED)
            data['users'] = {'total': approved.count(), 'judges': approved.filter(role__name='judge').count(),
                             'advocates': approved.filter(role__name='advocate').count(),
                             'registrars': approved.filter(role__name='registrar').count(),
                             'pending_applications': User.objects.filter(approval_status=User.PENDING, requested_role__isnull=False).count()}
        response = Response(data)
        patch_cache_control(response, no_store=True)
        return response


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

        month_start = (today.replace(day=1) - timedelta(days=335)).replace(day=1)
        monthly_rows = (
            Case.objects.annotate(month=TruncMonth('filing_date'))
            .filter(filing_date__gte=month_start)
            .values('month')
            .annotate(total=Count('id'))
            .order_by('month')
        )
        counts = {row['month'].strftime('%Y-%m'): row['total'] for row in monthly_rows}
        monthly, cursor = [], month_start
        for _ in range(12):
            monthly.append(counts.get(cursor.strftime('%Y-%m'), 0))
            cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)

        return Response({
            'total_cases': total_cases,
            'active_cases': active_cases,
            'assigned_cases': assigned_cases,
            'adjourned_cases': adjourned_cases,
            'hearings_this_week': hearings_this_week,
            'decided_cases': decided_cases,
            'monthly': monthly,
        })
