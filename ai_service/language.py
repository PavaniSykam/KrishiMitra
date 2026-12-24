"""Bilingual Telugu / English language detection and normalization helpers."""

from __future__ import annotations

import re
from typing import Literal

LanguageCode = Literal["en", "te"]

# Unicode block for Telugu script: U+0C00 to U+0C7F
_TELUGU_CHAR_RE = re.compile(r"[\u0C00-\u0C7F]")
_ALPHA_CHAR_RE = re.compile(r"[A-Za-z]")

_LANGUAGE_ALIASES: dict[str, LanguageCode] = {
    "en": "en",
    "eng": "en",
    "english": "en",
    "te": "te",
    "tel": "te",
    "telugu": "te",
    "తెలుగు": "te",
}

# Lightweight Telugu <-> English agricultural query expansion bridge.
# Improves TF-IDF retrieval when Telugu queries search English ICAR / SAU PDFs.
_TE_TO_EN_TERMS: list[tuple[str, str]] = [
    ("టమాటా", "tomato"),
    ("టమోటా", "tomato"),
    ("టొమాటో", "tomato"),
    ("మిర్చి", "chilli pepper capsicum"),
    ("మిరప", "chilli pepper capsicum"),
    ("పత్తి", "cotton"),
    ("ముందస్తు ఎండు తెగులు", "early blight alternaria solani"),
    ("ఎండు తెగులు", "blight wilt"),
    ("ఆలస్యపు ఎండు తెగులు", "late blight phytophthora infestans"),
    ("ఆకు ముడత", "leaf curl virus"),
    ("ఆకు మచ్చ", "leaf spot cercospora"),
    ("బూడిద తెగులు", "powdery mildew"),
    ("కాయ కుళ్ళు", "fruit rot anthracnose"),
    ("తామర పురుగులు", "thrips"),
    ("తెల్లదోమ", "whitefly"),
    ("పేనుబంక", "aphids"),
    ("గులాబీ రంగు పురుగు", "pink bollworm"),
    ("బొల్వార్మ్", "bollworm"),
    ("నల్ల మచ్చలు", "dark spots brown spots"),
    ("గోధుమ రంగు మచ్చలు", "brown spots concentric rings"),
    ("పసుపు రంగు", "yellowing chlorosis yellow discoloration"),
    ("వేరు కుళ్ళు", "root rot"),
    ("పూత దశ", "flowering stage"),
    ("మొలక దశ", "seedling stage"),
    ("కాయ దశ", "fruiting stage"),
    ("నివారణ", "prevention management control"),
    ("నియంత్రణ", "management control treatment"),
    ("మందు", "fungicide pesticide management"),
    ("లక్షణాలు", "symptoms"),
    ("తెగులు", "disease"),
    ("పురుగు", "pest insect"),
    ("ఆకు", "leaf foliage"),
]


def normalize_language(language: str | None, default: LanguageCode = "en") -> LanguageCode:
    """Normalize language names/codes ('Telugu', 'te', 'English', 'en') to 'en' or 'te'."""
    if not language:
        return default
    cleaned = language.strip().lower()
    if cleaned in _LANGUAGE_ALIASES:
        return _LANGUAGE_ALIASES[cleaned]
    if _TELUGU_CHAR_RE.search(language):
        return "te"
    return default


def detect_language(text: str | None, fallback: LanguageCode = "en") -> LanguageCode:
    """Detect Telugu vs English based on Unicode script distribution."""
    if not text or not text.strip():
        return fallback
    telugu_count = len(_TELUGU_CHAR_RE.findall(text))
    latin_count = len(_ALPHA_CHAR_RE.findall(text))
    if telugu_count == 0 and latin_count == 0:
        return fallback
    # Any meaningful presence of Telugu script indicates a Telugu or Te-English query.
    if telugu_count >= 2 or (telugu_count > 0 and telugu_count >= latin_count * 0.2):
        return "te"
    return "en"


def language_display_name(code: LanguageCode) -> str:
    """Return human-readable language name for prompts and responses."""
    return "Telugu" if code == "te" else "English"


def coordinate_language(
    preferred_language: str | None,
    detected_language: str | None,
    text: str | None = None,
) -> LanguageCode:
    """Coordinate final language between explicit user choice, Whisper detection, and text."""
    if preferred_language and preferred_language.strip().lower() not in {"auto", ""}:
        return normalize_language(preferred_language)
    if detected_language and detected_language.strip().lower() not in {"auto", ""}:
        norm = _LANGUAGE_ALIASES.get(detected_language.strip().lower())
        if norm:
            return norm
    return detect_language(text, fallback="en")


def expand_bilingual_query(query: str) -> str:
    """Expand Telugu agricultural terms with English equivalents for cross-lingual TF-IDF."""
    if not query or not _TELUGU_CHAR_RE.search(query):
        return query
    additions: list[str] = []
    for te_term, en_equiv in _TE_TO_EN_TERMS:
        if te_term in query:
            additions.append(en_equiv)
    if not additions:
        return query
    return f"{query} {' '.join(additions)}"


SUPPORTED_CROPS: tuple[str, ...] = ("tomato", "chilli", "cotton")

_CROP_ALIASES: dict[str, tuple[str, ...]] = {
    "tomato": ("tomato", "tomatoes", "టమాటా", "టమోటా", "టొమాటో"),
    "chilli": ("chilli", "chillies", "chili", "chilies", "chilly", "capsicum", "మిర్చి", "మిరప"),
    "cotton": ("cotton", "పత్తి"),
}


def normalize_crop(crop: str | None) -> str | None:
    """Normalize a crop name or subfolder label to 'tomato', 'chilli', or 'cotton'."""
    if not crop:
        return None
    cleaned = crop.strip().lower()
    for canonical, aliases in _CROP_ALIASES.items():
        if cleaned == canonical or cleaned in aliases:
            return canonical
    return None


def detect_crop(text: str | None) -> str | None:
    """Detect a single target crop from English or Telugu query text.

    Returns None when no supported crop is mentioned or when multiple crops are
    referenced (avoiding overly aggressive filtering on comparison queries).
    """
    if not text or not text.strip():
        return None
    lowered = text.lower()
    matched: set[str] = set()
    for canonical, aliases in _CROP_ALIASES.items():
        for alias in aliases:
            if _TELUGU_CHAR_RE.search(alias):
                if alias in lowered:
                    matched.add(canonical)
                    break
            elif re.search(rf"\b{re.escape(alias)}\b", lowered):
                matched.add(canonical)
                break
    return next(iter(matched)) if len(matched) == 1 else None
