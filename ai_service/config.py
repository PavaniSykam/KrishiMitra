"""Centralized configuration for KrishiMitra Phase 1 AI & RAG services."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
AI_SERVICE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = AI_SERVICE_ROOT.parent

load_dotenv(PROJECT_ROOT / "backend" / ".env", override=False)

DEFAULT_ASSESSMENT_DISCLAIMER_EN = (
    "Possible, not confirmed. Not a calibrated medical-style probability; "
    "expert consultation may be needed."
)
DEFAULT_ASSESSMENT_DISCLAIMER_TE = (
    "ఇది సాధ్యమైన అంచనా మాత్రమే, నిర్ధారణ కాదు. ఇది వైద్య స్థాయి ఖచ్చితమైన సంభావ్యత కాదు; "
    "నిపుణుల సలహా అవసరం కావచ్చు. "
    "(Possible, not confirmed. Not a calibrated medical-style probability; "
    "expert consultation may be needed.)"
)

DEFAULT_EXPERT_NOTE_EN = (
    "Please consult your nearest Krishi Vigyan Kendra (KVK), Agricultural Officer, "
    "or State Agricultural University extension specialist before applying chemical treatments."
)
DEFAULT_EXPERT_NOTE_TE = (
    "రసాయన మందులు వాడే ముందు దయచేసి మీ సమీప కృషి విజ్ఞాన కేంద్రం (KVK), వ్యవసాయ అధికారి "
    "లేదా వ్యవసాయ విశ్వవిద్యాలయ విస్తరణ నిపుణులను సంప్రదించండి."
)

RETAKE_IMAGE_PROMPT_EN = (
    "The image is not clear enough for reliable analysis. Please retake the photo in bright "
    "natural daylight, hold the camera steady 15-25 cm from the affected leaf, keep the leaf "
    "in sharp focus, and avoid shadows or glare."
)
DEFAULT_WEATHER_DISCLAIMER_EN = (
    "Weather-based advisory is preliminary guidance based on current observations and forecast data. "
    "Weather conditions alone do not confirm any crop disease; consult your local KVK or Agricultural Officer "
    "before high-risk interventions or chemical applications."
)
DEFAULT_WEATHER_DISCLAIMER_TE = (
    "వాతావరణ ఆధారిత సలహా ప్రస్తుత పరిశీలనలు మరియు అంచనా డేటాపై ఆధారపడిన ప్రాథమిక మార్గదర్శకత్వం మాత్రమే. "
    "వాతావరణం మాత్రమే ఏ పంట తెగులును నిర్ధారించదు; అధిక-ప్రమాద చర్యలు లేదా రసాయన మందులు వాడే ముందు "
    "దయచేసి మీ సమీప KVK లేదా వ్యవసాయ అధికారిని సంప్రదించండి."
)

RETAKE_IMAGE_PROMPT_TE = (
    "ఖచ్చితమైన విశ్లేషణకు ఫోటో స్పష్టంగా లేదు. దయచేసి ప్రకాశవంతమైన పగటి వెలుతురులో, "
    "ప్రభావిత ఆకుకు 15-25 సెం.మీ దూరం నుండి ఫోటో తీయండి. కెమెరా కదలకుండా ఉంచి, "
    "నీడలు లేదా వెలుగు ప్రతిబింబాలు లేకుండా స్పష్టమైన ఫోటోను అప్‌లోడ్ చేయండి."
)


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    # Groq API
    groq_api_key: str | None = field(default_factory=lambda: os.getenv("GROQ_API_KEY") or None)
    groq_vision_model: str = field(
        default_factory=lambda: os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")
    )
    groq_llm_model: str = field(
        default_factory=lambda: os.getenv("GROQ_LLM_MODEL", "openai/gpt-oss-20b")
    )
    groq_whisper_model: str = field(
        default_factory=lambda: os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3")
    )
    groq_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("GROQ_TIMEOUT_SECONDS", "60"))
    )

    # Image validation thresholds
    max_image_size_mb: float = field(
        default_factory=lambda: float(os.getenv("MAX_IMAGE_SIZE_MB", "10"))
    )
    min_image_width: int = field(default_factory=lambda: int(os.getenv("MIN_IMAGE_WIDTH", "224")))
    min_image_height: int = field(default_factory=lambda: int(os.getenv("MIN_IMAGE_HEIGHT", "224")))
    min_blur_variance: float = field(
        default_factory=lambda: float(os.getenv("MIN_BLUR_VARIANCE", "35.0"))
    )
    min_brightness: float = field(default_factory=lambda: float(os.getenv("MIN_BRIGHTNESS", "35.0")))
    max_brightness: float = field(default_factory=lambda: float(os.getenv("MAX_BRIGHTNESS", "235.0")))
    min_contrast_std: float = field(
        default_factory=lambda: float(os.getenv("MIN_CONTRAST_STD", "15.0"))
    )

    # RAG settings (Phase 1 agriculture knowledge base)
    rag_top_k: int = field(default_factory=lambda: int(os.getenv("RAG_TOP_K", "4")))
    rag_chunk_size: int = field(default_factory=lambda: int(os.getenv("RAG_CHUNK_SIZE", "800")))
    rag_chunk_overlap: int = field(
        default_factory=lambda: int(os.getenv("RAG_CHUNK_OVERLAP", "120"))
    )
    rag_min_score: float = field(default_factory=lambda: float(os.getenv("RAG_MIN_SCORE", "0.08")))
    agriculture_kb_dir: Path = field(
        default_factory=lambda: _resolve_path(
            os.getenv("AGRICULTURE_KB_DIR", "ai_service/knowledge_base/agriculture")
        )
    )
    agriculture_index_dir: Path = field(
        default_factory=lambda: _resolve_path(
            os.getenv("AGRICULTURE_INDEX_DIR", "ai_service/index_store")
        )
    )

    # Weather (Open-Meteo, Module 5)
    open_meteo_forecast_url: str = field(
        default_factory=lambda: os.getenv(
            "OPEN_METEO_FORECAST_URL", "https://api.open-meteo.com/v1/forecast"
        )
    )
    open_meteo_geocoding_url: str = field(
        default_factory=lambda: os.getenv(
            "OPEN_METEO_GEOCODING_URL", "https://geocoding-api.open-meteo.com/v1/search"
        )
    )
    weather_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("WEATHER_TIMEOUT_SECONDS", "15"))
    )
    weather_forecast_days: int = field(
        default_factory=lambda: int(os.getenv("WEATHER_FORECAST_DAYS", "5"))
    )

    # Audio validation (Groq Whisper limit is 25 MB)
    max_audio_size_mb: float = field(
        default_factory=lambda: float(os.getenv("MAX_AUDIO_SIZE_MB", "25"))
    )

    # Observability (Langfuse)
    langfuse_public_key: str | None = field(
        default_factory=lambda: os.getenv("LANGFUSE_PUBLIC_KEY") or None
    )
    langfuse_secret_key: str | None = field(
        default_factory=lambda: os.getenv("LANGFUSE_SECRET_KEY") or None
    )
    langfuse_host: str = field(
        default_factory=lambda: os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    )


def _resolve_path(raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else PROJECT_ROOT / path


def get_settings() -> Settings:
    """Return a fresh Settings snapshot from current environment variables."""
    return Settings()
