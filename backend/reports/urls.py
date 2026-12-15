from django.urls import path

from .views import DashboardSummaryView, ReportSummaryView

urlpatterns = [
    path('reports/summary/', ReportSummaryView.as_view(), name='report-summary'),
    path('dashboard/summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
]
