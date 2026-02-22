import logging
import math
import re
from typing import Optional

import httpx

from models import Address, GeoResult
from normalizer import normalize

logger = logging.getLogger(__name__)

# ─── Страны ───────────────────────────────────────────────────────────────────

_KAZAKH_COUNTRIES: frozenset[str] = frozenset({
    "казахстан", "kazakhstan", "kz", "қазақстан", "казахской",
    "республика казахстан", "republic of kazakhstan",
    # Дополнительные варианты из CSV
    "казах", "қазақ", "rk", "рк", "кз",
    "казахская", "казахстанская", "казахстанской",
    "қазақстан республикасы", "казахстан республикасы",
})

_FOREIGN_INDICATORS: frozenset[str] = frozenset({
    # СНГ
    "россия", "russia", "rf", "рф", "russian federation",
    "украина", "ukraine", "ua",
    "беларусь", "belarus", "by",
    "узбекистан", "uzbekistan", "uz",
    "кыргызстан", "kyrgyzstan", "kg",
    "азербайджан", "azerbaijan", "az",
    "грузия", "georgia", "ge",
    "армения", "armenia", "am",
    "молдова", "moldova", "md",
    "таджикистан", "tajikistan", "tj",
    "туркменистан", "turkmenistan", "tm",
    # Дальнее зарубежье
    "usa", "united states", "us",
    "germany", "германия", "de",
    "china", "китай", "cn",
    "uk", "united kingdom", "великобритания", "gb",
    "france", "франция", "fr",
    "turkey", "турция", "tr",
    "dubai", "uae", "оаэ", "ae",
    "israel", "израиль", "il",
    "canada", "канада", "ca",
    "australia", "австралия", "au",
    "italy", "италия", "it",
    "spain", "испания", "es",
    "netherlands", "нидерланды", "nl",
    "poland", "польша", "pl",
    "czech", "чехия", "cz",
    "sweden", "швеция", "se",
    "norway", "норвегия", "no",
    "finland", "финляндия", "fi",
    "switzerland", "швейцария", "ch",
    "austria", "австрия", "at",
    "japan", "япония", "jp",
    "south korea", "корея", "kr",
    "singapore", "сингапур", "sg",
    "malaysia", "малайзия", "my",
})

# ─── Города офисов ───────────────────────────────────────────────────────────

OFFICE_CITIES: dict[str, tuple[float, float]] = {
    "актау": (43.6571, 51.1522),
    "актобе": (50.2839, 57.1670),
    "алматы": (43.2220, 76.8512),
    "астана": (51.1811, 71.4460),
    "атырау": (47.1167, 51.8833),
    "караганда": (49.8047, 73.0858),
    "кокшетау": (53.2833, 69.3833),
    "костанай": (53.2141, 63.6325),
    "кызылорда": (44.8479, 65.5088),
    "павлодар": (52.2833, 76.9667),
    "петропавловск": (54.8667, 69.1667),
    "тараз": (42.9000, 71.3667),
    "уральск": (51.2333, 51.3667),
    "усть-каменогорск": (49.9800, 82.6100),
    "шымкент": (42.3167, 69.5950),
}

ALL_CITIES: dict[str, tuple[float, float]] = {
    **OFFICE_CITIES,
    "семей": (50.4111, 80.2275),
    "туркестан": (43.2972, 68.2728),
    "экибастуз": (51.7218, 75.3245),
    "жезказган": (47.7957, 67.7122),
    "балхаш": (46.8479, 74.9852),
    "рудный": (52.9634, 63.1260),
    "темиртау": (50.0611, 72.9647),
    "талдыкорган": (45.0166, 78.3721),
    "жанаозен": (43.3366, 52.8557),
    "степногорск": (52.3453, 71.8931),
    "риддер": (50.3428, 83.5206),
    "аксу": (52.4383, 76.9087),
    "сатпаев": (47.9057, 67.5319),
    "каскелен": (43.1968, 76.6179),
    "конаев": (43.8694, 77.0822),
    "капчагай": (43.8694, 77.0822),
    "шардара": (41.2600, 68.0500),
    "арысь": (42.4275, 68.8059),
    "кентау": (43.5167, 68.5000),
    "ленгер": (42.1833, 69.8833),
    "шу": (43.5896, 73.7632),
    "жаркент": (44.1641, 80.0063),
    "сарыагаш": (41.4590, 69.1565),
    "хромтау": (50.2783, 58.4445),
    "алга": (49.9010, 57.3368),
    "кандыагаш": (49.4741, 57.4229),
    "байконур": (45.6181, 63.3146),
    "арал": (46.7958, 61.6667),
    "казалинск": (45.7606, 62.1078),
    "жосалы": (46.0000, 64.5000),
    "отеген батыр": (43.3500, 77.1167),
    "есик": (43.3654, 77.4327),
    "талгар": (43.3068, 77.2368),
    "балыкши": (47.0683, 51.8796),
    "кульсары": (46.9922, 54.0189),
    "шалкар": (47.8333, 59.6000),
    "аксай": (51.1762, 53.0062),
    "державинск": (51.1000, 66.3167),
    "лисаковск": (52.6500, 62.5000),
    "зыряновск": (49.7272, 84.2686),
    "серебрянск": (49.7000, 82.2000),
    "шемонаиха": (50.6333, 81.9167),
    "макинск": (52.6333, 70.4167),
    "атбасар": (51.8000, 68.3500),
    "есиль": (51.9333, 66.4000),
    "щучинск": (52.9333, 70.2000),
    "бурабай": (52.8833, 70.0333),
    "мамлютка": (54.6667, 68.5833),
    "тайынша": (53.8500, 69.7667),
    "булаево": (54.9000, 70.4500),
    "жетыген": (43.6667, 76.9333),
    "ушарал": (45.2000, 80.9333),
    "сарканд": (45.4167, 79.9167),
    "текели": (44.8500, 78.7667),
    "глубокое": (50.1500, 82.3167),
    "зайсан": (47.4712, 84.8717),
    "боралдай": (43.3167, 76.9167),
    "шахтинск": (49.7028, 72.5864),
    "абай": (49.6389, 72.8572),
    "приозерск": (46.0500, 74.0000),
    "форт-шевченко": (44.5139, 50.2650),
    "бейнеу": (45.3167, 55.1000),
    "жанатас": (43.8333, 70.4167),
    "каратау": (43.1833, 70.6167),
    "шолаккорган": (42.8167, 70.6500),
    "байдибек": (42.4833, 70.3000),
    "жаңаөзен": (43.3366, 52.8557),
    "сарань": (49.7833, 72.8667),
    "топар": (49.6500, 73.0833),
    "агадырь": (48.2800, 72.8700),
    "каражал": (47.9583, 70.7917),
    "ерейментау": (51.6167, 73.1000),
    "шортанды": (51.6333, 71.0333),
    "косшы": (51.1900, 71.4400),
    "отар": (43.5333, 75.2167),
    "илийск": (43.9167, 77.0833),
    "байтерек": (51.3000, 71.5500),
    "усть-таловка": (52.1000, 76.3000),
    "красный яр": (51.5000, 71.0000),
    "осакаровка": (50.5833, 72.5500),
    "кыргауылды": (43.1833, 76.8500),
    "кокпекты": (48.7500, 82.3167),
    "тургень": (43.4100, 77.4000),
    "бескарагай": (49.2500, 78.2000),
    "индербор": (48.7000, 51.7500),
    "бадам": (42.3000, 69.6000),
    "кокпек": (43.5000, 79.0000),
}

ALIAS_MAP: dict[str, str] = {
    "алма-ата": "алматы",
    "almaty": "алматы",
    "alma-ata": "алматы",
    "алма ата": "алматы",
    "шимкент": "шымкент",
    "shimkent": "шымкент",
    "shymkent": "шымкент",
    "chimkent": "шымкент",
    "цвлощлуте": "шымкент",
    "цыьлшутеу": "шымкент",
    "семипалатинск": "семей",
    "семипалатинская": "семей",
    "абайская": "семей",
    "semey": "семей",
    "semei": "семей",
    "semipalatinsk": "семей",
    "нур-султан": "астана",
    "нурсултан": "астана",
    "нур султан": "астана",
    "nur-sultan": "астана",
    "nursultan": "астана",
    "astana": "астана",
    "fstana": "астана",
    "кокчетав": "кокшетау",
    "kokchetav": "кокшетау",
    "kokshetau": "кокшетау",
    "актюбинск": "актобе",
    "aktobe": "актобе",
    "aktyubinsk": "актобе",
    "петропавл": "петропавловск",
    "petropavlovsk": "петропавловск",
    "северо-казахстанская": "петропавловск",
    "ско": "петропавловск",
    "oral": "уральск",
    "uralsk": "уральск",
    "atyrau": "атырау",
    "гурьев": "атырау",
    "mangystau": "атырау",
    "mangistau": "атырау",
    "актав": "актау",
    "aktau": "актау",
    "pavlodar": "павлодар",
    "karaganda": "кызылорда",
    "karagandy": "кызылорда",
    "усть каменогорск": "усть-каменогорск",
    "ust-kamenogorsk": "усть-каменогорск",
    "oskemen": "усть-каменогорск",
    "вко": "усть-каменогорск",
    "восточно-казахстанская": "усть-каменогорск",
    "dzhambul": "тараз",
    "zhambyl": "тараз",
    "taraz": "тараз",
    "kustanay": "костанай",
    "kostanay": "костанай",
    "kyzylorda": "кызылорда",
    "капчагай": "конаев",
    "taldykorgan": "талдыкорган",
    "талды-курган": "талдыкорган",
    "талды курган": "талдыкорган",
    "taldy": "талдыкорган",
    "жезказган": "жезказган",
    "zhezkazgan": "жезказган",
    "жана-озен": "жанаозен",
    "zhanaozen": "жанаозен",
    "turkestan": "туркестан",
    "ekibastuz": "экибастуз",
    "balkhash": "балхаш",
    "rudny": "рудный",
    "ridder": "риддер",
    "semei": "семей",
    "юко": "шымкент",
    "южно-казахстанская": "шымкент",
    "fkмfен": "алматы",
    "fдьfen": "алматы",
}

_SKIP_VALUES = {"nan", "none", "null", "-", "", "нет", "n/a", "не указан", "не указано", "—", "–"}

_CYRILLIC_TO_LATIN: dict[str, str] = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s",
    "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch",
    "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e",
    "ю": "yu", "я": "ya", "қ": "q", "ң": "ng", "ғ": "gh", "ү": "u",
    "ұ": "u", "ө": "o", "ә": "a", "і": "i", "ё": "e",
}

_RE_PARENS = re.compile(r"\([^)]*\)")
_RE_OBL = re.compile(r"\s*обл\.?\s*$", re.IGNORECASE)
_RE_G_PREFIX = re.compile(r"^г\.?\s+", re.IGNORECASE)


def _levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        return _levenshtein(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (ca != cb)))
        prev = curr
    return prev[-1]


def _fuzzy_match(
    query: str, candidates: dict[str, tuple[float, float]]
) -> Optional[tuple[str, tuple[float, float], float]]:
    best_name: Optional[str] = None
    best_coords: Optional[tuple[float, float]] = None
    best_score = 0.0
    for name, coords in candidates.items():
        dist = _levenshtein(query, name)
        max_len = max(len(query), len(name))
        score = 1.0 - dist / max_len if max_len > 0 else 1.0
        if score > best_score:
            best_score = score
            best_name = name
            best_coords = coords
    if best_score >= 0.75 and best_name and best_coords:
        return best_name, best_coords, best_score
    return None


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


def get_nearest_office(lat: float, lon: float) -> str:
    return min(OFFICE_CITIES, key=lambda city: _haversine(lat, lon, *OFFICE_CITIES[city]))


def _clean_field(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    text = _RE_PARENS.sub("", text).strip()
    text = _RE_G_PREFIX.sub("", text).strip()
    text = _RE_OBL.sub("", text).strip()
    normalized = text.lower()
    if normalized in _SKIP_VALUES or not normalized:
        return None
    return text


def _detect_abroad(country_raw: str) -> bool:
    """
    Определяет, является ли страна иностранной (не Казахстан).
    Возвращает True ТОЛЬКО если страна явно опознана как иностранная.

    Политика: fail-safe к False — лучше неправильно назначить ближайший офис,
    чем потерять тикет через правило 50/50 из-за нераспознанной страны.
    """
    c = country_raw.lower().strip()
    # Убираем пунктуацию
    c = re.sub(r"[.\-,]", " ", c).strip()

    if not c:
        return False

    # Явно КЗ — не заграница
    if any(kz in c for kz in _KAZAKH_COUNTRIES):
        return False

    # Явный иностранный индикатор
    for indicator in _FOREIGN_INDICATORS:
        if indicator in c:
            logger.debug("_detect_abroad: foreign indicator %r found in %r", indicator, c)
            return True

    # Нераспознанная страна — считаем внутренней (fail-safe)
    # Гео-поиск по city/region всё равно отработает
    logger.debug("_detect_abroad: unrecognized country %r → treat as domestic", c)
    return False


def _lookup_candidates(raw: str) -> Optional[tuple[float, float, str, str]]:
    candidates = normalize(raw)
    logger.debug("_lookup_candidates raw=%r candidates=%s", raw, candidates)

    for candidate in candidates:
        alias = ALIAS_MAP.get(candidate)
        if alias:
            candidate = alias

        if candidate in ALL_CITIES:
            lat, lon = ALL_CITIES[candidate]
            return lat, lon, candidate, "high"

        for city_key, (lat, lon) in ALL_CITIES.items():
            if len(candidate) >= 4 and (
                city_key.startswith(candidate) or candidate.startswith(city_key)
            ):
                return lat, lon, city_key, "medium"

        result = _fuzzy_match(candidate, ALL_CITIES)
        if result:
            name, (lat, lon), _ = result
            return lat, lon, name, "medium"

    return None


def _extract_parts(text: str) -> list[str]:
    parts = re.split(r"[/,|;]", text)
    result = []
    for p in parts:
        cleaned = _clean_field(p)
        if cleaned and len(cleaned) >= 2:
            result.append(cleaned)
    return result


async def _nominatim(address: str) -> Optional[tuple[float, float, str]]:
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": address + ", Kazakhstan", "format": "json", "limit": 1, "countrycodes": "kz"}
    headers = {"User-Agent": "FIRE-AI-Service/1.0"}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            data = resp.json()
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", address)
    except Exception:
        pass
    return None


async def geocode(address: Optional[Address]) -> GeoResult:
    if address is None:
        logger.info("geocode: address=None → confidence=unknown")
        return GeoResult(confidence="unknown")

    # ── Проверка страны ──────────────────────────────────────────────────────
    country_raw = _clean_field(address.country)
    is_abroad = False
    if country_raw:
        is_abroad = _detect_abroad(country_raw)
        if is_abroad:
            logger.info("geocode: foreign country=%r → isAbroad=True, skipping geo lookup", country_raw)
            return GeoResult(confidence="unknown", isAbroad=True)

    city = _clean_field(address.city)
    region = _clean_field(address.region)
    street = _clean_field(address.street)

    # INFO-уровень чтобы видеть входные данные даже без DEBUG режима
    logger.info(
        "geocode input: country=%r city=%r region=%r street=%r",
        country_raw, city, region, street,
    )

    for field in [city, region]:
        if not field:
            continue

        if "/" in field or "," in field:
            for part in _extract_parts(field):
                found = _lookup_candidates(part)
                if found:
                    lat, lon, name, confidence = found
                    nearest = get_nearest_office(lat, lon)
                    logger.debug("geocode composite match %r → %r (%s) office=%s", part, name, confidence, nearest)
                    return GeoResult(lat=lat, lon=lon, normalizedCity=name, confidence=confidence,
                                     nearestOffice=nearest, isAbroad=False)

        found = _lookup_candidates(field)
        if found:
            lat, lon, name, confidence = found
            nearest = get_nearest_office(lat, lon)
            logger.debug("geocode match %r → %r (%s) office=%s", field, name, confidence, nearest)
            return GeoResult(lat=lat, lon=lon, normalizedCity=name, confidence=confidence,
                             nearestOffice=nearest, isAbroad=False)

    address_parts = [p for p in [city, region, street] if p]
    if address_parts:
        nom = await _nominatim(", ".join(address_parts))
        if nom:
            lat, lon, name = nom
            nearest = get_nearest_office(lat, lon)
            return GeoResult(lat=lat, lon=lon, normalizedCity=name, confidence="medium",
                             nearestOffice=nearest, isAbroad=False)

    if region:
        for word in region.split():
            if len(word) >= 4:
                found = _lookup_candidates(word)
                if found:
                    lat, lon, name, _ = found
                    nearest = get_nearest_office(lat, lon)
                    return GeoResult(lat=lat, lon=lon, normalizedCity=name, confidence="low",
                                     nearestOffice=nearest, isAbroad=False)

    if city:
        for word in city.split():
            if len(word) >= 4:
                found = _lookup_candidates(word)
                if found:
                    lat, lon, name, _ = found
                    nearest = get_nearest_office(lat, lon)
                    return GeoResult(lat=lat, lon=lon, normalizedCity=name, confidence="low",
                                     nearestOffice=nearest, isAbroad=False)

    logger.info(
        "geocode: no match found for country=%r city=%r region=%r → confidence=unknown",
        country_raw, city, region,
    )
    return GeoResult(confidence="unknown", isAbroad=False)
