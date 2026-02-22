from typing import Any, Optional

from pydantic import BaseModel, field_validator, model_validator

_SKIP_STRINGS = {"nan", "none", "null", "n/a", "-", "", "нет", "не указан", "не указано"}
_VALID_SEGMENTS = {"Mass", "VIP", "Priority"}
_VALID_ESCALATION_RISK = {"low", "medium", "high"}
_VALID_SENTIMENTS = {"positive", "neutral", "negative"}


class Address(BaseModel):
    country: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    street: Optional[str] = None
    building: Optional[str] = None

    @field_validator("country", "region", "city", "street", "building", mode="before")
    @classmethod
    def clean_address_fields(cls, v: object) -> Optional[str]:
        if v is None:
            return None
        stripped = str(v).strip()
        if stripped.lower() in _SKIP_STRINGS:
            return None
        return stripped or None


class Attachment(BaseModel):
    type: str = "image"
    base64: Optional[str] = None
    url: Optional[str] = None
    mimeType: Optional[str] = "image/jpeg"

    @field_validator("base64", mode="before")
    @classmethod
    def check_base64_size(cls, v: object) -> Optional[str]:
        if v is not None and len(str(v)) > 20_000_000:
            raise ValueError("Image too large, max 15MB")
        return v  # type: ignore[return-value]

    @model_validator(mode="after")
    def check_source(self) -> "Attachment":
        # Мягкая проверка — невалидное вложение просто пропускается при обработке,
        # а не роняет весь запрос с 422
        if self.base64 is None and self.url is None:
            # Помечаем как невалидное — vision.py отфильтрует его
            self.type = "invalid"
        return self


class TicketRequest(BaseModel):
    ticketId: str
    description: str
    segment: str = "Mass"
    address: Optional[Address] = None
    attachments: Optional[list[Attachment]] = None
    managerPhone: Optional[str] = None
    managerName: Optional[str] = None

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, v: object) -> str:
        if v is None:
            return ""
        stripped = str(v).strip()
        # Пустое описание допускаем — NLP обработает как "Консультация" priority 3
        return stripped[:5000]

    @field_validator("segment", mode="before")
    @classmethod
    def validate_segment(cls, v: object) -> str:
        return str(v) if str(v) in _VALID_SEGMENTS else "Mass"

    @field_validator("attachments", mode="before")
    @classmethod
    def validate_attachments(cls, v: object) -> object:
        if isinstance(v, list) and len(v) > 5:
            raise ValueError("max 5 attachments")
        return v


class BatchRequest(BaseModel):
    tickets: list[TicketRequest]

    @field_validator("tickets")
    @classmethod
    def validate_tickets(cls, v: list) -> list:
        if not v:
            raise ValueError("tickets list cannot be empty")
        if len(v) > 50:
            raise ValueError("max 50 tickets per batch")
        return v


class GeoResult(BaseModel):
    lat: Optional[float] = None
    lon: Optional[float] = None
    normalizedCity: Optional[str] = None
    confidence: str
    nearestOffice: Optional[str] = None  # ближайший офис из OFFICE_CITIES
    isAbroad: bool = False               # клиент из-за рубежа


class AnalyzeResponse(BaseModel):
    ticketId: str
    type: str
    sentiment: str
    priority: int
    language: str
    summary: str
    geo: GeoResult
    # routing hints
    requiredSkills: list[str] = []          # ["VIP", "KZ", "ENG"] — требуемые навыки менеджера
    requiredManagerTier: Optional[str] = None  # "Глав спец" | "Ведущий спец" | None
    # NLP quality signals
    confidence: float = 1.0                # уверенность классификации 0.0–1.0
    escalationRisk: str = "low"            # "low" | "medium" | "high"
    entities: dict[str, Any] = {}          # {"amount", "deadline", "product", "transactionId"}
    # deduplication
    isDuplicate: bool = False
    duplicateOf: Optional[str] = None      # ticketId оригинала
    # batch-level anomaly flags (заполняется в batch endpoint)
    anomalyFlags: list[str] = []


class BatchResponse(BaseModel):
    results: list[AnalyzeResponse]
    anomalies: list[dict[str, Any]] = []   # batch-level аномалии


# ─── Routing models ───────────────────────────────────────────────────────────

class ManagerInfo(BaseModel):
    id: str
    name: str
    position: str       # "Спец" | "Ведущий спец" | "Глав спец"
    skills: list[str] = []   # ["VIP", "KZ", "ENG"]
    businessUnit: str   # имя офиса
    currentLoad: int = 0

    @field_validator("position", mode="before")
    @classmethod
    def validate_position(cls, v: object) -> str:
        allowed = {"Спец", "Ведущий спец", "Глав спец"}
        s = str(v).strip()
        return s if s in allowed else "Спец"

    @field_validator("currentLoad", mode="before")
    @classmethod
    def validate_load(cls, v: object) -> int:
        try:
            return max(0, int(v))
        except (TypeError, ValueError):
            return 0


class BusinessUnitInfo(BaseModel):
    id: str
    name: str
    lat: Optional[float] = None
    lon: Optional[float] = None


class RouteRequest(BaseModel):
    ticket: AnalyzeResponse
    managers: list[ManagerInfo]
    businessUnits: list[BusinessUnitInfo] = []
    rrCounter: int = 0  # глобальный счётчик Round Robin (хранит бэкенд)

    @field_validator("managers")
    @classmethod
    def validate_managers(cls, v: list) -> list:
        if not v:
            raise ValueError("managers list cannot be empty")
        if len(v) > 500:
            raise ValueError("max 500 managers")
        return v

    @field_validator("rrCounter", mode="before")
    @classmethod
    def validate_rr_counter(cls, v: object) -> int:
        try:
            return max(0, int(v))
        except (TypeError, ValueError):
            return 0


class RoutingResult(BaseModel):
    assignedManager: Optional[ManagerInfo]
    alternateManager: Optional[ManagerInfo]  # второй кандидат для Round Robin
    targetOffice: str
    reason: str
    appliedFilters: list[str]
    fallbackUsed: bool = False


# ─── Assistant models ─────────────────────────────────────────────────────────

class AssistantRequest(BaseModel):
    query: str
    context: Optional[dict] = None


class ChartDataset(BaseModel):
    label: str
    data: list[float | int]
    backgroundColor: Optional[list[str]] = None
    borderColor: Optional[str] = None


class ChartConfig(BaseModel):
    chartType: str
    title: str
    labels: list[str]
    datasets: list[ChartDataset]
    xLabel: Optional[str] = None
    yLabel: Optional[str] = None


class AssistantResponse(BaseModel):
    answer: str
    chart: Optional[ChartConfig] = None
    sql: Optional[str] = None
