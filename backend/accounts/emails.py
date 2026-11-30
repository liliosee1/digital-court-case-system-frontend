import json
import logging
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


def send_invite_email(to_email: str, full_name: str, reset_link: str) -> None:
    if not settings.RESEND_API_KEY:
        logger.warning(
            'RESEND_API_KEY not configured; skipping invite email to %s. Set-password link: %s',
            to_email, reset_link,
        )
        return
    payload = json.dumps({
        'from': settings.RESEND_FROM_EMAIL,
        'to': [to_email],
        'subject': 'Set up your DCCS account',
        'html': (
            f'<p>Hello {full_name},</p>'
            '<p>An account was created for you on the Digital Court Case Tracking '
            'and Scheduling System (Gasabo Primary Court).</p>'
            f'<p><a href="{reset_link}">Set your password</a> to activate your account.</p>'
            '<p>If you did not expect this, you can ignore this email.</p>'
        ),
    }).encode()
    request = urllib.request.Request(
        'https://api.resend.com/emails',
        data=payload,
        method='POST',
        headers={
            'Authorization': f'Bearer {settings.RESEND_API_KEY}',
            'Content-Type': 'application/json',
        },
    )
    try:
        urllib.request.urlopen(request, timeout=10)
    except Exception:
        logger.exception('Failed to send invite email to %s', to_email)
