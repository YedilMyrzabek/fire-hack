import asyncio
import logging
import time
from typing import Optional

from cache import get_cached, set_cached
from config import settings
from embeddings import check_duplicate
from geocoding import geocode
from models import AnalyzeResponse, TicketRequest
from nlp import analyze_text
from sms import notify_manager
from vision import analyze_images

logger = logging.getLogger(__name__)

# Сегменты в порядке приоритета (для batch-сортировки)
_SEGMENT_PRIORITY: dict[str, int] = {"VIP": 0, "Priority": 1, "Mass": 2}


def _compute_required_skills(ticket_type: str, language: str, segment: str) -> list[str]:
    """
    Детерминированно вычисляет список навыков менеджера по ТЗ §3.2.2:
    - VIP / Priority сегмент → нужен навык "VIP"
    - Язык KZ → нужен навык "KZ"
    - Язык ENG → нужен навык "ENG"
    """
    skills: list[str] = []
    if segment in ("VIP", "Priority"):
        skills.append("VIP")
    if language == "KZ":
        skills.append("KZ")
    elif language == "ENG":
        skills.append("ENG")
    return skills


def _compute_manager_tier(ticket_type: str, priority: int) -> Optional[str]:
    """
    Определяет минимальную должность менеджера по ТЗ §3.2.2:
    - "Смена данных" → строго Глав спец
    - priority >= 8 (блокировки VIP, мошенничество, претензии) → Ведущий спец
    - Всё остальное → нет ограничения (Спец достаточно)
    """
    if ticket_type == "Смена данных":
        return "Глав спец"
    if priority >= 8:
        return "Ведущий спец"
    return None


async def process_ticket(ticket: TicketRequest) -> AnalyzeResponse:
    ticket_dict = ticket.model_dump()

    try:
        cached = await get_cached(ticket_dict)
        if cached:
            logger.debug("Cache hit ticketId=%s", ticket.ticketId)
            # Обновляем ticketId но сохраняем все поля кеша
            return cached.model_copy(update={"ticketId": ticket.ticketId})

        start = time.perf_counter()

        # Гео-кодинг и анализ изображений — параллельно
        geo, (image_context, vision_entities) = await asyncio.gather(
            geocode(ticket.address),
            analyze_images(ticket.attachments or []),
        )

        # NLP-анализ (после изображений — контекст уже готов)
        nlp = await analyze_text(ticket.description, ticket.segment, image_context)

        # Проверка дубликата — параллельно с остальной логикой не нужна
        # (embeddings вызывается после NLP чтобы не замедлять критический путь)
        is_duplicate, duplicate_of = await check_duplicate(
            ticket_id=ticket.ticketId,
            description=ticket.description,
        )

        elapsed = time.perf_counter() - start

        if elapsed > 8.0:
            logger.warning("Slow processing ticketId=%s elapsed=%.2fs", ticket.ticketId, elapsed)

        # Мёрж vision-сущностей в NLP-сущности:
        # vision wins for image-specific fields (orderIds, tickers, errorCode, rejectionReason)
        # NLP wins for text-derived fields (amount, deadline, product, transactionId)
        entities = nlp["entities"]
        if vision_entities.get("orderIds") and not entities.get("orderIds"):
            entities["orderIds"] = vision_entities["orderIds"]
        if vision_entities.get("tickers") and not entities.get("tickers"):
            entities["tickers"] = vision_entities["tickers"]
        if vision_entities.get("errorCode") and not entities.get("errorCode"):
            entities["errorCode"] = vision_entities["errorCode"]
        if vision_entities.get("rejectionReason") and not entities.get("rejectionReason"):
            entities["rejectionReason"] = vision_entities["rejectionReason"]
        # amount: prefer NLP text extraction, fallback to first vision amount
        if not entities.get("amount") and vision_entities.get("amounts"):
            entities["amount"] = vision_entities["amounts"][0]

        # Вычисляем routing hints детерминированно (не через LLM)
        required_skills = _compute_required_skills(
            ticket_type=nlp["type"],
            language=nlp["language"],
            segment=ticket.segment,
        )
        required_tier = _compute_manager_tier(
            ticket_type=nlp["type"],
            priority=nlp["priority"],
        )

        # Офис для SMS — приоритет nearestOffice над normalizedCity
        nearest_office = geo.nearestOffice or geo.normalizedCity or "Неизвестно"

        response = AnalyzeResponse(
            ticketId=ticket.ticketId,
            type=nlp["type"],
            sentiment=nlp["sentiment"],
            priority=nlp["priority"],
            language=nlp["language"],
            summary=nlp["summary"],
            geo=geo,
            # Routing hints
            requiredSkills=required_skills,
            requiredManagerTier=required_tier,
            # NLP quality signals
            confidence=nlp["confidence"],
            escalationRisk=nlp["escalationRisk"],
            entities=nlp["entities"],
            # Deduplication
            isDuplicate=is_duplicate,
            duplicateOf=duplicate_of,
        )

        await set_cached(ticket_dict, response)

        # SMS для срочных тикетов (только если не дубликат)
        if response.priority >= settings.sms_priority_threshold and not is_duplicate:
            manager_phone = getattr(ticket, "managerPhone", None)
            manager_name = getattr(ticket, "managerName", None)

            if manager_phone and manager_name:
                await notify_manager(
                    manager_phone=manager_phone,
                    manager_name=manager_name,
                    ticket_id=ticket.ticketId,
                    ticket_type=response.type,
                    priority=response.priority,
                    summary=response.summary,
                    office=nearest_office,
                )

        logger.info(
            "ticket processed",
            extra={
                "ticketId": ticket.ticketId,
                "type": nlp["type"],
                "priority": nlp["priority"],
                "language": nlp["language"],
                "segment": ticket.segment,
                "requiredSkills": required_skills,
                "requiredManagerTier": required_tier,
                "confidence": nlp["confidence"],
                "escalationRisk": nlp["escalationRisk"],
                "geo_office": nearest_office,
                "geo_isAbroad": geo.isAbroad,
                "isDuplicate": is_duplicate,
                "elapsed_s": round(elapsed, 2),
            },
        )

        return response

    except Exception as e:
        logger.error("process_ticket failed ticketId=%s error=%s", ticket.ticketId, e)
        raise
