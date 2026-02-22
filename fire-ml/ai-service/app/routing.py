"""
FIRE Routing Engine — логика распределения тикетов по ТЗ §3.2.

Каскад фильтров:
  1. Географический фильтр → ближайший офис (или 50/50 Астана/Алматы)
  2. Фильтр компетенций  → VIP-навык, должность, язык
  3. Weighted Round Robin → два кандидата с наименьшей нагрузкой
"""

import logging
from typing import Optional

from models import AnalyzeResponse, ManagerInfo, RoutingResult

logger = logging.getLogger(__name__)

# Числовой ранг должности (для сравнения tier)
_POSITION_TIER: dict[str, int] = {
    "Спец": 0,
    "Ведущий спец": 1,
    "Глав спец": 2,
}

# Коэффициент нагрузки: Глав спец получает меньше тикетов (0.5x),
# Спец — больше (1.5x). Взвешенная нагрузка = currentLoad * weight.
# Меньше взвешенная нагрузка → менеджер предпочтительнее.
_POSITION_LOAD_WEIGHT: dict[str, float] = {
    "Спец": 1.5,
    "Ведущий спец": 1.0,
    "Глав спец": 0.5,
}

# Офисы для правила 50/50 (иностранцы / неизвестный адрес)
_FALLBACK_OFFICES = ["астана", "алматы"]


# ─── Вспомогательные функции ─────────────────────────────────────────────────

def _weighted_load(manager: ManagerInfo) -> float:
    """Взвешенная нагрузка менеджера. Меньше = менее занят."""
    weight = _POSITION_LOAD_WEIGHT.get(manager.position, 1.0)
    return manager.currentLoad * weight


def _manager_tier(manager: ManagerInfo) -> int:
    return _POSITION_TIER.get(manager.position, 0)


def _filter_by_office(managers: list[ManagerInfo], office: str) -> list[ManagerInfo]:
    """Фильтр по бизнес-единице (офису). Нечувствителен к регистру."""
    target = office.lower().strip()
    return [m for m in managers if m.businessUnit.lower().strip() == target]


def _filter_by_skills(
    managers: list[ManagerInfo],
    required_skills: list[str],
    required_tier: Optional[str],
) -> list[ManagerInfo]:
    """
    Фильтр по компетенциям ТЗ §3.2.2:
    - Менеджер должен иметь ВСЕ required_skills
    - Должность менеджера должна быть >= required_tier
    """
    min_tier = _POSITION_TIER.get(required_tier, 0) if required_tier else 0
    result = []
    for m in managers:
        if _manager_tier(m) < min_tier:
            continue
        if not all(s in m.skills for s in required_skills):
            continue
        result.append(m)
    return result


def _select_top2(managers: list[ManagerInfo]) -> list[ManagerInfo]:
    """
    Выбирает двух менеджеров с наименьшей взвешенной нагрузкой.
    При равной нагрузке — стабильная сортировка по имени (детерминизм Round Robin).
    """
    return sorted(managers, key=lambda m: (_weighted_load(m), m.name))[:2]


# ─── Основная функция маршрутизации ──────────────────────────────────────────

def route_ticket(
    ticket: AnalyzeResponse,
    managers: list[ManagerInfo],
    rr_counter: int = 0,
) -> RoutingResult:
    """
    Полный каскад маршрутизации по ТЗ §3.2.

    Шаг 1 — Гео:
      - isAbroad=True OR confidence="unknown" → 50/50 Астана/Алматы (по rrCounter)
      - confidence="low" — адрес найден с низкой уверенностью, но офис определён →
        используем nearestOffice (NOT fallback)
      - Иначе → geo.nearestOffice

    Шаг 2 — Компетенции (каскадный fallback):
      2a. Все фильтры — requiredSkills + requiredManagerTier
      2b. Снимаем требование к должности (tier), оставляем навыки
      2c. Снимаем языковой навык (KZ/ENG), оставляем VIP
      2d. Снимаем все навыки — любой менеджер офиса
      2e. Снимаем требование к офису — любой менеджер системы

    Шаг 3 — Weighted Round Robin:
      Из top-2 кандидатов по взвешенной нагрузке выбираем
      candidates[rr_counter % len(candidates)]
    """
    applied_filters: list[str] = []
    fallback_used = False

    # ── Шаг 1: Географический фильтр ─────────────────────────────────────────
    use_fallback_geo = ticket.geo.isAbroad or ticket.geo.confidence == "unknown"

    if use_fallback_geo:
        # Правило 50/50 по ТЗ §3.2.1
        target_office = _FALLBACK_OFFICES[rr_counter % len(_FALLBACK_OFFICES)]
        applied_filters.append(f"geo:50/50→{target_office}")
        logger.debug("route: abroad/unknown → fallback geo %s", target_office)
    else:
        target_office = (ticket.geo.nearestOffice or "астана").lower().strip()
        applied_filters.append(f"geo:nearest→{target_office}")

    # ── Шаг 2: Компетентностный каскад ───────────────────────────────────────

    # Пул кандидатов начинается с менеджеров целевого офиса
    office_pool = _filter_by_office(managers, target_office)

    if not office_pool:
        # Офис не найден → попробуем оба штаб-квартирных офиса
        for alt in _FALLBACK_OFFICES:
            if alt != target_office:
                office_pool = _filter_by_office(managers, alt)
                if office_pool:
                    target_office = alt
                    applied_filters.append(f"geo:fallback_hq→{alt}")
                    fallback_used = True
                    break

    if not office_pool:
        # Совсем нет менеджеров ни в одном офисе
        office_pool = managers
        applied_filters.append("geo:all_offices")
        fallback_used = True

    required_skills = list(ticket.requiredSkills)
    required_tier = ticket.requiredManagerTier

    # 2a. Полный фильтр
    filtered = _filter_by_skills(office_pool, required_skills, required_tier)
    applied_filters.append(
        f"skills:{required_skills}+tier:{required_tier}"
    )

    # 2b. Снимаем требование к должности, оставляем все навыки
    if not filtered and required_tier:
        filtered = _filter_by_skills(office_pool, required_skills, None)
        if filtered:
            applied_filters.append("fallback:tier_relaxed")
            fallback_used = True

    # 2c. Снимаем языковой навык (KZ/ENG), сохраняем VIP + tier
    # Активируем только если в required_skills действительно был языковой навык
    language_skills = [s for s in required_skills if s in ("KZ", "ENG")]
    if not filtered and language_skills:
        vip_only = ["VIP"] if "VIP" in required_skills else []
        filtered = _filter_by_skills(office_pool, vip_only, required_tier)
        if filtered:
            applied_filters.append(f"fallback:language_{language_skills}_relaxed")
            fallback_used = True

    # 2c2. Снимаем языковой навык И должность
    if not filtered and language_skills and required_tier:
        vip_only = ["VIP"] if "VIP" in required_skills else []
        filtered = _filter_by_skills(office_pool, vip_only, None)
        if filtered:
            applied_filters.append("fallback:language+tier_relaxed")
            fallback_used = True

    # 2d. Снимаем все навыки — любой менеджер офиса
    if not filtered:
        filtered = office_pool
        applied_filters.append("fallback:all_skills_relaxed")
        fallback_used = True

    # 2e. Снимаем требование к офису — любой в системе
    if not filtered:
        filtered = managers
        applied_filters.append("fallback:all_offices_all_skills")
        fallback_used = True

    if not filtered:
        logger.error(
            "route: no managers available at all ticketId=%s", ticket.ticketId
        )
        return RoutingResult(
            assignedManager=None,
            alternateManager=None,
            targetOffice=target_office,
            reason="Нет доступных менеджеров в системе",
            appliedFilters=applied_filters,
            fallbackUsed=True,
        )

    # ── Шаг 3: Weighted Round Robin ───────────────────────────────────────────
    candidates = _select_top2(filtered)
    assigned = candidates[rr_counter % len(candidates)]
    alternate = (
        candidates[(rr_counter + 1) % len(candidates)]
        if len(candidates) > 1
        else None
    )

    reason_parts = [f"Офис: {target_office}"]
    if ticket.requiredSkills:
        reason_parts.append(f"Навыки: {', '.join(ticket.requiredSkills)}")
    if ticket.requiredManagerTier:
        reason_parts.append(f"Должность: {ticket.requiredManagerTier}")
    reason_parts.append(f"Нагрузка менеджера: {assigned.currentLoad}")
    if fallback_used:
        reason_parts.append("⚠ fallback применён")

    logger.info(
        "route: ticketId=%s office=%s manager=%s load=%d fallback=%s",
        ticket.ticketId,
        target_office,
        assigned.name,
        assigned.currentLoad,
        fallback_used,
    )

    return RoutingResult(
        assignedManager=assigned,
        alternateManager=alternate,
        targetOffice=target_office,
        reason=" | ".join(reason_parts),
        appliedFilters=applied_filters,
        fallbackUsed=fallback_used,
    )
