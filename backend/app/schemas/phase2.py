from typing import Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Module 5: Weather-Based Crop Advisory
# ---------------------------------------------------------------------------


class WeatherLocation(BaseModel):
    name: Optional[str] = None
    latitude: float
    longitude: float
    country: Optional[str] = None
    admin1: Optional[str] = None
    timezone: Optional[str] = None
    timezone_abbreviation: Optional[str] = None


class CurrentWeatherUnits(BaseModel):
    time: str = "iso8601"
    temperature_2m: str
    relative_humidity_2m: str
    precipitation: str
    rain: str
    wind_speed_10m: str


class CurrentWeatherConditions(BaseModel):
    """Current conditions snapshot returned directly from Open-Meteo `current` block."""

    time: str
    temperature_2m: float
    relative_humidity_2m: float
    precipitation: float
    rain: float
    wind_speed_10m: float


class DailyForecastUnits(BaseModel):
    time: str = "iso8601"
    temperature_2m_max: str
    temperature_2m_min: str
    precipitation_sum: str
    precipitation_probability_max: Optional[str] = None
    wind_speed_10m_max: Optional[str] = None


class DailyForecastItem(BaseModel):
    """Single-day forecast entry (distinct from observed/current conditions)."""

    date: str
    temperature_2m_max: Optional[float] = None
    temperature_2m_min: Optional[float] = None
    precipitation_sum: Optional[float] = None
    precipitation_probability_max: Optional[float] = None
    wind_speed_10m_max: Optional[float] = None


class WeatherResponse(BaseModel):
    source: str = "open-meteo"
    location: WeatherLocation
    current_units: CurrentWeatherUnits
    current: CurrentWeatherConditions
    forecast_units: DailyForecastUnits
    forecast: list[DailyForecastItem] = Field(default_factory=list)
    advisory_notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Module 6: Crop Health History
# ---------------------------------------------------------------------------


class ImageMetadata(BaseModel):
    filename: Optional[str] = None
    size_bytes: Optional[int] = None
    content_type: Optional[str] = None


class HistoryRecord(BaseModel):
    record_id: str
    user_id: str
    crop_name: str
    growth_stage: Optional[str] = None
    visible_symptoms: list[str] = Field(default_factory=list)
    possible_diseases: list[str] = Field(default_factory=list)
    advisory_summary: str = ""
    image_metadata: ImageMetadata = Field(default_factory=ImageMetadata)
    language: str = "en"
    created_at: str


class HistoryListResponse(BaseModel):
    items: list[HistoryRecord] = Field(default_factory=list)
    total: int
    limit: int
    skip: int


# ---------------------------------------------------------------------------
# Module 7: Government Schemes API Integration
# ---------------------------------------------------------------------------


class SchemesChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    language: str = "en"

    @field_validator("question")
    @classmethod
    def _strip_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty.")
        return cleaned


class SchemesChatResponse(BaseModel):
    answer: str
    language: str
    sources: list[str] = Field(default_factory=list)
    status: str = "stub"
