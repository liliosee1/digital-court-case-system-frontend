from rest_framework.views import exception_handler


def dccs_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response
    if 'detail' not in response.data:
        parts = []
        for field, errors in response.data.items():
            messages = errors if isinstance(errors, list) else [errors]
            for message in messages:
                parts.append(f'{field}: {message}' if field != 'non_field_errors' else str(message))
        response.data = {'detail': ' '.join(parts) or 'Invalid request.', 'errors': response.data}
    return response
