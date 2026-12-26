import io
import logging
import re

from fastapi import APIRouter, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

logger = logging.getLogger("uvicorn.error")

router = APIRouter(tags=["TTS"])

_MARKDOWN_NOISE_RE = re.compile(r"[*_`#]+")


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    language: str = "en"


def _clean_for_speech(text: str) -> str:
    cleaned = _MARKDOWN_NOISE_RE.sub("", text)
    cleaned = re.sub(r"^\s*[-•]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _synthesize_mp3(text: str, lang: str) -> bytes:
    """Synthesize speech to MP3 bytes via gTTS (lazy-imported)."""
    try:
        from gtts import gTTS  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError("gTTS package is not installed on the server.") from exc

    buf = io.BytesIO()
    tts = gTTS(text=text, lang=lang, slow=False)
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()


@router.post("/tts")
async def text_to_speech(request: TTSRequest) -> StreamingResponse:
    """Synthesize English or Telugu speech audio as MP3 bytes."""
    cleaned_text = _clean_for_speech(request.text)
    if not cleaned_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text for speech synthesis cannot be empty.",
        )

    lang = "te" if request.language.strip().lower().startswith("te") else "en"

    try:
        mp3_bytes = await run_in_threadpool(_synthesize_mp3, cleaned_text, lang)
    except RuntimeError as exc:
        logger.error("TTS unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Text-to-speech service is not configured on the server.",
        ) from exc
    except Exception as exc:
        logger.error(
            "TTS synthesis failed (lang='%s', %s): %s",
            lang,
            type(exc).__name__,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate speech audio. Please try again later.",
        ) from exc

    return StreamingResponse(
        io.BytesIO(mp3_bytes),
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store"},
    )
