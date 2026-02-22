import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from anomaly import detect_anomalies
from assistant import ask_assistant
from cache import close_redis
from config import openai_client, settings
from geocoding import geocode
from logging_setup import setup_logging
from models import (
    Address,
    AnalyzeResponse,
    AssistantRequest,
    AssistantResponse,
    BatchRequest,
    BatchResponse,
    RouteRequest,
    RoutingResult,
    TicketRequest,
)
from processor import process_ticket
from routing import route_ticket

setup_logging(settings.log_level, settings.log_file)
logger = logging.getLogger(__name__)

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
APP_START = time.time()

# Приоритет сегментов для сортировки батча (меньше = обрабатывается первым)
_SEGMENT_ORDER: dict[str, int] = {"VIP": 0, "Priority": 1, "Mass": 2}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "FIRE AI Service starting",
        extra={"model": settings.openai_model, "concurrency": settings.batch_concurrency},
    )
    try:
        await asyncio.wait_for(openai_client.models.list(), timeout=5.0)
        logger.info("OpenAI connection OK")
    except Exception as e:
        logger.warning("OpenAI connection WARNING: %s", e)
    yield
    await close_redis()
    logger.info("Service shutting down")


app = FastAPI(title="FIRE AI Service", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    token = request_id_ctx.set(request_id)
    start = time.time()
    try:
        response = await call_next(request)
        elapsed = time.time() - start
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "elapsed_s": round(elapsed, 3),
                "request_id": request_id,
            },
        )
        return response
    finally:
        request_id_ctx.reset(token)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    request_id = request_id_ctx.get("")
    logger.error(
        "Unhandled exception",
        exc_info=exc,
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "exc_type": type(exc).__name__,
            "exc_message": str(exc),
        },
    )
    return JSONResponse(
        status_code=500,
        content={"error": "internal_server_error", "request_id": request_id},
    )


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    openai_reachable = False
    try:
        await asyncio.wait_for(openai_client.models.list(), timeout=3.0)
        openai_reachable = True
    except Exception:
        pass
    return {
        "status": "ok",
        "model": settings.openai_model,
        "version": "2.0.0",
        "uptime_seconds": int(time.time() - APP_START),
        "openai_reachable": openai_reachable,
    }


# ─── Analyze (single) ─────────────────────────────────────────────────────────

@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(request: Request, ticket: TicketRequest):
    return await process_ticket(ticket)


# ─── Analyze (batch) ─────────────────────────────────────────────────────────

@app.post("/api/analyze/batch", response_model=BatchResponse)
async def analyze_batch(request: Request, batch: BatchRequest):
    if not batch.tickets:
        raise HTTPException(status_code=400, detail="Список тикетов пуст")
    if len(batch.tickets) > 50:
        raise HTTPException(status_code=422, detail="Максимум 50 тикетов за раз")

    # Сортируем: VIP → Priority → Mass (более срочные обрабатываются первыми)
    sorted_tickets = sorted(
        batch.tickets,
        key=lambda t: _SEGMENT_ORDER.get(t.segment, 2),
    )

    semaphore = asyncio.Semaphore(settings.batch_concurrency)

    async def bounded(t: TicketRequest) -> AnalyzeResponse:
        async with semaphore:
            return await process_ticket(t)

    results: list[AnalyzeResponse] = list(
        await asyncio.gather(*[bounded(t) for t in sorted_tickets])
    )

    # Детектируем аномалии на уровне батча
    anomalies = detect_anomalies(results)

    # Если есть аномалии — помечаем только релевантные тикеты
    if anomalies:
        updated: list[AnalyzeResponse] = []
        for r in results:
            ticket_flags: list[str] = []
            ticket_city = r.geo.nearestOffice or r.geo.normalizedCity or "unknown"

            for a in anomalies:
                flag = a["flag"]

                if flag == "POSSIBLE_OUTAGE":
                    if (r.type == "Неработоспособность приложения"
                            and ticket_city == a.get("city")):
                        ticket_flags.append(flag)

                elif flag == "FRAUD_WAVE":
                    if r.type == "Мошеннические действия":
                        ticket_flags.append(flag)

                elif flag == "ESCALATION_STORM":
                    if r.type == "Претензия":
                        ticket_flags.append(flag)

                elif flag == "HIGH_PRIORITY_SPIKE":
                    if r.priority >= 8:
                        ticket_flags.append(flag)

                elif flag == "SPAM_FLOOD":
                    if r.type == "Спам":
                        ticket_flags.append(flag)

            updated.append(r.model_copy(update={"anomalyFlags": ticket_flags}))
        results = updated

    logger.info(
        "batch processed count=%d anomalies=%d",
        len(results),
        len(anomalies),
    )

    return BatchResponse(results=results, anomalies=anomalies)


# ─── Route ────────────────────────────────────────────────────────────────────

@app.post("/api/route", response_model=RoutingResult)
async def route(request: Request, body: RouteRequest):
    """
    Полный каскад маршрутизации по ТЗ §3.2.

    Принимает результат /api/analyze + список менеджеров из БД бэкенда.
    Возвращает назначенного менеджера и альтернативу для Round Robin.

    Бэкенд обязан:
    - Хранить и инкрементировать rrCounter после каждого вызова
    - Обновить currentLoad назначенного менеджера в своей БД
    """
    if not body.managers:
        raise HTTPException(status_code=400, detail="Список менеджеров пуст")

    result = route_ticket(
        ticket=body.ticket,
        managers=body.managers,
        rr_counter=body.rrCounter,
    )

    if result.assignedManager is None:
        raise HTTPException(
            status_code=503,
            detail="Нет доступных менеджеров для назначения",
        )

    return result


# ─── Geocode debug ────────────────────────────────────────────────────────────

@app.post("/api/geocode-debug")
async def geocode_debug(request: Request, address: Address):
    """
    Отладочный эндпоинт для тестирования геокодинга в изоляции.
    Принимает address-объект, возвращает полный GeoResult + промежуточные данные.

    Пример запроса:
      POST /api/geocode-debug
      {"country": "Казахстан", "city": "Алматы", "region": "Алматинская область"}
    """
    from geocoding import _clean_field, _detect_abroad, _lookup_candidates
    from normalizer import normalize

    raw_country = str(address.country or "")
    raw_city = str(address.city or "")
    raw_region = str(address.region or "")

    cleaned_country = _clean_field(address.country)
    cleaned_city = _clean_field(address.city)
    cleaned_region = _clean_field(address.region)

    is_abroad = _detect_abroad(cleaned_country) if cleaned_country else False

    city_candidates = normalize(cleaned_city) if cleaned_city else []
    region_candidates = normalize(cleaned_region) if cleaned_region else []

    city_lookup = _lookup_candidates(cleaned_city) if cleaned_city else None
    region_lookup = _lookup_candidates(cleaned_region) if cleaned_region else None

    geo = await geocode(address)

    return {
        "input": {
            "country": raw_country,
            "city": raw_city,
            "region": raw_region,
        },
        "cleaned": {
            "country": cleaned_country,
            "city": cleaned_city,
            "region": cleaned_region,
        },
        "isAbroad": is_abroad,
        "normalizedCandidates": {
            "city": city_candidates,
            "region": region_candidates,
        },
        "lookupResult": {
            "city": city_lookup,
            "region": region_lookup,
        },
        "geoResult": geo.model_dump(),
    }


# ─── Assistant (Star Task) ────────────────────────────────────────────────────

@app.post("/api/assistant", response_model=AssistantResponse)
async def assistant(request: Request, body: AssistantRequest):
    return await ask_assistant(body)

