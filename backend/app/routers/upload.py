from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.schemas.phase1 import UploadResponse

router = APIRouter(tags=["Upload"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}


@router.post("/upload", response_model=UploadResponse)
async def upload_crop_image(
    file: UploadFile = File(...),
    crop_type: str = Form(...),
    growth_stage: Optional[str] = Form(default=None),
    symptoms: Optional[str] = Form(default=None),
) -> UploadResponse:
    """Accept a crop image and metadata, returning a Phase 1 stub analysis."""
    filename = file.filename or ""
    extension = Path(filename).suffix.lower()
    content_type = (file.content_type or "").lower()

    if extension not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Only JPG, JPEG, and PNG files are allowed.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )

    parsed_symptoms = (
        [item.strip() for item in symptoms.split(",") if item.strip()]
        if symptoms
        else ["Pending visual inspection"]
    )
    stage_note = f" at '{growth_stage}' stage" if growth_stage else ""

    # TODO: Replace stub response with Kusuma's Groq Vision integration.
    return UploadResponse(
        crop=crop_type.strip(),
        visible_symptoms=parsed_symptoms,
        possible_diseases=["Preliminary stub result - AI analysis pending"],
        confidence=0.0,
        image_quality="pending_review",
        advisory_summary=(
            f"Image '{filename}' received for crop '{crop_type.strip()}'{stage_note}. "
            "Automated disease detection will be provided once Groq Vision is connected."
        ),
        disclaimer=(
            "This is a placeholder response for informational purposes only. "
            "Consult a local agricultural extension officer for diagnosis."
        ),
    )
