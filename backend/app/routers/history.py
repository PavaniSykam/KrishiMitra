import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.database.mongodb import get_database
from app.services.auth.security import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/history", tags=["Crop Health History"])

HISTORY_COLLECTION = "crop_health_history"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _ensure_project_root_on_path() -> None:
    root_str = str(PROJECT_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _extract_user_id(current_user: dict[str, Any]) -> str:
    raw_id = current_user.get("_id") or current_user.get("id")
    if raw_id is None or not str(raw_id).strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user identity is missing.",
        )
    return str(raw_id)


def _require_db():
    db = get_database()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable.",
        )
    return db


def _serialize_history_doc(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(doc.get("_id", "")),
        "user_id": str(doc.get("user_id", "")),
        "crop": doc.get("crop", ""),
        "growth_stage": doc.get("growth_stage", "Unknown"),
        "visible_symptoms": list(doc.get("visible_symptoms") or []),
        "possible_diseases": list(doc.get("possible_diseases") or []),
        "confidence": doc.get("confidence"),
        "image_quality": doc.get("image_quality", "Acceptable"),
        "advisory_summary": doc.get("advisory_summary", ""),
        "language": doc.get("language", "en"),
        "created_at": doc.get("created_at", ""),
    }


class DiagnosisRecordCreate(BaseModel):
    crop: str = Field(..., min_length=1, max_length=120)
    growth_stage: str = Field(default="Unknown", max_length=80)
    visible_symptoms: list[str] = Field(default_factory=list)
    possible_diseases: list[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    image_quality: str = Field(default="Acceptable", max_length=40)
    advisory_summary: str = Field(default="", max_length=2000)
    language: str = Field(default="en", max_length=10)
    created_at: Optional[str] = None


class HealthMonitorAnalyzePayload(BaseModel):
    crop: str = Field(..., min_length=1, max_length=120)
    preferred_language: str = Field(default="en", max_length=20)
    limit: int = Field(default=20, ge=2, le=50)


@router.post("/diagnoses", status_code=status.HTTP_201_CREATED)
async def save_diagnosis_history(
    payload: DiagnosisRecordCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Save a crop diagnosis snapshot to MongoDB scoped to the authenticated user."""
    db = _require_db()
    clean_crop = payload.crop.strip()
    doc = {
        "user_id": _extract_user_id(current_user),
        "crop": clean_crop,
        "crop_key": clean_crop.lower(),
        "growth_stage": payload.growth_stage.strip() or "Unknown",
        "visible_symptoms": [s.strip() for s in payload.visible_symptoms if s and s.strip()],
        "possible_diseases": [d.strip() for d in payload.possible_diseases if d and d.strip()],
        "confidence": payload.confidence,
        "image_quality": payload.image_quality.strip() or "Acceptable",
        "advisory_summary": payload.advisory_summary.strip(),
        "language": "te" if payload.language.strip().lower() == "te" else "en",
        "created_at": payload.created_at or datetime.now(timezone.utc).isoformat(),
    }
    res = await db[HISTORY_COLLECTION].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize_history_doc(doc)


@router.get("/diagnoses")
async def list_diagnosis_history(
    crop: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """List crop diagnosis history strictly for the authenticated user."""
    db = _require_db()
    query: dict[str, Any] = {"user_id": _extract_user_id(current_user)}
    if crop and crop.strip():
        query["crop_key"] = crop.strip().lower()

    cursor = db[HISTORY_COLLECTION].find(query).sort("created_at", -1).limit(limit)
    docs = await cursor.to_list(length=limit)
    return [_serialize_history_doc(d) for d in docs]


def _run_health_analysis(crop: str, docs: list[dict[str, Any]], preferred_language: str) -> dict[str, Any]:
    _ensure_project_root_on_path()
    from ai_service.api_contract import _map_groq_http_error
    from ai_service.groq_client import GroqConfigurationError
    from ai_service.modules.crop_health_monitor import CropHealthMonitorService
    from ai_service.schemas import CropHealthAnalysisRequest, DiagnosisHistoryEntry

    entries = [
        DiagnosisHistoryEntry(
            diagnosis_id=str(d.get("_id", "")),
            crop=d.get("crop", crop),
            growth_stage=d.get("growth_stage", "Unknown"),
            visible_symptoms=list(d.get("visible_symptoms") or []),
            possible_diseases=list(d.get("possible_diseases") or []),
            confidence=d.get("confidence"),
            image_quality=d.get("image_quality", "Acceptable"),
            advisory_summary=d.get("advisory_summary", ""),
            recorded_at=d.get("created_at", ""),
        )
        for d in docs
    ]

    try:
        service = CropHealthMonitorService()
        result = service.analyze(
            CropHealthAnalysisRequest(
                crop=crop,
                records=entries,
                preferred_language=preferred_language,
            )
        )
        return result.model_dump(mode="json")
    except GroqConfigurationError as exc:
        logger.error("Health monitor unavailable: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Crop health monitoring AI service is currently unavailable.",
        ) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Health monitor invalid response (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Crop health monitor returned an invalid response. Please try again.",
        ) from None
    except Exception as exc:
        mapped = _map_groq_http_error(exc, "Crop health monitor")
        if mapped is not None:
            raise mapped from None
        raise


@router.post("/analyze")
async def analyze_crop_health(
    payload: HealthMonitorAnalyzePayload,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Compare previous vs current diagnoses for the authenticated user and generate AI trend."""
    db = _require_db()
    clean_crop = payload.crop.strip()
    query = {"user_id": _extract_user_id(current_user), "crop_key": clean_crop.lower()}
    cursor = db[HISTORY_COLLECTION].find(query).sort("created_at", -1).limit(payload.limit)
    docs = await cursor.to_list(length=payload.limit)
    docs.reverse()  # Chronological order (oldest -> newest)
    return await run_in_threadpool(
        _run_health_analysis,
        clean_crop,
        docs,
        payload.preferred_language,
    )
