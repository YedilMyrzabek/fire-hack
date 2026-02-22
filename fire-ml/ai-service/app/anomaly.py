"""
Batch anomaly detection for FIRE AI Service.

Анализирует паттерны в группе тикетов и сигнализирует об аномалиях:
- POSSIBLE_OUTAGE    — массовые технические проблемы из одного города
- FRAUD_WAVE         — волна мошеннических обращений
- ESCALATION_STORM   — множество официальных претензий
- HIGH_PRIORITY_SPIKE — всплеск срочных тикетов
- SPAM_FLOOD         — спам-флуд
"""

import logging
from collections import Counter, defaultdict
from typing import Any

from models import AnalyzeResponse

logger = logging.getLogger(__name__)

# Пороги срабатывания
_OUTAGE_THRESHOLD = 3       # 3+ "Неработоспособность" из одного города
_FRAUD_THRESHOLD = 3        # 3+ "Мошеннические действия" в батче
_CLAIM_THRESHOLD = 3        # 3+ "Претензия" в батче
_HIGH_PRIO_THRESHOLD = 5    # 5+ тикетов с priority >= 8
_SPAM_THRESHOLD = 10        # 10+ спам-тикетов


def detect_anomalies(results: list[AnalyzeResponse]) -> list[dict[str, Any]]:
    """
    Проверяет список проанализированных тикетов на аномальные паттерны.
    Возвращает список аномалий (пустой если всё нормально).
    """
    if not results:
        return []

    anomalies: list[dict[str, Any]] = []

    # Счётчики по типу
    type_counter: Counter[str] = Counter(r.type for r in results)

    # Счётчики по типу × город
    city_type: dict[str, Counter[str]] = defaultdict(Counter)
    for r in results:
        city = r.geo.nearestOffice or r.geo.normalizedCity or "unknown"
        city_type[city][r.type] += 1

    # ── 1. Возможный сбой сервиса ────────────────────────────────────────────
    for city, types in city_type.items():
        count = types.get("Неработоспособность приложения", 0)
        if count >= _OUTAGE_THRESHOLD:
            severity = "critical" if count >= _OUTAGE_THRESHOLD * 2 else "high"
            anomalies.append({
                "flag": "POSSIBLE_OUTAGE",
                "city": city,
                "count": count,
                "severity": severity,
                "message": (
                    f"Возможный сбой сервиса: {count} обращений о неработоспособности "
                    f"приложения из офиса «{city}»"
                ),
            })
            logger.warning("POSSIBLE_OUTAGE detected city=%s count=%d", city, count)

    # ── 2. Волна мошенничества ───────────────────────────────────────────────
    fraud_count = type_counter.get("Мошеннические действия", 0)
    if fraud_count >= _FRAUD_THRESHOLD:
        fraud_tickets = [r for r in results if r.type == "Мошеннические действия"]
        fraud_offices = list({
            r.geo.nearestOffice or r.geo.normalizedCity or "unknown"
            for r in fraud_tickets
        })
        # Ищем тикеты с конкретными суммами — сигнал реального мошенничества
        with_amounts = [r for r in fraud_tickets if r.entities.get("amount")]
        anomalies.append({
            "flag": "FRAUD_WAVE",
            "count": fraud_count,
            "offices": fraud_offices,
            "ticketsWithAmounts": len(with_amounts),
            "severity": "critical",
            "message": (
                f"Волна мошенничества: {fraud_count} обращений в батче "
                f"({len(with_amounts)} с конкретными суммами). "
                f"Офисы: {', '.join(fraud_offices)}"
            ),
        })
        logger.warning("FRAUD_WAVE detected count=%d offices=%s", fraud_count, fraud_offices)

    # ── 3. Шторм претензий ───────────────────────────────────────────────────
    claim_count = type_counter.get("Претензия", 0)
    if claim_count >= _CLAIM_THRESHOLD:
        claim_tickets = [r for r in results if r.type == "Претензия"]
        # Претензии с дедлайнами — самые опасные
        with_deadlines = [r for r in claim_tickets if r.entities.get("deadline")]
        vip_claims = [r for r in claim_tickets if "VIP" in r.requiredSkills]
        severity = "critical" if (with_deadlines or vip_claims) else "high"
        anomalies.append({
            "flag": "ESCALATION_STORM",
            "count": claim_count,
            "withDeadlines": len(with_deadlines),
            "vipClaims": len(vip_claims),
            "severity": severity,
            "message": (
                f"Шторм претензий: {claim_count} официальных претензий в батче "
                f"({len(with_deadlines)} с дедлайнами, {len(vip_claims)} VIP)"
            ),
        })
        logger.warning("ESCALATION_STORM detected count=%d", claim_count)

    # ── 4. Всплеск срочных тикетов ───────────────────────────────────────────
    high_priority = [r for r in results if r.priority >= 8]
    if len(high_priority) >= _HIGH_PRIO_THRESHOLD:
        hp_types = Counter(r.type for r in high_priority)
        anomalies.append({
            "flag": "HIGH_PRIORITY_SPIKE",
            "count": len(high_priority),
            "byType": dict(hp_types),
            "severity": "high",
            "message": (
                f"Всплеск срочных обращений: {len(high_priority)} тикетов "
                f"с приоритетом 8+ в одном батче"
            ),
        })
        logger.warning("HIGH_PRIORITY_SPIKE detected count=%d", len(high_priority))

    # ── 5. Спам-флуд ─────────────────────────────────────────────────────────
    spam_count = type_counter.get("Спам", 0)
    if spam_count >= _SPAM_THRESHOLD:
        anomalies.append({
            "flag": "SPAM_FLOOD",
            "count": spam_count,
            "severity": "low",
            "message": f"Спам-флуд: {spam_count} спам-обращений в одном батче",
        })
        logger.info("SPAM_FLOOD detected count=%d", spam_count)

    return anomalies
