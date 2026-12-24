"""Module 4: Voice Transcription Support (Groq Whisper `whisper-large-v3`).

Supports bilingual Telugu (`te`) and English (`en`) audio transcription and
direct handoff to Module 3's document-grounded RAG advisory chatbot.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import BinaryIO, Union

from ..config import Settings, get_settings
from ..groq_client import GroqClientWrapper, GroqConfigurationError
from ..language import coordinate_language, normalize_language
from ..observability import ObservabilityClient
from ..schemas import VoiceAdvisoryResponse, VoiceTranscriptionResponse
from .rag_pipeline import RAGAdvisorService

logger = logging.getLogger(__name__)

AudioInput = Union[bytes, str, Path, BinaryIO]

SUPPORTED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".mp4"}

_WHISPER_AGRI_PROMPT = (
    "KrishiMitra agricultural query in Telugu or English about crops such as "
    "Tomato, Chilli, Cotton (టమాటా, మిర్చి, పత్తి), early blight, leaf curl, "
    "yellow spots, pests, flowering stage, prevention, and management."
)


class AudioValidationError(ValueError):
    """Raised when an audio input is missing, unsupported, empty, oversized, or unreadable."""


class VoiceServiceError(RuntimeError):
    """Raised when the upstream voice transcription provider fails safely."""

    def __init__(self, message: str, *, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


def _translate_whisper_error(exc: Exception) -> Exception:
    """Map upstream Groq/network errors into safe AudioValidationError or VoiceServiceError."""
    if isinstance(exc, (GroqConfigurationError,)):
        return VoiceServiceError(
            "Voice transcription service is currently unavailable.",
            status_code=503,
        )
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return VoiceServiceError(
            "Voice transcription service is temporarily unavailable. Please try again later.",
            status_code=503,
        )

    try:
        from groq import (  # type: ignore[import-not-found]
            APIConnectionError,
            APIStatusError,
            APITimeoutError,
            AuthenticationError,
            BadRequestError,
            PermissionDeniedError,
            RateLimitError,
        )
    except ImportError:  # pragma: no cover
        return exc

    if isinstance(exc, BadRequestError):
        body_text = f"{getattr(exc, 'body', '')} {exc}".lower()
        if "invalid_media_file" in body_text or "could not process file" in body_text or "invalid media" in body_text:
            return AudioValidationError(
                "Invalid or unreadable audio file. Please upload a valid audio recording."
            )
        return VoiceServiceError(
            "Voice transcription request could not be processed.",
            status_code=502,
        )
    if isinstance(exc, (AuthenticationError, PermissionDeniedError)):
        return VoiceServiceError(
            "Voice transcription service is currently unavailable.",
            status_code=503,
        )
    if isinstance(exc, (RateLimitError, APITimeoutError, APIConnectionError)):
        return VoiceServiceError(
            "Voice transcription service is temporarily unavailable. Please try again later.",
            status_code=503,
        )
    if isinstance(exc, APIStatusError):
        return VoiceServiceError(
            "Voice transcription service encountered an error. Please try again later.",
            status_code=502,
        )
    return exc


def _load_audio_bytes(audio_input: AudioInput, file_name: str | None) -> tuple[bytes, str]:
    if isinstance(audio_input, (str, Path)):
        path = Path(audio_input)
        if not path.exists():
            raise AudioValidationError(f"Audio file not found: {path}")
        raw = path.read_bytes()
        resolved_name = file_name or path.name
    elif isinstance(audio_input, (bytes, bytearray)):
        raw = bytes(audio_input)
        resolved_name = file_name or "query.wav"
    elif hasattr(audio_input, "read"):
        raw = audio_input.read()
        if isinstance(raw, bytearray):
            raw = bytes(raw)
        resolved_name = file_name or getattr(audio_input, "name", None) or "query.wav"
    else:
        raise AudioValidationError(f"Unsupported audio input type: {type(audio_input).__name__}")

    if not raw:
        raise AudioValidationError("Audio data is empty.")

    ext = Path(resolved_name).suffix.lower()
    if ext not in SUPPORTED_AUDIO_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_AUDIO_EXTENSIONS))
        raise AudioValidationError(
            f"Unsupported audio format '{ext or 'unknown'}'. Supported formats: {allowed}."
        )
    return raw, Path(resolved_name).name


class VoiceService:
    """Transcribes Telugu/English farmer audio with Groq Whisper and routes to RAG."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        groq_client: GroqClientWrapper | None = None,
        rag_advisor: RAGAdvisorService | None = None,
        observability: ObservabilityClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.groq = groq_client or GroqClientWrapper(self.settings)
        self.rag_advisor = rag_advisor
        self.obs = observability or ObservabilityClient(self.settings)

    def transcribe(
        self,
        audio_input: AudioInput,
        *,
        file_name: str | None = None,
        language_hint: str | None = None,
        prompt: str | None = _WHISPER_AGRI_PROMPT,
    ) -> VoiceTranscriptionResponse:
        """Transcribe Telugu or English speech using Groq `whisper-large-v3`."""
        raw_bytes, resolved_name = _load_audio_bytes(audio_input, file_name)
        max_bytes = int(self.settings.max_audio_size_mb * 1024 * 1024)
        if len(raw_bytes) > max_bytes:
            raise AudioValidationError(
                f"Audio file size ({len(raw_bytes) / (1024 * 1024):.2f} MB) exceeds "
                f"limit of {self.settings.max_audio_size_mb:.0f} MB."
            )

        whisper_lang: str | None = None
        if language_hint and language_hint.strip().lower() not in {"auto", ""}:
            whisper_lang = normalize_language(language_hint)

        with self.obs.trace(
            "module4_voice_transcription",
            input_data={
                "file_name": resolved_name,
                "language_hint": whisper_lang,
                "bytes": len(raw_bytes),
            },
            tags=["krishimitra", "phase1", "module4", "whisper"],
        ) as trace_ctx:
            logger.info("Transcribing audio '%s' (lang_hint=%s)", resolved_name, whisper_lang)
            try:
                result = self.groq.transcribe_audio(
                    file_name=resolved_name,
                    audio_bytes=raw_bytes,
                    model=self.settings.groq_whisper_model,
                    language=whisper_lang,
                    prompt=prompt,
                )
            except Exception as exc:
                mapped = _translate_whisper_error(exc)
                if mapped is not exc:
                    logger.warning(
                        "Whisper transcription failed (model=%s, error_type=%s)",
                        self.settings.groq_whisper_model,
                        type(exc).__name__,
                    )
                    raise mapped from None
                raise

            text = str(result.get("text") or "").strip()
            raw_detected = result.get("language")
            raw_detected_str = str(raw_detected).strip() if raw_detected else None
            duration = result.get("duration")
            duration_val = float(duration) if isinstance(duration, (int, float)) else None

            final_lang = coordinate_language(
                preferred_language=whisper_lang,
                detected_language=raw_detected_str,
                text=text,
            )

            response = VoiceTranscriptionResponse(
                text=text,
                language=final_lang,
                detected_language_raw=raw_detected_str,
                model_used=self.settings.groq_whisper_model,
                duration_seconds=duration_val,
            )
            trace_ctx["model"] = self.settings.groq_whisper_model
            trace_ctx["output"] = response.model_dump()
            return response

    def transcribe_and_advise(
        self,
        audio_input: AudioInput,
        *,
        file_name: str | None = None,
        preferred_language: str | None = None,
        rag_advisor: RAGAdvisorService | None = None,
        top_k: int | None = None,
        context_hint: str | None = None,
    ) -> VoiceAdvisoryResponse:
        """Transcribe farmer voice audio and pass directly into Module 3 RAG advisor."""
        advisor = rag_advisor or self.rag_advisor
        if advisor is None:
            raise RuntimeError(
                "RAGAdvisorService is required for transcribe_and_advise(). "
                "Pass it to VoiceService(...) or to this method."
            )

        hint = (
            preferred_language
            if preferred_language and preferred_language.strip().lower() not in {"auto", ""}
            else None
        )
        transcription = self.transcribe(
            audio_input,
            file_name=file_name,
            language_hint=hint,
        )
        final_lang = coordinate_language(
            preferred_language=preferred_language,
            detected_language=transcription.language,
            text=transcription.text,
        )
        advisory = advisor.advise(
            transcription.text,
            preferred_language=final_lang,
            top_k=top_k,
            context_hint=context_hint,
        )
        return VoiceAdvisoryResponse(
            transcription=transcription,
            advisory=advisory,
        )
