import asyncio
import json
import logging
from typing import Optional

from openai import APIConnectionError, APITimeoutError, BadRequestError, RateLimitError
from tenacity import before_sleep_log, retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from config import openai_client, settings
from models import Attachment
from ocr import extract_text

logger = logging.getLogger(__name__)

VISION_SYSTEM_PROMPT = """You are a specialist image analyzer for Freedom Finance / Freedom Broker customer support.
Analyze the screenshot from the Freedom Finance mobile app or desktop trading platform.
Return ONLY a valid JSON object with these exact fields:

{
  "documentType": "<see types below>",
  "ocrText": "<all readable text verbatim from the screenshot, or null>",
  "caption": "<one precise sentence: what screen is shown and what error/event occurred>",
  "evidenceFound": true or false,
  "evidenceSummary": "<actionable evidence: error text, amounts, order details — or null>",
  "language": "RU|KZ|ENG|OTHER",
  "orderIds": ["<numeric order/transaction IDs like 497582876, 497545342>"],
  "tickers": ["<ticker symbols like KSPI.EU, KZT/USD, PLTR.US, HSBK.KZ, XIACY.US, MSFT.US>"],
  "errorCode": "<exact verbatim text from popup/modal/banner/toast error — or null>",
  "rejectionReason": "<reason why order was rejected if shown — or null>",
  "amounts": ["<monetary amounts or quantities visible: 136959.35, 120.60, 395.99>"],
  "operationType": "buy|sell|transfer|login|other|null"
}

DOCUMENT TYPES — choose exactly one:
• отклоненный_приказ          — list of orders showing rejected/отклонен status
• ошибка_торговли             — error popup during order placement (Ошибка выставления приказа)
• ошибка_перевода             — error during money transfer (Сервис временно недоступен)
• ошибка_авторизации          — login/auth error popup (Извините, что-то пошло не так)
• ошибка_недостаточно_средств — insufficient funds (Не хватает USD/KZT в портфеле)
• внебиржевой_инструмент      — OTC market order rejection (Приказы по рынку неприменимы)
• котировки_инструмента       — stock quote info screen — NOT an error, reference data
• экран_торговли              — order placement UI with no visible error
• выписка_счета               — account or portfolio statement
• другое                      — anything else

EXTRACTION RULES (be thorough):
• orderIds   — extract ALL long numeric IDs (497582876, 497545342, 497539020, etc.)
• tickers    — extract ALL ticker symbols visible on screen
• errorCode  — copy EXACT verbatim text from any popup, modal, banner, or toast notification
• rejectionReason — for rejected orders, extract the specific reason shown below the order row
• amounts    — extract all numeric price/quantity values (remove spaces from numbers)
• operationType — "buy" if Купить/Buy active, "sell" if Продать/Sell active"""

# MIME types supported by GPT-4V; anything else is coerced to image/jpeg
_VISION_SUPPORTED_MIME = {"image/jpeg", "image/png", "image/gif", "image/webp"}

# Attachment type values that should be treated as images
_IMAGE_TYPE_ALIASES = {"image", "img", "photo", "picture", "pic", "jpg", "jpeg", "png", "gif", "webp"}

# Empty entities dict returned when no images are present
_EMPTY_VISION_ENTITIES: dict = {
    "orderIds": [],
    "tickers": [],
    "errorCode": None,
    "rejectionReason": None,
    "amounts": [],
}


def _safe_list(val: object) -> list[str]:
    """Safely convert a value to a deduplicated list of non-empty strings."""
    if isinstance(val, list):
        return [str(x).strip() for x in val if x and str(x).strip()]
    return []

_RETRY = retry(
    stop=stop_after_attempt(settings.max_retries),
    wait=wait_exponential(multiplier=1, min=settings.retry_min_wait, max=settings.retry_max_wait),
    retry=retry_if_exception_type((RateLimitError, APIConnectionError, APITimeoutError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)


def _build_data_url(att: Attachment) -> Optional[str]:
    """
    Build a valid data URL from an Attachment.

    Handles the case where the backend already sends the full data URL
    (e.g. "data:image/jpeg;base64,/9j/...") in the base64 field — strips
    the prefix instead of double-embedding it.
    """
    if att.base64:
        b64 = att.base64.strip()
        # If the value already is a data URL, extract base64 payload and mime
        if b64.startswith("data:"):
            if ";base64," in b64:
                header, b64 = b64.split(";base64,", 1)
                # e.g. "data:image/png" → "image/png"
                detected_mime = header[5:]
            else:
                # Malformed data URI without ;base64, — use as-is with fallback mime
                detected_mime = "image/jpeg"
        else:
            detected_mime = att.mimeType or "image/jpeg"

        # Normalise unsupported MIME types
        mime = detected_mime if detected_mime in _VISION_SUPPORTED_MIME else "image/jpeg"
        return f"data:{mime};base64,{b64}"

    if att.url:
        return att.url

    return None


@_RETRY
async def _call_gpt_vision(data_url: str, idx: int) -> dict:
    response = await openai_client.chat.completions.create(
        model=settings.openai_model,
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=600,
        messages=[
            {"role": "system", "content": VISION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Скриншот {idx} от клиента Freedom Finance/Broker:"},
                    {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
                ],
            },
        ],
    )
    try:
        return json.loads(response.choices[0].message.content)
    except json.JSONDecodeError:
        return {"error": "invalid_json"}


def _is_pdf_attachment(att: Attachment) -> bool:
    """True if the attachment is a PDF (by mimeType or detected via data URI header)."""
    mime = (att.mimeType or "").lower()
    if mime == "application/pdf":
        return True
    b64 = (att.base64 or "").strip()
    if b64.startswith("data:application/pdf"):
        return True
    return False


async def _analyze_single(att: Attachment, idx: int) -> dict:
    try:
        data_url = _build_data_url(att)
        is_pdf = _is_pdf_attachment(att)

        if is_pdf:
            # PDFs can't be sent to GPT-4V — run OCR only
            ocr_result = await extract_text(att)
            if ocr_result.get("char_count", 0) > 0:
                logger.debug("OCR (PDF) found %d chars for attachment %d", ocr_result["char_count"], idx)
            return {
                "documentType": "документ",
                "ocrText": ocr_result.get("text") or None,
                "caption": f"PDF-документ ({ocr_result.get('pages', 1)} стр.)",
                "evidenceFound": bool(ocr_result.get("text")),
                "evidenceSummary": None,
                "language": "RU",
                "ocr_source": ocr_result.get("method", "tesseract"),
                "ocr_pages": ocr_result.get("pages", 1),
            }

        # For images — run OCR and GPT-4V in parallel
        ocr_task = extract_text(att)
        vision_task = _call_gpt_vision(data_url, idx) if data_url else None

        _empty_ocr = {"text": "", "pages": 0, "method": "failed", "char_count": 0}

        if vision_task:
            ocr_result, vision_result = await asyncio.gather(
                ocr_task,
                vision_task,
                return_exceptions=True,
            )
            if isinstance(ocr_result, Exception):
                logger.warning("OCR error idx=%d: %s", idx, ocr_result)
                ocr_result = _empty_ocr
            if isinstance(vision_result, BadRequestError):
                logger.warning("GPT-4V BadRequest idx=%d: %s", idx, vision_result)
                vision_result = {"error": f"vision_rejected: {vision_result.code}"}
            elif isinstance(vision_result, Exception):
                logger.warning("GPT-4V error idx=%d: %s", idx, vision_result)
                vision_result = {"error": str(vision_result)}
        else:
            ocr_result = await ocr_task
            vision_result = {"error": "no_image_data"}

        if ocr_result.get("char_count", 0) > 0:
            logger.debug("OCR found %d chars for attachment %d", ocr_result["char_count"], idx)

        result = dict(vision_result)
        ocr_text = ocr_result.get("text", "")
        vision_ocr = result.get("ocrText") or ""
        if ocr_text and len(ocr_text) > len(vision_ocr):
            result["ocrText"] = ocr_text
            result["ocr_source"] = ocr_result.get("method", "tesseract")
        result["ocr_pages"] = ocr_result.get("pages", 1)
        return result

    except Exception as e:
        logger.error("_analyze_single failed idx=%d: %s", idx, e)
        return {"error": str(e), "idx": idx}


def _format_context(result: dict, idx: int) -> str:
    """
    Format a single vision result into a structured text block for the NLP model.
    Financial-critical data (tickers, order IDs, error text) is placed first
    so the LLM sees it before the raw OCR dump.
    """
    if "error" in result and not result.get("ocrText"):
        return f"[Вложение {idx}: не удалось обработать — {result['error']}]"

    doc_type = result.get("documentType", "другое")
    lines = [f"[Вложение {idx}: {doc_type}]"]

    # ── Structured financial data (most important for NLP classification) ────
    tickers = _safe_list(result.get("tickers"))
    if tickers:
        lines.append(f"Тикеры: {', '.join(tickers)}")

    order_ids = _safe_list(result.get("orderIds"))
    if order_ids:
        lines.append(f"ID ордеров: {', '.join(order_ids)}")

    amounts = _safe_list(result.get("amounts"))
    if amounts:
        lines.append(f"Суммы/Цены: {', '.join(amounts)}")

    op = result.get("operationType")
    if op and op not in ("null", "other", None):
        lines.append(f"Операция: {op}")

    # ── Error information ────────────────────────────────────────────────────
    if result.get("errorCode"):
        lines.append(f"Текст ошибки: {result['errorCode']}")

    if result.get("rejectionReason"):
        lines.append(f"Причина отклонения: {result['rejectionReason']}")

    # ── Human-readable description ───────────────────────────────────────────
    if result.get("caption"):
        lines.append(f"Описание: {result['caption']}")

    ocr = result.get("ocrText") or ""
    if ocr:
        truncated = ocr[:600]
        suffix = "... [обрезано]" if len(ocr) > 600 else ""
        lines.append(f"Текст (OCR): {truncated}{suffix}")

    if result.get("evidenceFound") and result.get("evidenceSummary"):
        lines.append(f"⚠️ ДОКАЗАТЕЛЬСТВО: {result['evidenceSummary']}")

    lang = result.get("language")
    if lang and lang not in ("RU", None):
        lines.append(f"Язык вложения: {lang}")

    return "\n".join(lines)


def _merge_vision_entities(results: list[dict]) -> dict:
    """Merge structured entities from all vision results into one deduped dict."""
    order_ids: list[str] = []
    tickers: list[str] = []
    error_codes: list[str] = []
    rejection_reasons: list[str] = []
    amounts: list[str] = []

    for r in results:
        # Skip fully failed results (no useful data at all)
        if "error" in r and not r.get("ocrText"):
            continue

        for oid in _safe_list(r.get("orderIds")):
            if oid not in order_ids:
                order_ids.append(oid)

        for t in _safe_list(r.get("tickers")):
            if t not in tickers:
                tickers.append(t)

        ec = str(r.get("errorCode") or "").strip()
        if ec and ec not in error_codes:
            error_codes.append(ec)

        rr = str(r.get("rejectionReason") or "").strip()
        if rr and rr not in rejection_reasons:
            rejection_reasons.append(rr)

        for a in _safe_list(r.get("amounts")):
            if a not in amounts:
                amounts.append(a)

    return {
        "orderIds": order_ids,
        "tickers": tickers,
        "errorCode": "; ".join(error_codes) if error_codes else None,
        "rejectionReason": "; ".join(rejection_reasons) if rejection_reasons else None,
        "amounts": amounts,
    }


async def analyze_images(attachments: list[Attachment]) -> tuple[Optional[str], dict]:
    """
    Analyze all image attachments.

    Returns:
        (image_context, vision_entities)
        - image_context: structured text block for the NLP model, or None if no images
        - vision_entities: merged {orderIds, tickers, errorCode, rejectionReason, amounts}
    """
    valid = [
        a for a in attachments
        if a.type.lower() in _IMAGE_TYPE_ALIASES and (a.base64 or a.url)
    ]
    if not valid:
        return None, dict(_EMPTY_VISION_ENTITIES)

    if len(valid) > settings.max_images_per_ticket:
        logger.warning(
            "Too many images (%d), truncating to %d", len(valid), settings.max_images_per_ticket
        )
        valid = valid[: settings.max_images_per_ticket]

    results = list(
        await asyncio.gather(*[_analyze_single(att, i + 1) for i, att in enumerate(valid)])
    )
    contexts = [_format_context(r, i + 1) for i, r in enumerate(results)]
    combined = "\n\n".join(c for c in contexts if c)
    merged = _merge_vision_entities(results)

    logger.info(
        "vision processed: images=%d tickers=%s orderIds=%d errorCode=%s",
        len(valid), merged["tickers"], len(merged["orderIds"]), bool(merged["errorCode"]),
    )

    return (combined if combined else None), merged
