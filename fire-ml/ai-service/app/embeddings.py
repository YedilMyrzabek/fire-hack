"""
Semantic duplicate detection using OpenAI text-embedding-3-small.

Each ticket description is embedded and stored in Redis with 24h TTL.
On arrival of a new ticket, cosine similarity is computed against recent
embeddings. If similarity >= SIMILARITY_THRESHOLD → ticket is a duplicate.
"""

import json
import logging
import math
from typing import Optional

import numpy as np

from cache import get_redis
from config import openai_client

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_INDEX_KEY = "fire:emb:index"   # Redis list of recent embedding keys
EMBEDDING_TTL = 86_400                   # 24 hours
MAX_STORED_EMBEDDINGS = 500              # keep last N in the rolling window
SIMILARITY_THRESHOLD = 0.92             # cosine similarity threshold for duplicate


# ─── OpenAI embedding call ───────────────────────────────────────────────────

async def compute_embedding(text: str) -> Optional[list[float]]:
    """Compute embedding vector for the given text. Returns None on failure."""
    try:
        # Limit input length — embedding API handles up to 8192 tokens
        text = text.strip()[:3000]
        response = await openai_client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=text,
        )
        return response.data[0].embedding
    except Exception as e:
        logger.warning("compute_embedding failed: %s", e)
        return None


# ─── Redis storage helpers ───────────────────────────────────────────────────

def _emb_key(ticket_id: str) -> str:
    return f"fire:emb:{ticket_id}"


async def _store_embedding(ticket_id: str, embedding: list[float]) -> None:
    """Persist embedding + ticketId to Redis and update the rolling index."""
    redis = await get_redis()
    if redis is None:
        return
    key = _emb_key(ticket_id)
    payload = json.dumps({"ticketId": ticket_id, "embedding": embedding})
    try:
        await redis.set(key, payload, ex=EMBEDDING_TTL)
        await redis.lpush(EMBEDDING_INDEX_KEY, key)
        # Keep index bounded
        await redis.ltrim(EMBEDDING_INDEX_KEY, 0, MAX_STORED_EMBEDDINGS - 1)
        await redis.expire(EMBEDDING_INDEX_KEY, EMBEDDING_TTL)
    except Exception as e:
        logger.warning("_store_embedding failed ticketId=%s: %s", ticket_id, e)


async def _get_recent_embeddings(exclude_id: str) -> list[tuple[str, list[float]]]:
    """
    Load all recent embeddings from Redis.
    Returns list of (ticketId, vector) tuples, excluding current ticket.
    """
    redis = await get_redis()
    if redis is None:
        return []

    try:
        keys: list[str] = await redis.lrange(EMBEDDING_INDEX_KEY, 0, MAX_STORED_EMBEDDINGS - 1)
    except Exception:
        return []

    results: list[tuple[str, list[float]]] = []
    exclude_key = _emb_key(exclude_id)

    for key in keys:
        if key == exclude_key:
            continue
        try:
            raw = await redis.get(key)
            if not raw:
                continue
            data = json.loads(raw)
            stored_id: Optional[str] = data.get("ticketId")
            stored_vec: Optional[list[float]] = data.get("embedding")
            if stored_id and stored_vec:
                results.append((stored_id, stored_vec))
        except Exception:
            continue

    return results


# ─── Public API ──────────────────────────────────────────────────────────────

async def check_duplicate(
    ticket_id: str,
    description: str,
) -> tuple[bool, Optional[str]]:
    """
    Check whether a semantically identical ticket was recently submitted.

    Returns:
        (True, original_ticket_id)  — if duplicate found
        (False, None)               — if unique; also stores the embedding
    """
    embedding = await compute_embedding(description)
    if embedding is None:
        # Embedding unavailable — fail open (don't block ticket)
        return False, None

    recent = await _get_recent_embeddings(exclude_id=ticket_id)

    if recent:
        # Batch similarity check using numpy for efficiency
        vectors = np.array([vec for _, vec in recent], dtype=np.float32)
        query = np.array(embedding, dtype=np.float32)

        norms = np.linalg.norm(vectors, axis=1)
        query_norm = float(np.linalg.norm(query))

        if query_norm > 0:
            valid_mask = norms > 0
            similarities = np.zeros(len(recent))
            similarities[valid_mask] = (
                vectors[valid_mask] @ query
            ) / (norms[valid_mask] * query_norm)

            best_idx = int(np.argmax(similarities))
            best_sim = float(similarities[best_idx])

            if best_sim >= SIMILARITY_THRESHOLD:
                original_id = recent[best_idx][0]
                logger.info(
                    "Duplicate detected ticketId=%s similar_to=%s similarity=%.3f",
                    ticket_id, original_id, best_sim,
                )
                # Still store new embedding (different ticketId, same content)
                await _store_embedding(ticket_id, embedding)
                return True, original_id

    # Unique ticket — store and return
    await _store_embedding(ticket_id, embedding)
    return False, None
