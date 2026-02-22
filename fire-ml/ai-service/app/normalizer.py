import re
from typing import Optional

KEYBOARD_LAYOUT_MAP: dict[str, str] = {
    "q": "й", "w": "ц", "e": "у", "r": "к", "t": "е", "y": "н", "u": "г",
    "i": "ш", "o": "щ", "p": "з", "a": "ф", "s": "ы", "d": "в", "f": "а",
    "g": "п", "h": "р", "j": "о", "k": "л", "l": "д", "z": "я", "x": "ч",
    "c": "с", "v": "м", "b": "и", "n": "т", "m": "ь",
    "Q": "Й", "W": "Ц", "E": "У", "R": "К", "T": "Е", "Y": "Н", "U": "Г",
    "I": "Ш", "O": "Щ", "P": "З", "A": "Ф", "S": "Ы", "D": "В", "F": "А",
    "G": "П", "H": "Р", "J": "О", "K": "Л", "L": "Д", "Z": "Я", "X": "Ч",
    "C": "С", "V": "М", "B": "И", "N": "Т", "M": "Ь",
    "[": "х", "]": "ъ", ";": "ж", "'": "э", ",": "б", ".": "ю",
}

CYRILLIC_TO_LATIN: dict[str, str] = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "қ": "q", "ң": "ng", "ғ": "gh", "ү": "u", "ұ": "u", "ө": "o",
    "ә": "a", "і": "i",
}

ABBREVIATIONS: dict[str, str] = {
    "а-та": "алматы", "алма-ата": "алматы", "а-ата": "алматы",
    "укг": "усть-каменогорск", "уkg": "усть-каменогорск",
    "у-к": "усть-каменогорск", "уст-кам": "усть-каменогорск",
    "пп": "петропавловск", "п-павловск": "петропавловск",
    "кг": "костанай", "кгд": "костанай", "кст": "костанай",
    "сем": "семей", "semy": "семей",
    "кзо": "кызылорда", "кзл": "кызылорда",
    "uku": "уральск", "ора": "уральск",
    "тмр": "темиртау", "тмт": "темиртау",
    "экб": "экибастуз",
    "жзк": "жезказган",
    "нс": "астана", "нур": "астана", "нур-с": "астана",
}

NOISE_PREFIXES: list[str] = [
    "г.", "г ", "гор.", "гор ", "город ", "с.", "с ", "аул ", "а.", "п.",
    "пос.", "село ", "деревня ", "ст.", "ст-ца ", "пгт ", "пгт. ", "рп ",
]

NOISE_WORDS: list[str] = [
    "область", "обл.", "обл", "облысы", "район", "р-н", "р-на", "р-ну",
    "аудан", "округ", "муниципальный", "городской",
]

_RE_BRACKETS = re.compile(r"[\(\[][^\)\]]*[\)\]]")
_RE_SPACES = re.compile(r"\s+")


def _remove_noise(text: str) -> str:
    text_lower = text.lower()
    for prefix in NOISE_PREFIXES:
        if text_lower.startswith(prefix.lower()):
            text = text[len(prefix):]
            text_lower = text.lower()
            break
    text = _RE_BRACKETS.sub("", text)
    words = text.split()
    noise_lower = {n.lower() for n in NOISE_WORDS}
    filtered = [w for w in words if w.lower() not in noise_lower]
    return _RE_SPACES.sub(" ", " ".join(filtered)).strip()


def _fix_keyboard_layout(text: str) -> str:
    if not text:
        return text
    latin_chars = [ch for ch in text if ch in KEYBOARD_LAYOUT_MAP]
    if not latin_chars:
        return text
    if len(latin_chars) / len(text) > 0.6:
        return "".join(KEYBOARD_LAYOUT_MAP.get(ch, ch) for ch in text)
    return text


def _to_latin(text: str) -> str:
    return "".join(CYRILLIC_TO_LATIN.get(ch, ch) for ch in text)


def _extract_parts(text: str) -> list[str]:
    parts = re.split(r"[/|,;]| - | / ", text)
    return [p.strip() for p in parts if p.strip()]


def normalize(raw: Optional[str]) -> list[str]:
    if not raw:
        return []

    cleaned = raw.lower().strip()
    cleaned = cleaned.replace("ё", "е")
    cleaned = _RE_SPACES.sub(" ", cleaned).strip()

    if cleaned in ABBREVIATIONS:
        return [ABBREVIATIONS[cleaned]]

    cleaned = _remove_noise(cleaned)
    if not cleaned:
        return []

    parts = _extract_parts(cleaned)
    if len(parts) > 1:
        results: list[str] = []
        seen_set: set[str] = set()
        for part in parts:
            for sub in normalize(part):
                if sub and sub not in seen_set:
                    seen_set.add(sub)
                    results.append(sub)
        return results

    candidates = [cleaned]

    fixed = _fix_keyboard_layout(cleaned)
    if fixed != cleaned:
        candidates.append(fixed)

    latin = _to_latin(cleaned)
    if latin and latin != cleaned:
        candidates.append(latin)

    seen: set[str] = set()
    result: list[str] = []
    for c in candidates:
        if c and c not in seen:
            seen.add(c)
            result.append(c)
    return result
