from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AccountApplicationsView, AdvocateLookup, CaseLookup, CourtroomLookup, CurrentUserView, JudgeLookup, PartyLookup, RegisterView, UserViewSet

router = DefaultRouter()
router.register('users', UserViewSet, basename='user')

urlpatterns = router.urls + [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/me/', CurrentUserView.as_view(), name='current-user'),
    path('account-applications/', AccountApplicationsView.as_view(), name='account-applications'),
    path('account-applications/<int:pk>/', AccountApplicationsView.as_view(), name='account-application-detail'),
    path('account-applications/<int:pk>/approve/', AccountApplicationsView.as_view(), {'action': 'approve'}, name='account-application-approve'),
    path('account-applications/<int:pk>/reject/', AccountApplicationsView.as_view(), {'action': 'reject'}, name='account-application-reject'),
    path('lookups/judges/', JudgeLookup.as_view(), name='lookup-judges'),
    path('lookups/advocates/', AdvocateLookup.as_view(), name='lookup-advocates'),
    path('lookups/parties/', PartyLookup.as_view(), name='lookup-parties'),
    path('lookups/courtrooms/', CourtroomLookup.as_view(), name='lookup-courtrooms'),
    path('lookups/cases/', CaseLookup.as_view(), name='lookup-cases'),
]
