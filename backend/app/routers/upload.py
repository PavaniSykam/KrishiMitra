import logging
import os
import re
import tempfile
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


def _normalize_crop_name(crop_type: str) -> str:
    """Match frontend crop names (e.g. 'Chili') to KB names ('chilli')."""
    cleaned = crop_type.strip().lower()
    if cleaned == "chili":
        return "chilli"
    return cleaned


def _parse_confidence(analysis_text: str) -> float:
    """Map Low/Medium/High confidence mentions from vision output to [0.0, 1.0]."""
    match = re.search(
        r"confidence(?:\s+level)?\s*[:\-]\s*\**\s*(low|medium|high)\b",
        analysis_text,
        flags=re.IGNORECASE,
    )
    if not match:
        return 0.0
    level = match.group(1).lower()
    return {"low": 0.3, "medium": 0.6, "high": 0.85}.get(level, 0.0)


def _clean_disease_label(text: str) -> str:
    """Strip markdown markers, punctuation, and extra whitespace from a candidate label."""
    return text.strip(" \t*-•:.;,–—")


def _extract_possible_diseases(analysis_text: str, lang: str) -> list[str]:
    """Extract possible disease names from inline or multi-line section headings."""
    heading_match = re.search(
        r"^[ \t]*(?:#{1,6}[ \t]*)?(?:\*\*)?(?:3\.[ \t]*)?(?:\*\*)?"
        r"possible[ \t]+disease(?:[ \t]+or[ \t]+condition)?"
        r"[.:\- \t]*(?:\*\*)?[.:\- \t]*(.*)$",
        analysis_text,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if heading_match:
        results: list[str] = []
        seen: set[str] = set()

        def _add(label: str) -> None:
            cleaned = _clean_disease_label(label)
            key = cleaned.lower()
            if cleaned and key not in seen:
                seen.add(key)
                results.append(cleaned)

        inline_text = _clean_disease_label(heading_match.group(1))
        if inline_text:
            bold_inline = re.findall(r"\*\*([^*]+)\*\*", heading_match.group(1))
            if bold_inline:
                for item in bold_inline:
                    _add(item)
            else:
                _add(inline_text)

        section_body = analysis_text[heading_match.end():]
        next_heading = re.search(
            r"^[ \t]*(?:#{1,6}[ \t]+|\*{0,2}\d+\.[ \t]+|\*{0,2}other[ \t]+possible[ \t]+causes)",
            section_body,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        if next_heading:
            section_body = section_body[: next_heading.start()]

        for line in section_body.splitlines():
            bullet_match = re.match(r"^[ \t]*[-*•][ \t]+(.+)$", line)
            if not bullet_match:
                continue
            item_text = bullet_match.group(1).strip()
            bold_match = re.search(r"\*\*([^*]+)\*\*", item_text)
            if bold_match:
                _add(bold_match.group(1))
            else:
                short_name = re.split(r"[:(\u2013\u2014]|\s-\s", item_text, maxsplit=1)[0]
                _add(short_name)

        if not results and section_body.strip():
            for bold_item in re.findall(r"\*\*([^*]+)\*\*", section_body):
                _add(bold_item)

        if results:
            return results

    return (
        ["ప్రాథమిక AI విశ్లేషణ సారాంశాన్ని చూడండి"]
        if lang == "te"
        else ["See advisory summary for preliminary assessment"]
    )


def _infer_image_quality(analysis_text: str) -> str:
    lowered = analysis_text.lower()
    if any(word in lowered for word in ("unclear", "blurry", "out of focus", "too dark", "low quality")):
        return "poor"
    return "good"


@router.post("/upload", response_model=UploadResponse)
async def upload_crop_image(
    file: UploadFile = File(...),
    crop_type: str = Form(...),
    growth_stage: Optional[str] = Form(default=None),
    symptoms: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
) -> UploadResponse:
    """Accept a crop image and metadata, then run AI vision diagnosis."""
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

    parsed_symptoms = (
        [item.strip() for item in symptoms.split(",") if item.strip()]
        if symptoms
        else (
            ["రైతు లక్షణాలు ఇవ్వలేదు - AI పరిశీలన చూడండి"]
            if lang == "te"
            else ["No farmer-reported symptoms provided; see advisory summary"]
        )
    )

    temp_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temp_file:
            temp_file.write(image_bytes)
            temp_path = temp_file.name

        # Lazy import so missing GROQ_API_KEY does not crash app startup.
        from app.services.ai.diagnosis_service import diagnose_crop

        # Note: diagnose_crop currently accepts only image_path: str.
        # kb_crop, growth_stage, symptoms, and lang are retained for response metadata
        # and future multimodal/ai_service integration.
        result = await run_in_threadpool(diagnose_crop, temp_path)
    except ValueError as exc:
        detail = str(exc)
        if "GROQ_API_KEY" in detail:
            logger.error("Vision diagnosis unavailable: GROQ_API_KEY is not configured.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI diagnosis service is not configured (missing GROQ_API_KEY).",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        ) from exc
    except Exception as exc:
        logger.exception("AI diagnosis failed for crop '%s' (lang=%s): %s", kb_crop, lang, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI image diagnosis failed. Please try again later.",
        ) from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

    analysis_text = str(result.get("analysis") or "").strip()
    if not analysis_text:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI image diagnosis returned an empty response.",
        )

    note = str(result.get("note") or "").strip()
    disclaimer = (
        "ఈ AI ఫలితం ప్రాథమిక మార్గదర్శకత్వం మాత్రమే. మందులు వాడే ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి."
        if lang == "te"
        else (
            note
            or "AI-generated preliminary assessment. Expert confirmation is required."
        )
    )

    stage_prefix = f"[Growth stage: {growth_stage.strip()}]\n\n" if growth_stage and growth_stage.strip() else ""

    return UploadResponse(
        crop=display_crop,
        visible_symptoms=parsed_symptoms,
        possible_diseases=_extract_possible_diseases(analysis_text, lang),
        confidence=_parse_confidence(analysis_text),
        image_quality=_infer_image_quality(analysis_text),
        advisory_summary=f"{stage_prefix}{analysis_text}",
        disclaimer=disclaimer,
    )
