import logging
from datetime import datetime, timezone
from typing import Any, Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status

from app.database.mongodb import get_database
from app.schemas.phase2 import HistoryListResponse, HistoryRecord, ImageMetadata

logger = logging.getLogger("uvicorn.error")

HISTORY_COLLECTION = "crop_health_history"


def require_history_collection():
    """Return the MongoDB crop_health_history collection or raise 503 if unavailable."""
    db = get_database()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable. Please try again later.",
        )
    return db[HISTORY_COLLECTION]


def validate_record_id(record_id: str) -> ObjectId:
    """Validate and convert a string record ID into a BSON ObjectId."""
    try:
        return ObjectId(record_id)
    except (InvalidId, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid history record ID format.",
        ) from exc


def serialize_history_record(doc: dict[str, Any]) -> HistoryRecord:
    """Convert a MongoDB history document to a JSON-safe Pydantic model."""
    raw_meta = doc.get("image_metadata")
    meta = (
        ImageMetadata(
            filename=raw_meta.get("filename"),
            size_bytes=raw_meta.get("size_bytes"),
            content_type=raw_meta.get("content_type"),
        )
        if isinstance(raw_meta, dict)
        else ImageMetadata()
    )
    return HistoryRecord(
        record_id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        crop_name=str(doc.get("crop_name", "")),
        growth_stage=doc.get("growth_stage"),
        visible_symptoms=list(doc.get("visible_symptoms") or []),
        possible_diseases=list(doc.get("possible_diseases") or []),
        advisory_summary=str(doc.get("advisory_summary") or ""),
        image_metadata=meta,
        language=str(doc.get("language") or "en"),
        created_at=str(doc.get("created_at") or ""),
    )


async def save_diagnosis_record(
    *,
    user_id: str,
    crop_name: str,
    growth_stage: Optional[str],
    visible_symptoms: list[str],
    possible_diseases: list[str],
    advisory_summary: str,
    image_metadata: ImageMetadata,
    language: str,
) -> Optional[HistoryRecord]:
    """Persist safe diagnosis metadata (never raw image bytes). Fails gracefully if DB is down.

    NOTE: Ready for POST /upload integration once POST /upload adopts JWT authentication.
    """
    db = get_database()
    if db is None:
        logger.warning("Skipping crop health history save: MongoDB is unavailable.")
        return None

    document: dict[str, Any] = {
        "user_id": str(user_id),
        "crop_name": crop_name,
        "growth_stage": growth_stage,
        "visible_symptoms": list(visible_symptoms),
        "possible_diseases": list(possible_diseases),
        "advisory_summary": advisory_summary,
        "image_metadata": image_metadata.model_dump(),
        "language": language,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        result = await db[HISTORY_COLLECTION].insert_one(document)
        document["_id"] = result.inserted_id
        return serialize_history_record(document)
    except Exception as exc:
        logger.warning("Failed to save crop health history record: %s", exc)
        return None


async def list_user_history(
    *,
    user_id: str,
    limit: int = 20,
    skip: int = 0,
) -> HistoryListResponse:
    """List paginated crop health history records owned exclusively by `user_id`."""
    collection = require_history_collection()
    query = {"user_id": str(user_id)}
    try:
        total = await collection.count_documents(query)
        cursor = collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        docs = await cursor.to_list(length=limit)
    except Exception as exc:
        logger.warning("Failed to query crop health history: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable. Please try again later.",
        ) from exc

    return HistoryListResponse(
        items=[serialize_history_record(doc) for doc in docs],
        total=int(total),
        limit=limit,
        skip=skip,
    )


async def get_user_history_record(
    *,
    user_id: str,
    record_id: str,
) -> HistoryRecord:
    """Fetch a single history record belonging to `user_id`, or raise 400/404/503."""
    object_id = validate_record_id(record_id)
    collection = require_history_collection()
    try:
        doc = await collection.find_one({"_id": object_id, "user_id": str(user_id)})
    except Exception as exc:
        logger.warning("Failed to fetch crop health history record '%s': %s", record_id, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable. Please try again later.",
        ) from exc

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="History record not found.",
        )

    return serialize_history_record(doc)
