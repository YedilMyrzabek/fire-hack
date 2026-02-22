import logging
from typing import Optional

from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

from config import settings

logger = logging.getLogger(__name__)

_client: Optional[Client] = None


def _get_client() -> Optional[Client]:
    global _client
    if settings.twilio_account_sid and settings.twilio_auth_token:
        if _client is None:
            _client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        return _client
    return None


async def send_sms(to: str, body: str) -> bool:
    client = _get_client()
    if client is None:
        logger.warning("Twilio not configured, SMS skipped")
        return False
    if not to or not to.startswith("+"):
        logger.warning("Invalid phone number: %s", to[:6] + "***")
        return False
    try:
        message = client.messages.create(
            to=to,
            from_=settings.twilio_from_number,
            body=body[:1600],
        )
        logger.info("SMS sent sid=%s to=%s", message.sid, to[:6] + "***")
        return True
    except TwilioRestException as e:
        logger.error("Twilio error code=%s msg=%s", e.code, e.msg)
        return False
    except Exception as e:
        logger.error("SMS failed: %s", e)
        return False


async def notify_manager(
    manager_phone: str,
    manager_name: str,
    ticket_id: str,
    ticket_type: str,
    priority: int,
    summary: str,
    office: str,
) -> bool:
    if priority < settings.sms_priority_threshold:
        return False

    emoji = "🔴 СРОЧНО" if priority >= 9 else "🟠 ВАЖНО"

    body = (
        f"{emoji} | FIRE System\n"
        f"Менеджер: {manager_name}\n"
        f"Офис: {office}\n"
        f"Тип: {ticket_type}\n"
        f"Приоритет: {priority}/10\n"
        f"Тикет: {ticket_id}\n"
        f"{summary[:200]}"
    )

    return await send_sms(manager_phone, body)
