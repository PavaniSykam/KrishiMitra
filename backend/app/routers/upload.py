import json
import logging
import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.schemas.phase1 import UploadResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Upload"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}
MAX_IMAGE_BYTES = 20 * 1024 * 1024
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _ensure_project_root_on_path() -> None:
    """Allow importing root `ai_service` when Uvicorn runs from inside `backend/`."""
    root_str = str(PROJECT_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _normalize_crop_name(crop_type: str) -> str:
    """Match frontend crop names (e.g. 'Chili') to KB names ('chilli')."""
    cleaned = crop_type.strip().lower()
    if cleaned == "chili":
        return "chilli"
    return cleaned


def _parse_farmer_symptoms(symptoms: Optional[str]) -> list[str]:
    if not symptoms:
        return []
    return [item.strip() for item in symptoms.split(",") if item.strip()]


def _run_ai_pipeline(
    image_bytes: bytes,
    *,
    display_crop: str,
    kb_crop: str,
    growth_stage: Optional[str],
    symptoms: Optional[str],
    lang: str,
) -> UploadResponse:
    """Execute Module 1 (Vision) + Module 2 (Multimodal) from root `ai_service/`."""
    _ensure_project_root_on_path()

    # Lazy imports avoid loading FAISS/Groq dependencies during app startup.
    from ai_service.groq_client import GroqClientWrapper, GroqConfigurationError
    from ai_service.modules.multimodal_analysis import MultimodalAnalysisService
    from ai_service.modules.vision_diagnosis import VisionDiagnosisService
    from ai_service.schemas import MultimodalAnalysisRequest

    groq_client = GroqClientWrapper()
    vision_service = VisionDiagnosisService(groq_client=groq_client)
    multimodal_service = MultimodalAnalysisService(groq_client=groq_client)

    try:
        vision_output = vision_service.diagnose(
            image_bytes,
            preferred_language=lang,
            crop_hint=kb_crop,
        )

        request = MultimodalAnalysisRequest(
            vision_output=vision_output,
            farmer_symptoms=symptoms or "",
            crop_type=display_crop,
            growth_stage=growth_stage.strip() if growth_stage and growth_stage.strip() else "Unknown",
            preferred_language=lang,
        )
        multimodal_output = multimodal_service.analyze(request)
    except GroqConfigurationError as exc:
        logger.error("AI diagnosis unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI diagnosis service is not configured (missing GROQ_API_KEY).",
        ) from exc

    visible_symptoms = list(multimodal_output.visible_symptoms.combined)
    if not visible_symptoms:
        visible_symptoms = _parse_farmer_symptoms(symptoms)

    possible_diseases = [item.name for item in multimodal_output.possible_diseases if item.name.strip()]
    if not possible_diseases:
        inferred = (multimodal_output.inferred_disease or "").strip()
        if inferred:
            possible_diseases = [inferred]
        else:
            possible_diseases = (
                ["ప్రాథమిక AI విశ్లేషణ సారాంశాన్ని చూడండి"]
                if lang == "te"
                else ["See advisory summary for preliminary assessment"]
            )

    inferred_lower = (multimodal_output.inferred_disease or "").strip().lower()
    is_poor = multimodal_output.image_quality == "Poor"
    is_inconclusive = inferred_lower in {"insufficient information", "unable to assess", ""}
    # ai_service intentionally avoids uncalibrated probabilities; use a conservative indicator score.
    confidence = 0.0 if (is_poor or is_inconclusive) else 0.6

    summary_parts: list[str] = []
    if is_poor and vision_output.retake_prompt:
        summary_parts.append(vision_output.retake_prompt)
    if multimodal_output.assessment:
        summary_parts.append(multimodal_output.assessment)
    if multimodal_output.growth_stage_notes:
        stage_label = "పెరుగుదల దశ గమనిక" if lang == "te" else "Growth stage note"
        summary_parts.append(f"{stage_label}: {multimodal_output.growth_stage_notes}")
    if multimodal_output.alternative_explanations:
        alt_label = "ఇతర సంభావ్య కారణాలు" if lang == "te" else "Alternative possibilities"
        summary_parts.append(
            f"{alt_label}: {', '.join(multimodal_output.alternative_explanations)}"
        )

    advisory_summary = "\n\n".join(part.strip() for part in summary_parts if part and part.strip())
    if not advisory_summary:
        advisory_summary = (
            "ప్రాథమిక విశ్లేషణ పూర్తయింది."
            if lang == "te"
            else "Preliminary multimodal assessment completed."
        )

    disclaimer = (
        multimodal_output.expert_consultation_note.strip()
        or (
            "ఈ AI ఫలితం ప్రాథమిక మార్గదర్శకత్వం మాత్రమే. మందులు వాడే ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి."
            if lang == "te"
            else "Possible, not confirmed. Expert confirmation is required."
        )
    )

    return UploadResponse(
        crop=multimodal_output.crop or display_crop,
        visible_symptoms=visible_symptoms,
        possible_diseases=possible_diseases,
        confidence=confidence,
        image_quality=multimodal_output.image_quality.lower(),
        advisory_summary=advisory_summary,
        disclaimer=disclaimer,
    )


@router.post("/upload", response_model=UploadResponse)
async def upload_crop_image(
    file: UploadFile = File(...),
    crop_type: str = Form(...),
    growth_stage: Optional[str] = Form(default=None),
    symptoms: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
) -> UploadResponse:
    """Accept a crop image and metadata, then run the `ai_service` multimodal pipeline."""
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
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be below 20 MB.",
        )

    display_crop = crop_type.strip()
    kb_crop = _normalize_crop_name(display_crop)
    lang = "te" if language.strip().lower() == "te" else "en"

    try:
        return await run_in_threadpool(
            _run_ai_pipeline,
            image_bytes,
            display_crop=display_crop,
            kb_crop=kb_crop,
            growth_stage=growth_stage,
            symptoms=symptoms,
            lang=lang,
        )
    except HTTPException:
        raise
    except (ValueError, json.JSONDecodeError) as exc:
        detail = str(exc)
        if "GROQ_API_KEY" in detail:
            logger.error("AI diagnosis unavailable: GROQ_API_KEY is not configured.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI diagnosis service is not configured (missing GROQ_API_KEY).",
            ) from exc
        logger.warning("AI diagnosis returned invalid output: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI image diagnosis returned an invalid response. Please try again.",
        ) from exc
    except Exception as exc:
        logger.exception("AI diagnosis failed for crop '%s' (lang=%s): %s", kb_crop, lang, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI image diagnosis failed. Please try again later.",
        ) from exc
