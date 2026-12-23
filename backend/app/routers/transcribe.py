from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.schemas.phase1 import TranscribeResponse

router = APIRouter(tags=["Transcribe"])


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = Form(default="en"),
) -> TranscribeResponse:
    """Accept an audio upload and return a Phase 1 stub transcript."""
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio file is empty.",
        )

    filename = file.filename or "audio"

    # TODO: Replace stub response with Kusuma's Groq Whisper service.
    return TranscribeResponse(
        transcript=(
            f"[Stub transcript for '{filename}'] Audio transcription will be "
            "available once Groq Whisper is integrated."
        ),
        language=language,
    )
