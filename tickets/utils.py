import logging
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_ticket_email(complaint, subject, message):
    if not getattr(settings, "TICKET_EMAIL_ENABLED", True):
        logger.info("Ticket email disabled by configuration")
        return False

    email = complaint.customer.email

    if not email:
        return False

    try:
        return bool(send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False
        ))
    except Exception:
        logger.exception("Ticket email delivery failed")
        return False