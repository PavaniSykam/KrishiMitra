import logging
import sys
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.schemas.phase1 import TranscribeResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Transcribe"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _ensure_project_root_on_path() -> None:
    """Allow importing root `ai_service` when Uvicorn runs from inside `backend/`."""
    root_str = str(PROJECT_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _run_transcription(
    audio_bytes: bytes,
    *,
    filename: str,
    language: str,
) -> TranscribeResponse:
    """Execute Module 4 Groq Whisper transcription from root `ai_service/`."""
    _ensure_project_root_on_path()

    # Lazy imports avoid loading FAISS/Groq dependencies during app startup.
    from ai_service.groq_client import GroqClientWrapper, GroqConfigurationError
    from ai_service.modules.voice_transcribe import (
        AudioValidationError,
        VoiceService,
        VoiceServiceError,
    )

    normalized_hint = language.strip().lower()
    lang_hint: str | None = (
        None if normalized_hint in {"", "auto"} else ("te" if normalized_hint == "te" else "en")
    )

    try:
        groq_client = GroqClientWrapper()
        voice_service = VoiceService(groq_client=groq_client)
        result = voice_service.transcribe(
            audio_bytes,
            file_name=filename,
            language_hint=lang_hint,
        )
    except AudioValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except GroqConfigurationError as exc:
        logger.error("Voice transcription unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Voice transcription service is not configured (missing GROQ_API_KEY).",
        ) from exc
    except VoiceServiceError as exc:
        logger.warning("Voice transcription failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return TranscribeResponse(
        transcript=result.text,
        language=result.language,
    )


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = Form(default="en"),
) -> TranscribeResponse:
    """Accept an audio upload and transcribe it via `ai_service` Groq Whisper."""
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio file is empty.",
        )

    filename = file.filename or "audio.wav"

    try:
        return await run_in_threadpool(
            _run_transcription,
            audio_bytes,
            filename=filename,
            language=language,
        )
    except HTTPException:
        raise
    except ValueError as exc:
        if "GROQ_API_KEY" in str(exc):
            logger.error("Voice transcription unavailable: GROQ_API_KEY is not configured.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Voice transcription service is not configured (missing GROQ_API_KEY).",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Voice transcription failed for '%s': %s", filename, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Voice transcription failed. Please try again later.",
        ) from exc
