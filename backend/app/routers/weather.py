import json
import logging
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.services.auth.security import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Weather"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _ensure_project_root_on_path() -> None:
    """Allow importing root `ai_service` when Uvicorn runs from inside `backend/`."""
    root_str = str(PROJECT_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


class WeatherAdviseRequest(BaseModel):
    location: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    crop: str = Field(..., min_length=1, max_length=120)
    growth_stage: str = Field(default="Unknown", max_length=80)
    preferred_language: str = Field(default="en", max_length=20)


def _run_weather_advisory(payload: WeatherAdviseRequest) -> dict:
    _ensure_project_root_on_path()
    from ai_service.api_contract import _map_groq_http_error
    from ai_service.groq_client import GroqConfigurationError
    from ai_service.modules.weather_advisory import (
        WeatherAdvisoryService,
        WeatherLocationError,
        WeatherServiceError,
    )
    from ai_service.schemas import WeatherAdvisoryRequest

    try:
        service = WeatherAdvisoryService()
        result = service.advise(
            WeatherAdvisoryRequest(
                location=payload.location,
                latitude=payload.latitude,
                longitude=payload.longitude,
                crop=payload.crop,
                growth_stage=payload.growth_stage,
                preferred_language=payload.preferred_language,
            )
        )
        return result.model_dump(mode="json")
    except WeatherLocationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except WeatherServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except GroqConfigurationError as exc:
        logger.error("Weather advisory unavailable: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Weather advisory AI service is currently unavailable.",
        ) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Weather advisory invalid response (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Weather advisory returned an invalid response. Please try again.",
        ) from None
    except Exception as exc:
        mapped = _map_groq_http_error(exc, "Weather advisory")
        if mapped is not None:
            raise mapped from None
        raise


@router.post("/weather/advise")
async def weather_advise(
    payload: WeatherAdviseRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict:
    """Return Open-Meteo + RAG + Groq weather-based crop advisory for authenticated users."""
    _ = current_user
    return await run_in_threadpool(_run_weather_advisory, payload)
