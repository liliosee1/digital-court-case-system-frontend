from rest_framework import viewsets

from accounts.permissions import PartyPermission

from .models import Party
from .serializers import PartySerializer


class PartyViewSet(viewsets.ModelViewSet):
    serializer_class = PartySerializer
    permission_classes = [PartyPermission]

    def get_queryset(self):
        qs = Party.objects.order_by('-created_at')
        if search := self.request.query_params.get('search'):
            qs = qs.filter(full_name__icontains=search)
        return qs
