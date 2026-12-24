from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.schemas.phase1 import UploadResponse

router = APIRouter(tags=["Upload"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}


def _normalize_crop_name(crop_type: str) -> str:
    """Match frontend crop names (e.g. 'Chili') to ai_service KB names ('chilli')."""
    cleaned = crop_type.strip().lower()
    if cleaned == "chili":
        return "chilli"
    return cleaned


@router.post("/upload", response_model=UploadResponse)
async def upload_crop_image(
    file: UploadFile = File(...),
    crop_type: str = Form(...),
    growth_stage: Optional[str] = Form(default=None),
    symptoms: Optional[str] = Form(default=None),
    language: str = Form(default="en"),  # <-- Added for en / te support
) -> UploadResponse:
    """Accept a crop image, metadata, and language; return AI or fallback analysis."""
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

    display_crop = crop_type.strip()
    kb_crop = _normalize_crop_name(display_crop)
    lang = "te" if language.strip().lower() == "te" else "en"

    parsed_symptoms = (
        [item.strip() for item in symptoms.split(",") if item.strip()]
        if symptoms
        else (["దృశ్య పరిశీలన పెండింగ్‌లో ఉంది"] if lang == "te" else ["Pending visual inspection"])
    )
    stage_note = f" at '{growth_stage}' stage" if growth_stage else ""

    # TODO: Once ai_service/ is copied into the project root, call Kusuma's
    # vision_diagnosis / multimodal_analysis function here using:
    #   image_bytes=image_bytes, crop_type=kb_crop,
    #   growth_stage=growth_stage, symptoms=symptoms, language=lang

    if lang == "te":
        return UploadResponse(
            crop=display_crop,
            visible_symptoms=parsed_symptoms,
            possible_diseases=["ప్రాథమిక ఫలితం - AI విశ్లేషణ పెండింగ్‌లో ఉంది"],
            confidence=0.0,
            image_quality="pending_review",
            advisory_summary=(
                f"'{display_crop}' పంట కోసం '{filename}' ఫోటో అందింది. "
                "Groq Vision కనెక్ట్ చేసిన వెంటనే పూర్తి విశ్లేషణ అందుబాటులోకి వస్తుంది."
            ),
            disclaimer=(
                "ఈ AI ఫలితం ప్రాథమిక మార్గదర్శకత్వం మాత్రమే. "
                "మందులు వాడే ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి."
            ),
        )

    return UploadResponse(
        crop=display_crop,
        visible_symptoms=parsed_symptoms,
        possible_diseases=["Preliminary stub result - AI analysis pending"],
        confidence=0.0,
        image_quality="pending_review",
        advisory_summary=(
            f"Image '{filename}' received for crop '{display_crop}' (KB key: '{kb_crop}'){stage_note}. "
            "Automated disease detection will be provided once Groq Vision is connected."
        ),
        disclaimer=(
            "This is a placeholder response for informational purposes only. "
            "Consult a local agricultural extension officer for diagnosis."
        ),
    )