import json
import logging
import re
import sys
from pathlib import Path
from typing import Optional

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.concurrency import run_in_threadpool

from app.database.mongodb import get_database
from app.schemas.phase1 import UploadResponse
from app.services.auth.security import bearer_scheme, decode_access_token

logger = logging.getLogger("uvicorn.error")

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


_CROP_ALIASES: dict[str, str] = {
    "chili": "chilli",
    "chilli": "chilli",
    "chili pepper": "chilli",
    "chilli pepper": "chilli",
    "red chili": "chilli",
    "green chili": "chilli",
    "corn": "maize",
    "maize": "maize",
    "sweet corn": "maize",
    "paddy": "rice",
    "rice": "rice",
    "tomato": "tomato",
    "cotton": "cotton",
    "groundnut": "groundnut",
    "peanut": "groundnut",
}

_CROP_LABELS: dict[str, dict[str, str]] = {
    "chilli": {"en": "Chilli", "te": "మిర్చి"},
    "maize": {"en": "Maize (Corn)", "te": "మొక్కజొన్న"},
    "rice": {"en": "Rice", "te": "వరి"},
    "tomato": {"en": "Tomato", "te": "టమాటా"},
    "cotton": {"en": "Cotton", "te": "పత్తి"},
    "groundnut": {"en": "Groundnut", "te": "వేరుశనగ"},
}

_IGNORED_CROP_VALUES = {
    "",
    "other",
    "unknown",
    "unable to assess",
    "multiple",
    "mixed",
    "n/a",
    "none",
}

_HEALTHY_MARKERS = (
    "no disease detected",
    "no visible disease",
    "healthy",
    "వ్యాధి ఏదీ కనిపించలేదు",
    "వ్యాధి లేదు",
    "ఆరోగ్యకరమైన",
)


def _normalize_crop_name(crop_type: str) -> str:
    """Match frontend crop names (e.g. 'Chili') to KB names ('chilli')."""
    cleaned = re.sub(r"\s*\([^)]*\)", "", crop_type).strip().lower()
    if cleaned in _CROP_ALIASES:
        return _CROP_ALIASES[cleaned]
    return cleaned


def _canonical_crop(crop_type: str) -> str:
    """Return a canonical crop identifier for mismatch comparison, or '' if unknown."""
    cleaned = _normalize_crop_name(crop_type)
    if cleaned in _IGNORED_CROP_VALUES:
        return ""
    if cleaned in _CROP_ALIASES:
        return _CROP_ALIASES[cleaned]
    for alias, canonical in _CROP_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", cleaned):
            return canonical
    return cleaned


def _crop_display_label(canonical: str, fallback: str, lang: str) -> str:
    labels = _CROP_LABELS.get(canonical)
    if labels:
        return labels["te"] if lang == "te" else labels["en"]
    return fallback.strip()


def _is_crop_mismatch(selected_crop: str, detected_crop: str) -> bool:
    sel = _canonical_crop(selected_crop)
    det = _canonical_crop(detected_crop)
    if not sel or not det:
        return False
    if sel == det:
        return False
    det_lower = detected_crop.strip().lower()
    # Avoid false mismatch warnings when the photo visibly shows multiple crops including the selected one.
    if sel in det_lower:
        return False
    for alias, canonical in _CROP_ALIASES.items():
        if canonical == sel and alias in det_lower:
            return False
    return True


def _is_healthy_result(inferred_disease: str, disease_names: list[str]) -> bool:
    candidates = [inferred_disease, *disease_names]
    for candidate in candidates:
        lowered = (candidate or "").strip().lower()
        if any(marker in lowered for marker in _HEALTHY_MARKERS):
            return True
    return False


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
    is_healthy = _is_healthy_result(multimodal_output.inferred_disease or "", possible_diseases)
    if is_healthy:
        possible_diseases = ["వ్యాధి ఏదీ కనిపించలేదు"] if lang == "te" else ["No disease detected"]
    elif not possible_diseases:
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
    confidence = 0.0 if (is_poor or is_inconclusive or is_healthy) else 0.6

    summary_parts: list[str] = []
    if _is_crop_mismatch(display_crop, vision_output.crop):
        sel_canon = _canonical_crop(display_crop)
        det_canon = _canonical_crop(vision_output.crop)
        sel_label = _crop_display_label(sel_canon, display_crop, lang)
        det_label = _crop_display_label(det_canon, vision_output.crop, lang)
        mismatch_msg = (
            f"⚠️ పంట సరిపోలలేదు: మీరు {sel_label} ఎంచుకున్నారు, కానీ అప్‌లోడ్ చేసిన ఫోటో {det_label} పంటలా కనిపిస్తోంది. "
            "దయచేసి సరైన పంటను ఎంచుకోండి లేదా సరిపోయే ఫోటోను అప్‌లోడ్ చేయండి."
            if lang == "te"
            else (
                f"⚠️ Crop Mismatch Warning: You selected {sel_label}, but the uploaded image appears to be {det_label}. "
                "Please verify the selected crop or upload a matching photo."
            )
        )
        summary_parts.append(mismatch_msg)

    if is_poor and vision_output.retake_prompt:
        retake_label = "ఫోటో సూచన" if lang == "te" else "Photo retake guidance"
        summary_parts.append(f"{retake_label}:\n{vision_output.retake_prompt}")

    if multimodal_output.assessment:
        assessment_label = "ప్రాథమిక అంచనా" if lang == "te" else "Preliminary assessment"
        summary_parts.append(f"{assessment_label}:\n{multimodal_output.assessment}")

    symptom_lines: list[str] = []
    if multimodal_output.visible_symptoms.from_image:
        img_label = "ఫోటోలో కనిపించినవి" if lang == "te" else "Observed in photo"
        symptom_lines.append(
            f"- {img_label}: {', '.join(multimodal_output.visible_symptoms.from_image)}"
        )
    if multimodal_output.visible_symptoms.from_farmer:
        farmer_label = "రైతు తెలిపినవి" if lang == "te" else "Reported by farmer"
        symptom_lines.append(
            f"- {farmer_label}: {', '.join(multimodal_output.visible_symptoms.from_farmer)}"
        )
    if symptom_lines:
        symptoms_heading = "లక్షణాల పరిశీలన" if lang == "te" else "Visible symptom observations"
        summary_parts.append(f"{symptoms_heading}:\n" + "\n".join(symptom_lines))

    disease_lines: list[str] = []
    for item in multimodal_output.possible_diseases:
        name = item.name.strip()
        if not name:
            continue
        detail = item.reasoning.strip()
        if item.matching_symptoms:
            match_label = "సరిపోలిన లక్షణాలు" if lang == "te" else "Matching symptoms"
            detail = (
                f"{detail} ({match_label}: {', '.join(item.matching_symptoms)})"
                if detail
                else f"{match_label}: {', '.join(item.matching_symptoms)}"
            )
        disease_lines.append(f"- {name}: {detail}" if detail else f"- {name}")
    if disease_lines:
        disease_heading = "అనుమానిత వ్యాధులు మరియు కారణాలు" if lang == "te" else "Possible diseases & reasoning"
        summary_parts.append(f"{disease_heading}:\n" + "\n".join(disease_lines))

    if multimodal_output.growth_stage_notes:
        stage_label = "పెరుగుదల దశ గమనిక" if lang == "te" else "Growth stage note"
        summary_parts.append(f"{stage_label}:\n{multimodal_output.growth_stage_notes}")

    if multimodal_output.alternative_explanations:
        alt_label = "ఇతర సంభావ్య కారణాలు" if lang == "te" else "Alternative possibilities"
        alt_bullets = "\n".join(f"- {item}" for item in multimodal_output.alternative_explanations)
        summary_parts.append(f"{alt_label}:\n{alt_bullets}")

    next_steps_heading = (
        "తక్షణ జాగ్రత్తలు మరియు తదుపరి చర్యలు"
        if lang == "te"
        else "Immediate precautions & next steps"
    )
    next_steps = (
        [
            "- రసాయన మందులు వాడే ముందు ప్రభావిత ఆకులను దగ్గర నుండి స్పష్టంగా గమనించి, స్థానిక KVK / వ్యవసాయ అధికారితో నిర్ధారించండి.",
            "- ఇతర ఆరోగ్యకరమైన మొక్కలకు వ్యాప్తి చెందకుండా పొలాన్ని ప్రతిరోజూ పర్యవేక్షించండి.",
        ]
        if lang == "te"
        else [
            "- Avoid spraying chemical pesticides or fungicides before confirming the cause with a local KVK or Agricultural Officer.",
            "- Monitor neighboring plants daily for spreading spots, wilting, curling, or pest activity and take clear daylight close-up photos if symptoms change.",
        ]
    )
    summary_parts.append(f"{next_steps_heading}:\n" + "\n".join(next_steps))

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



async def _try_record_diagnosis_history(
    *,
    credentials: Optional[HTTPAuthorizationCredentials],
    response: UploadResponse,
    growth_stage: Optional[str],
    lang: str,
) -> None:
    """Best-effort persistence of authenticated /upload diagnoses to MongoDB."""
    if not credentials or not credentials.credentials:
        return
    db = get_database()
    if db is None:
        return
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")
        if not user_id:
            return
        clean_crop = response.crop.strip()
        await db["crop_health_history"].insert_one(
            {
                "user_id": str(user_id),
                "crop": clean_crop,
                "crop_key": clean_crop.lower(),
                "growth_stage": (growth_stage or "").strip() or "Unknown",
                "visible_symptoms": list(response.visible_symptoms),
                "possible_diseases": list(response.possible_diseases),
                "confidence": response.confidence,
                "image_quality": response.image_quality,
                "advisory_summary": response.advisory_summary,
                "language": lang,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )
    except Exception as exc:
        logger.debug("Skipping history persistence on /upload: %s", type(exc).__name__)


@router.post("/upload", response_model=UploadResponse)
async def upload_crop_image(
    file: UploadFile = File(...),
    crop_type: str = Form(...),
    growth_stage: Optional[str] = Form(default=None),
    symptoms: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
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
        result = await run_in_threadpool(
            _run_ai_pipeline,
            image_bytes,
            display_crop=display_crop,
            kb_crop=kb_crop,
            growth_stage=growth_stage,
            symptoms=symptoms,
            lang=lang,
        )
        await _try_record_diagnosis_history(
            credentials=credentials,
            response=result,
            growth_stage=growth_stage,
            lang=lang,
        )
        return result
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
        logger.error(
            "AI diagnosis returned invalid output for crop='%s' lang='%s' (%s): %s",
            kb_crop,
            lang,
            type(exc).__name__,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI image diagnosis returned an invalid response. Please try again.",
        ) from exc
    except Exception as exc:
        logger.error(
            "AI diagnosis failed for crop='%s' lang='%s' (%s): %s",
            kb_crop,
            lang,
            type(exc).__name__,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI image diagnosis failed. Please try again later.",
        ) from exc
