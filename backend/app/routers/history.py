from typing import Any

from fastapi import APIRouter, Depends, Query

from app.schemas.phase2 import HistoryListResponse, HistoryRecord
from app.services.auth.security import get_current_user
from app.services.history_service import get_user_history_record, list_user_history

router = APIRouter(tags=["History"])


@router.get("/history", response_model=HistoryListResponse)
async def list_history(
    limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> HistoryListResponse:
    """List paginated crop health history records for the authenticated user."""
    return await list_user_history(
        user_id=str(current_user["_id"]),
        limit=limit,
        skip=skip,
    )


@router.get("/history/{record_id}", response_model=HistoryRecord)
async def get_history_record(
    record_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> HistoryRecord:
    """Return a single crop health history record belonging to the authenticated user."""
    return await get_user_history_record(
        user_id=str(current_user["_id"]),
        record_id=record_id,
    )
