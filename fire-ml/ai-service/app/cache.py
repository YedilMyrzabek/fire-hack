import hashlib
import json
import logging
from typing import Optional

import redis.asyncio as aioredis

from config import settings
from models import AnalyzeResponse

logger = logging.getLogger(__name__)

_redis: Optional[aioredis.Redis] = None


async def get_redis() -> Optional[aioredis.Redis]:
    global _redis
    try:
        if _redis is None:
            _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
        await _redis.ping()
        return _redis
    except Exception as e:
        logger.warning("Redis unavailable: %s", e)
        _redis = None
        return None


def _make_cache_key(ticket_dict: dict) -> str:
    description = (ticket_dict.get("description") or "").lower().strip()
    segment = (ticket_dict.get("segment") or "").lower()
    address = ticket_dict.get("address") or {}
    city = (address.get("city") or "").lower().strip()
    raw = f"{description}|{segment}|{city}"
    return "fire:ticket:" + hashlib.sha256(raw.encode()).hexdigest()


async def get_cached(ticket_dict: dict) -> Optional[AnalyzeResponse]:
    redis = await get_redis()
    if redis is None:
        return None
    key = _make_cache_key(ticket_dict)
    try:
        raw = await redis.get(key)
        if raw:
            logger.debug("Cache hit key=%s", key[:16])
            return AnalyzeResponse.model_validate(json.loads(raw))
    except Exception as e:
        logger.debug("Cache get error: %s", e)
    return None


async def set_cached(ticket_dict: dict, response: AnalyzeResponse) -> None:
    redis = await get_redis()
    if redis is None:
        return
    key = _make_cache_key(ticket_dict)
    try:
        await redis.set(key, response.model_dump_json(), ex=settings.redis_ttl_seconds)
        logger.debug("Cached key=%s ttl=%d", key[:16], settings.redis_ttl_seconds)
    except Exception as e:
        logger.warning("Cache set error: %s", e)


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None
