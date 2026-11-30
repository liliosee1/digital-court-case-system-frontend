from django.urls import path

from .views import ReportSummaryView

urlpatterns = [
    path('reports/summary/', ReportSummaryView.as_view(), name='report-summary'),
]
