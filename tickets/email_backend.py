import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class BrevoEmailBackend(BaseEmailBackend):

    def send_messages(self, email_messages):
        sent = 0

        for message in email_messages or []:
            if not message.recipients():
                continue

            try:
                if not settings.BREVO_API_KEY or not settings.BREVO_SENDER_EMAIL:
                    raise ValueError("Brevo configuration missing")

                if (
                    len(message.to) != 1
                    or message.cc
                    or message.bcc
                    or message.attachments
                ):
                    raise ValueError("Unsupported email format")

                payload = {
                    "sender": {
                        "name": "ResolveX",
                        "email": settings.BREVO_SENDER_EMAIL
                    },
                    "to": [{"email": message.to[0]}],
                    "subject": message.subject,
                    "textContent": message.body
                }

                for content, mimetype in getattr(message, "alternatives", []):
                    if mimetype == "text/html":
                        payload["htmlContent"] = content

                request = Request(
                    "https://api.brevo.com/v3/smtp/email",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "api-key": settings.BREVO_API_KEY,
                        "Content-Type": "application/json",
                        "Accept": "application/json"
                    },
                    method="POST"
                )

                with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
                    if response.status in (200, 201, 202):
                        sent += 1

            except HTTPError as error:
                if not self.fail_silently:
                    raise RuntimeError(
                        f"Brevo HTTP error: {error.code}"
                    ) from None

            except Exception:
                if not self.fail_silently:
                    raise

        return sent