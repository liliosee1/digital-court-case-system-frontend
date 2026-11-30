from rest_framework.routers import DefaultRouter

from .views import CourtroomViewSet

router = DefaultRouter()
router.register('courtrooms', CourtroomViewSet, basename='courtroom')

urlpatterns = router.urls
