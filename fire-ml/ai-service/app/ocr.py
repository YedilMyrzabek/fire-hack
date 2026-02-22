import asyncio
import base64 as b64lib
import io
import logging
import re
from typing import Optional

import httpx
import pytesseract
from pdf2image import convert_from_bytes
from PIL import Image, ImageEnhance, ImageOps, ImageStat

from config import settings

logger = logging.getLogger(__name__)


def _decode_base64(data: str) -> Optional[bytes]:
    """Decode base64 string to bytes. Strips data URL prefix if present."""
    try:
        s = data.strip()
        if s.startswith("data:"):
            if ";base64," in s:
                s = s.split(";base64,", 1)[1]
            else:
                # malformed data URI without base64 marker — nothing to decode
                return None
        # Add padding if missing
        missing = len(s) % 4
        if missing:
            s += "=" * (4 - missing)
        return b64lib.b64decode(s, validate=True)
    except Exception as e:
        logger.debug("base64 decode failed: %s", e)
        return None


def _is_pdf_bytes(data: bytes) -> bool:
    return data[:4] == b"%PDF"


def _preprocess_for_ocr(image: Image.Image) -> Image.Image:
    """
    Preprocess a screenshot to improve Tesseract OCR quality:
    1. Upscale if too narrow (mobile screenshots are often 390–430px wide)
    2. Convert to grayscale
    3. Invert dark-theme images (dark background → white background)
    4. Boost contrast for faint text
    """
    w, h = image.size
    if w < 1000:
        scale = 1000 / w
        image = image.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    gray = image.convert("L")

    # Detect dark theme by mean pixel brightness
    stat = ImageStat.Stat(gray)
    mean_brightness = stat.mean[0]
    if mean_brightness < 100:
        gray = ImageOps.invert(gray)

    # Boost contrast to make faint UI text more readable
    gray = ImageEnhance.Contrast(gray).enhance(1.8)

    return gray


def _tesseract_ocr(image: Image.Image) -> str:
    try:
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        try:
            text = pytesseract.image_to_string(image, lang=settings.ocr_languages, config="--psm 6")
        except Exception as e:
            # kaz language data may not be installed — fall back to rus+eng
            logger.warning("Tesseract with lang=%s failed (%s), retrying with rus+eng", settings.ocr_languages, e)
            text = pytesseract.image_to_string(image, lang="rus+eng", config="--psm 6")
        text = text.strip()
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text
    except Exception as e:
        logger.warning("Tesseract OCR failed: %s", e)
        return ""


def _clean_ocr_text(text: str) -> str:
    lines = text.split("\n")
    cleaned = []
    for line in lines:
        stripped = line.strip()
        if len(stripped) < 2:
            continue
        if not re.search(r"[a-zA-Zа-яёА-ЯЁa-яА-Яa-zA-Z\u0400-\u04FF\u0410-\u044F]", stripped):
            continue
        cleaned.append(stripped)
    result = "\n".join(cleaned)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


_MAX_URL_BYTES = 15_000_000   # 15 MB — same as base64 limit
_MAX_PDF_PAGES = 10           # avoid OOM on large PDFs

_ALLOWED_URL_CONTENT_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp",
    "application/pdf",
}


async def _fetch_url(url: str) -> Optional[bytes]:
    try:
        if not url.startswith(("http://", "https://")):
            logger.warning("URL fetch rejected — non-http scheme: %s", url[:80])
            return None
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "").split(";")[0].strip().lower()
            if content_type and content_type not in _ALLOWED_URL_CONTENT_TYPES:
                logger.warning("URL fetch rejected — bad content-type '%s': %s", content_type, url[:80])
                return None
            data = resp.content
            if len(data) > _MAX_URL_BYTES:
                logger.warning("URL fetch rejected — too large (%d bytes): %s", len(data), url[:80])
                return None
            return data
    except Exception as e:
        logger.warning("URL fetch failed %s: %s", url, e)
        return None


def _ocr_pdf(raw: bytes) -> dict:
    """Synchronous PDF → OCR. Run via asyncio.to_thread."""
    images = convert_from_bytes(raw, dpi=200)
    pages = images[:_MAX_PDF_PAGES]
    if len(images) > _MAX_PDF_PAGES:
        logger.warning("PDF has %d pages, truncating to %d", len(images), _MAX_PDF_PAGES)
    parts = []
    for i, img in enumerate(pages):
        page_text = _tesseract_ocr(_preprocess_for_ocr(img))
        if page_text:
            parts.append(f"--- Страница {i + 1} ---\n{page_text}")
    combined = "\n\n".join(parts)
    cleaned = _clean_ocr_text(combined)
    return {"text": cleaned, "pages": len(pages), "method": "tesseract_pdf", "char_count": len(cleaned)}


def _ocr_image(raw: bytes) -> dict:
    """Synchronous image → OCR. Run via asyncio.to_thread."""
    image = Image.open(io.BytesIO(raw))
    preprocessed = _preprocess_for_ocr(image)
    text = _tesseract_ocr(preprocessed)
    cleaned = _clean_ocr_text(text)
    return {"text": cleaned, "pages": 1, "method": "tesseract_image", "char_count": len(cleaned)}


async def extract_text(attachment: object) -> dict:
    try:
        b64: Optional[str] = getattr(attachment, "base64", None)
        url: Optional[str] = getattr(attachment, "url", None)

        raw: Optional[bytes] = None
        if b64:
            raw = _decode_base64(b64)
        elif url:
            raw = await _fetch_url(url)
        else:
            return {"text": "", "pages": 0, "method": "none", "char_count": 0}

        if raw is None:
            return {"text": "", "pages": 0, "method": "failed", "char_count": 0}

        if _is_pdf_bytes(raw):
            return await asyncio.to_thread(_ocr_pdf, raw)

        try:
            return await asyncio.to_thread(_ocr_image, raw)
        except Exception:
            return {"text": "", "pages": 0, "method": "invalid_image", "char_count": 0}

    except Exception as e:
        logger.error("extract_text error: %s", e)
        return {"text": "", "pages": 0, "method": "error", "error": str(e), "char_count": 0}

