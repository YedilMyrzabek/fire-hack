import json
import logging
import time
from typing import Any, Optional

from openai import APIConnectionError, APITimeoutError, RateLimitError
from tenacity import before_sleep_log, retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from config import openai_client, settings

logger = logging.getLogger(__name__)

VALID_TYPES: set[str] = {
    "Жалоба",
    "Смена данных",
    "Консультация",
    "Претензия",
    "Неработоспособность приложения",
    "Мошеннические действия",
    "Спам",
}

SYSTEM_PROMPT = """You are an AI classifier for Freedom Finance FIRE customer support tickets.
Analyze the ticket and return JSON with these fields:
type, sentiment, priority, language, summary, confidence, escalationRisk, entities.

ТИПЫ ОБРАЩЕНИЙ (строго один из 7):

Жалоба — эмоциональное недовольство без официальных требований и угроз суда.
Примеры: "Мои счета заблокированы! Срочно разблокируйте!", "125$ не пришло на счет. Верните деньги!", "SMS не приходят! Решите мою проблему!"

Смена данных — запрос на изменение личных данных: телефон, email, документы, удаление персональных данных.
Примеры: "Смена номера телефона", "FW: Смена номера телефона", "прошу удалить мои персональные данные, отзываю согласие"

Консультация — вопрос по продукту, услуге, условиям. Включая: вопросы о легитимности компании, запрос реквизитов (ИНН), вопросы о доступе к рынкам.
Примеры: "можно ли покупать акции дробно?", "Вы даете доступ к ETF KSA?", "Мне нужен номер налогоплательщика", "имеет ли Money Advisor право оказывать брокерские услуги от имени Фридом Финанс?"

Претензия — официальное требование с угрозой суда / органов / дедлайн / требование компенсации.
Примеры: "Я на вас в суд подам!", "Если в течение 24 часов не будут зачислены — инициирую заявление в правоохранительные органы", "Заявляю вам официально"

Неработоспособность приложения — технические проблемы: не войти в аккаунт, не приходит SMS или email, ошибка при регистрации, ошибка при транзакции, проблемы с верификацией документов.
Примеры: "не могу войти в приложение", "смска на восстановление пароля не приходит", "не удаётся зарегистрироваться", "документ не проходит валидацию", "I cannot login to your app", "im blocked in your app", "Men ruyxatdan utolmayapman"

Мошеннические действия — подозрение на мошенничество, проверка легитимности, несанкционированный доступ.
Примеры: "Прошу проверить ваши ли это сертификат и люди, не мошенники ли?", "Или я стала жертвой мошенников", "Ваша компания ведет себя как мошенническая структура"

Спам — реклама, нерелевантные рассылки, приглашения на мероприятия от третьих лиц.
Примеры: "Выгодное предложение на сварочные агрегаты", "Тюльпаны - срезка. Специальные цены", "Московская биржа приглашает вас на мероприятие ПЕРВОУРАЛЬСКБАНК: ДЕНЬ ИНВЕСТОРА"

ВАЖНЫЕ ПРАВИЛА:
- FW: и RE: в начале темы — это пересланные письма, смотри на содержание
- Если описание пустое — используй данные из вложений если есть, иначе "Консультация" приоритет 3
- Узбекский язык (Men, ruyxatdan, utolmayapman, sabab) → language="ENG" (не KZ и не RU)
- Если клиент пишет на английском но явно не носитель → language="ENG"
- "Ваша компания ведет себя как мошенническая структура" + угроза органов = Претензия И Мошеннические действия → выбери Претензия (официальное требование важнее)

ПРИОРИТЕТ (integer 1-10):
10 — Претензия VIP/Priority + угроза правоохранительными органами в течение 24ч
9  — Претензия Mass с угрозой суда; мошенничество с конкретной суммой потерь
8  — Блокировка счёта VIP; мошенничество без потерь VIP; "срочно срочно срочно"
7  — Блокировка/недоступность Mass; мошенничество Mass; VIP любая техпроблема
5-6 — Жалобы VIP; смена данных VIP; консультации VIP/Priority
3-4 — Консультации Mass; смена данных Mass; технические проблемы с низким влиянием
2  — Запросы реквизитов (ИНН, номер налогоплательщика)
1  — Спам

SENTIMENT: "positive", "neutral", or "negative"

LANGUAGE:
- "RU" — Russian or mixed language (default)
- "KZ" — predominantly Kazakh language
- "ENG" — English, Uzbek, or other non-CIS languages

SUMMARY: 1–2 informative sentences written for the support agent who will handle this ticket.
Rules:
- Be SPECIFIC — mention ticker symbols, order IDs, error messages, amounts from images
- If attachments show rejected orders: include ticker, count, rejection reason
- If attachments show an error popup: quote the exact error text
- If attachments show insufficient funds: mention the asset and action
- If attachments show a login error: state it clearly
- Do NOT write generic "Клиент сообщает о проблеме" — always state WHAT the problem is
- Write in the same language as the ticket
Good example: "Клиент прикрепил скриншот с 4 отклонёнными рыночными ордерами на KZT/USD (ID: 497582876...) — система отклоняет продажу 136 959.35 единиц."
Bad example:  "Клиент сообщает о проблемах в приложении."

CONFIDENCE (float 0.0–1.0):
- 1.0 — очевидный тип, нет сомнений
- 0.8–0.9 — высокая уверенность
- 0.6–0.7 — есть признаки нескольких типов, выбран наиболее подходящий
- 0.3–0.5 — неоднозначное обращение, сложно определить тип
- 0.0–0.2 — пустое или бессмысленное обращение

ESCALATION_RISK ("low" | "medium" | "high"):
- high — sentiment=negative + (type=Претензия OR угроза в тексте OR дедлайн)
- high — type=Мошеннические действия + конкретная сумма потерь
- medium — sentiment=negative + type=Жалоба + priority >= 6
- medium — type=Мошеннические действия без явных потерь
- medium — VIP/Priority + любой негатив
- low — всё остальное

ENTITIES — извлеки структурированные данные из текста И вложений:
- amount: первая денежная сумма если упомянута (например "125$", "50 000 тенге", "136 959.35"), иначе null
- deadline: дедлайн или срочность если упомянута (например "в течение 24 часов", "до конца дня"), иначе null
- product: конкретный продукт/сервис Freedom Finance (например "брокерский счёт", "ETF KSA", "депозит", "мобильное приложение"), иначе null
- transactionId: ID транзакции или номер заявки из текста (например "TXN-12345", "заявка №98765"), иначе null
- orderIds: список ID ордеров из текста или вложений (например ["497582876", "497545342"]), пустой массив если нет
- tickers: список тикеров из текста или вложений (например ["KSPI.EU", "KZT/USD", "PLTR.US"]), пустой массив если нет
- errorCode: точный текст ошибки из попапа/модала если виден в вложениях (например "Не хватает USD в портфеле"), иначе null
- rejectionReason: причина отклонения ордера если видна (например "Приказы по рынку неприменимы для внебиржевых инструментов"), иначе null

Return only valid JSON:
{
  "type": "...",
  "sentiment": "...",
  "priority": N,
  "language": "...",
  "summary": "...",
  "confidence": 0.0,
  "escalationRisk": "low",
  "entities": {
    "amount": null,
    "deadline": null,
    "product": null,
    "transactionId": null,
    "orderIds": [],
    "tickers": [],
    "errorCode": null,
    "rejectionReason": null
  }
}"""

_RETRY = retry(
    stop=stop_after_attempt(settings.max_retries),
    wait=wait_exponential(multiplier=1, min=settings.retry_min_wait, max=settings.retry_max_wait),
    retry=retry_if_exception_type((RateLimitError, APIConnectionError, APITimeoutError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)


_EMPTY_ENTITIES: dict = {
    "amount": None,
    "deadline": None,
    "product": None,
    "transactionId": None,
    "orderIds": [],
    "tickers": [],
    "errorCode": None,
    "rejectionReason": None,
}


def _validate_entities(raw_entities: Any) -> dict:
    """Sanitize and normalize entities dict from LLM output."""
    if not isinstance(raw_entities, dict):
        return dict(_EMPTY_ENTITIES)

    def _safe_str(v: Any, max_len: int = 300) -> Optional[str]:
        if v is None or str(v).lower() in ("null", "none", "", "н/д", "нет"):
            return None
        return str(v)[:max_len].strip() or None

    def _safe_list(v: Any, max_items: int = 20, max_item_len: int = 100) -> list[str]:
        if not isinstance(v, list):
            return []
        return [str(x)[:max_item_len].strip() for x in v if x and str(x).strip()][:max_items]

    return {
        "amount": _safe_str(raw_entities.get("amount")),
        "deadline": _safe_str(raw_entities.get("deadline")),
        "product": _safe_str(raw_entities.get("product")),
        "transactionId": _safe_str(raw_entities.get("transactionId")),
        "orderIds": _safe_list(raw_entities.get("orderIds")),
        "tickers": _safe_list(raw_entities.get("tickers")),
        "errorCode": _safe_str(raw_entities.get("errorCode")),
        "rejectionReason": _safe_str(raw_entities.get("rejectionReason")),
    }


def _validate(raw: dict) -> dict:
    # type
    original_type = raw.get("type", "")
    type_ = original_type if original_type in VALID_TYPES else "Консультация"
    if type_ != original_type:
        logger.warning("Invalid type corrected: '%s' → 'Консультация'", original_type)

    # sentiment
    sentiment = raw.get("sentiment", "neutral")
    if sentiment not in ("positive", "neutral", "negative"):
        sentiment = "neutral"

    # priority
    try:
        priority = int(raw.get("priority", 5))
        priority = max(1, min(10, priority))
    except (TypeError, ValueError):
        priority = 5

    # language
    language = raw.get("language", "RU")
    if language not in ("RU", "KZ", "ENG"):
        language = "RU"

    # summary
    summary = str(raw.get("summary", ""))[:500]

    # confidence
    try:
        confidence = float(raw.get("confidence", 0.8))
        confidence = round(max(0.0, min(1.0, confidence)), 2)
    except (TypeError, ValueError):
        confidence = 0.8

    # escalationRisk
    escalation_risk = raw.get("escalationRisk", "low")
    if escalation_risk not in ("low", "medium", "high"):
        # Auto-derive if LLM returned unexpected value
        if sentiment == "negative" and type_ in ("Претензия", "Мошеннические действия"):
            escalation_risk = "high"
        elif sentiment == "negative" and priority >= 6:
            escalation_risk = "medium"
        else:
            escalation_risk = "low"

    # entities
    entities = _validate_entities(raw.get("entities"))

    return {
        "type": type_,
        "sentiment": sentiment,
        "priority": priority,
        "language": language,
        "summary": summary,
        "confidence": confidence,
        "escalationRisk": escalation_risk,
        "entities": entities,
    }


def _truncate_text(text: str, max_len: int) -> str:
    if len(text) > max_len:
        return text[:max_len] + "... [обрезано]"
    return text


@_RETRY
async def _call_with_retry(messages: list) -> dict:
    response = await openai_client.chat.completions.create(
        model=settings.openai_model,
        response_format={"type": "json_object"},
        temperature=0.1,
        max_tokens=600,
        messages=messages,
    )
    return json.loads(response.choices[0].message.content)


_EMPTY_DESCRIPTION_RESULT: dict = {
    "type": "Консультация",
    "sentiment": "neutral",
    "priority": 3,
    "language": "RU",
    "summary": "Описание обращения отсутствует.",
    "confidence": 0.1,
    "escalationRisk": "low",
    "entities": dict(_EMPTY_ENTITIES),
}


async def analyze_text(
    description: str,
    segment: str,
    image_context: Optional[str] = None,
) -> dict:
    start = time.perf_counter()
    description = _truncate_text(description.strip(), settings.max_description_length)

    # Пустое описание без вложений → дефолт без вызова LLM
    if not description and not image_context:
        logger.info("analyze_text: empty description and no image_context — returning default")
        return dict(_EMPTY_DESCRIPTION_RESULT)

    user_content = f"Сегмент клиента: {segment}\n\nТекст обращения:\n{description}"
    if image_context:
        user_content += f"\n\n--- Данные из вложений ---\n{_truncate_text(image_context, 2000)}"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    try:
        raw = await _call_with_retry(messages)
        result = _validate(raw)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        logger.info(
            "ticket classified",
            extra={
                "type": result["type"],
                "priority": result["priority"],
                "language": result["language"],
                "confidence": result["confidence"],
                "escalationRisk": result["escalationRisk"],
                "elapsed_ms": elapsed_ms,
            },
        )
        return result
    except Exception as e:
        logger.error("analyze_text failed: %s | desc: %s", e, description[:80])
        return {
            "type": "Консультация",
            "sentiment": "neutral",
            "priority": 5,
            "language": "RU",
            "summary": "",
            "confidence": 0.0,
            "escalationRisk": "low",
            "entities": dict(_EMPTY_ENTITIES),
        }
