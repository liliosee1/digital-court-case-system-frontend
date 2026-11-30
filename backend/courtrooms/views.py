from rest_framework import viewsets

from accounts.permissions import CourtroomPermission

from .models import Courtroom
from .serializers import CourtroomSerializer


class CourtroomViewSet(viewsets.ModelViewSet):
    serializer_class = CourtroomSerializer
    permission_classes = [CourtroomPermission]

    def get_queryset(self):
        qs = Courtroom.objects.order_by('name')
        if status := self.request.query_params.get('status'):
            qs = qs.filter(status=status)
        return qs
