from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import CasePermission

from .models import Case, CaseHistory
from .serializers import AssignJudgeSerializer, CaseHistorySerializer, CaseSerializer, CaseStatusUpdateSerializer


class CaseViewSet(viewsets.ModelViewSet):
    serializer_class = CaseSerializer
    permission_classes = [CasePermission]

    def get_queryset(self):
        qs = Case.objects.select_related('assigned_judge').prefetch_related('participants', 'hearings')
        params = self.request.query_params
        if self.request.user.role_name == 'advocate':
            qs = qs.filter(advocates=self.request.user)
        if self.request.user.role_name == 'judge' and params.get('mine') == 'true':
            qs = qs.filter(assigned_judge=self.request.user)
        if search := params.get('search'):
            qs = qs.filter(case_number__icontains=search) | qs.filter(title__icontains=search)
        if status := params.get('status'):
            qs = qs.filter(status=status)
        if case_type := params.get('type'):
            qs = qs.filter(case_type=case_type)
        if judge_id := params.get('assigned_judge') or params.get('judge_id'):
            qs = qs.filter(assigned_judge_id=judge_id)
        elif judge := params.get('judge'):
            qs = qs.filter(assigned_judge__full_name=judge)
        return qs.order_by('-created_at')

    @action(detail=True, methods=['patch'], url_path='status')
    def update_status(self, request, pk=None):
        case = self.get_object()
        serializer = CaseStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(case=case, user=request.user)
        return Response(CaseSerializer(case, context={'request': request}).data)

    @action(detail=True, methods=['post'], url_path='assign-judge')
    def assign_judge(self, request, pk=None):
        case = self.get_object()
        serializer = AssignJudgeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(case=case, user=request.user)
        return Response(CaseSerializer(case, context={'request': request}).data)

    @action(detail=True, methods=['get'], url_path='history')
    def history(self, request, pk=None):
        case = self.get_object()
        items = CaseHistory.objects.filter(case=case).order_by('-created_at')
        return Response(CaseHistorySerializer(items, many=True).data)


class TrackCaseView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, case_number):
        try:
            case = Case.objects.select_related('assigned_judge').prefetch_related('hearings').get(
                case_number__iexact=case_number
            )
        except Case.DoesNotExist:
            return Response({'detail': 'No case was found with that number. Please check and try again.'}, status=404)
        return Response(CaseSerializer(case, context={'request': request}).data)
