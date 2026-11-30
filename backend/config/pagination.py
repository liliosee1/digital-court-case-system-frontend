from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class DCCSPageNumberPagination(PageNumberPagination):
    page_size = 20
    page_query_param = 'page'

    def get_paginated_response(self, data):
        return Response({'results': data, 'count': self.page.paginator.count})
