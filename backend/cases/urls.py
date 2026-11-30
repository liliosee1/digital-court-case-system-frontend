from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CaseViewSet, TrackCaseView

router = DefaultRouter()
router.register('cases', CaseViewSet, basename='case')

urlpatterns = router.urls + [
    path('track/<path:case_number>/', TrackCaseView.as_view(), name='track-case'),
]
