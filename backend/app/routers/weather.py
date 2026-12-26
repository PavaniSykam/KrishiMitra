from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.phase2 import WeatherResponse
from app.services.weather_service import (
    LocationNotFoundError,
    WeatherTimeoutError,
    WeatherUpstreamError,
    WeatherValidationError,
    get_weather_advisory,
)

router = APIRouter(tags=["Weather"])


@router.get("/weather", response_model=WeatherResponse)
async def get_weather(
    lat: Optional[float] = Query(default=None, description="Latitude between -90 and 90"),
    lon: Optional[float] = Query(default=None, description="Longitude between -180 and 180"),
    location: Optional[str] = Query(default=None, description="Place name for geocoding"),
    language: str = Query(default="en", description="Advisory notes language ('en' or 'te')"),
) -> WeatherResponse:
    """Return current Open-Meteo conditions, daily forecast, and rule-based advisory notes."""
    try:
        return await get_weather_advisory(
            lat=lat,
            lon=lon,
            location=location,
            language=language,
        )
    except WeatherValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except LocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except WeatherTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except WeatherUpstreamError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
