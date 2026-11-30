from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import EmailTokenObtainPairView, LogoutView, SetPasswordView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/token/', EmailTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/auth/set-password/', SetPasswordView.as_view(), name='set_password'),
    path('api/', include('accounts.urls')),
    path('api/', include('parties.urls')),
    path('api/', include('courtrooms.urls')),
    path('api/', include('cases.urls')),
    path('api/', include('hearings.urls')),
    path('api/', include('reports.urls')),
]
