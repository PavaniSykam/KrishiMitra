"""Module 5: Weather-Based Crop Advisory (Open-Meteo + RAG + Groq LLM)."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from ..config import (
    DEFAULT_EXPERT_NOTE_EN,
    DEFAULT_EXPERT_NOTE_TE,
    DEFAULT_WEATHER_DISCLAIMER_EN,
    DEFAULT_WEATHER_DISCLAIMER_TE,
    Settings,
    get_settings,
)
from ..groq_client import GroqClientWrapper, extract_json_object
from ..language import language_display_name, normalize_crop, normalize_language
from ..observability import ObservabilityClient
from ..schemas import (
    Citation,
    CurrentWeatherObservation,
    RetrievedChunk,
    WeatherAdvisoryRequest,
    WeatherAdvisoryResponse,
    WeatherForecastSummary,
    WeatherRiskAlert,
)
from .rag_pipeline import RAGAdvisorService, _build_context_block, verify_citations

logger = logging.getLogger(__name__)

_WEATHER_SYSTEM_PROMPT = """You are KrishiMitra's weather-based crop advisory assistant.
You receive:
- Current observed weather conditions (from Open-Meteo)
- Multi-day forecast summary (from Open-Meteo)
- Deterministic weather risk flags
- Crop name, growth stage, and optional retrieved ICAR/SAU agricultural reference excerpts [S1], [S2], ...

STRICT SAFETY & ACCURACY RULES:
1. NEVER invent, alter, or extrapolate weather numbers. Refer only to the provided observed and forecast values.
2. Clearly distinguish current observed conditions from forecast conditions.
3. NEVER claim or confirm that a crop disease is present based solely on weather conditions. Use cautious phrasing such as "weather conditions may favor..." or "monitor for...".
4. NEVER invent or add pesticide, fungicide, or chemical names, dosages, or spray schedules that are NOT verbatim present in the provided [S#] excerpts.
5. Cite ONLY valid [S#] source IDs from the provided excerpts in `cited_source_ids`. If no excerpts are provided or relevant, return `"cited_source_ids": []`.
6. Provide practical, farmer-friendly irrigation and crop-protection guidance tailored to the crop and growth stage.
7. Output ONLY a valid JSON object matching this exact schema:
{
  "summary": "2-3 concise sentences summarizing current vs forecast weather and key crop actions",
  "irrigation_advice": ["Actionable irrigation recommendation 1", "Actionable irrigation recommendation 2"],
  "crop_protection_advice": ["Preventive crop-protection recommendation 1", "Preventive crop-protection recommendation 2"],
  "cited_source_ids": ["S1"],
  "expert_consultation_note": "When to consult KVK or local Agricultural Officer"
}
8. Write all user-facing values in the requested output language (English or Telugu) while keeping JSON keys and source IDs exact.
"""


class WeatherLocationError(ValueError):
    """Raised when location input is missing or cannot be geocoded."""


class WeatherServiceError(RuntimeError):
    """Raised when the upstream Open-Meteo weather API fails safely."""

    def __init__(self, message: str, *, status_code: int = 503) -> None:
        super().__init__(message)
        self.status_code = status_code


class OpenMeteoClient:
    """Thin Open-Meteo Geocoding and Forecast HTTP client."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._http_client = http_client

    def _get_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            if self._http_client is not None:
                resp = self._http_client.get(
                    url, params=params, timeout=self.settings.weather_timeout_seconds
                )
                resp.raise_for_status()
                return resp.json()
            with httpx.Client(timeout=self.settings.weather_timeout_seconds) as client:
                resp = client.get(url, params=params)
                resp.raise_for_status()
                return resp.json()
        except httpx.TimeoutException as exc:
            logger.warning("Open-Meteo request timed out (error_type=%s)", type(exc).__name__)
            raise WeatherServiceError(
                "Weather service is temporarily unavailable. Please try again later.",
                status_code=503,
            ) from exc
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Open-Meteo HTTP error (status=%s)", exc.response.status_code if exc.response else "unknown"
            )
            raise WeatherServiceError(
                "Weather service encountered an error. Please try again later.",
                status_code=502,
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("Open-Meteo network error (error_type=%s)", type(exc).__name__)
            raise WeatherServiceError(
                "Weather service is temporarily unavailable. Please try again later.",
                status_code=503,
            ) from exc

    def geocode_location(self, location: str) -> tuple[float, float, str]:
        """Resolve a location/district name to (latitude, longitude, display_name)."""
        cleaned = (location or "").strip()
        if not cleaned:
            raise WeatherLocationError("Location name or coordinates are required.")

        data = self._get_json(
            self.settings.open_meteo_geocoding_url,
            {"name": cleaned, "count": 5, "language": "en", "format": "json"},
        )
        results = data.get("results") or []
        if not results:
            raise WeatherLocationError(
                f"Could not find weather coordinates for location '{cleaned}'."
            )

        india_matches = [r for r in results if str(r.get("country_code", "")).upper() == "IN"]
        chosen = india_matches[0] if india_matches else results[0]

        lat = float(chosen["latitude"])
        lon = float(chosen["longitude"])
        parts = [
            str(chosen.get("name") or "").strip(),
            str(chosen.get("admin1") or "").strip(),
            str(chosen.get("country") or "").strip(),
        ]
        display_name = ", ".join(p for p in parts if p) or cleaned
        return lat, lon, display_name

    def fetch_weather(
        self,
        latitude: float,
        longitude: float,
        *,
        forecast_days: int | None = None,
    ) -> tuple[CurrentWeatherObservation, WeatherForecastSummary]:
        """Fetch current observations and multi-day daily forecast from Open-Meteo."""
        days = max(1, min(7, forecast_days or self.settings.weather_forecast_days))
        data = self._get_json(
            self.settings.open_meteo_forecast_url,
            {
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
                "daily": (
                    "temperature_2m_max,temperature_2m_min,precipitation_sum,"
                    "precipitation_probability_max,relative_humidity_2m_mean,wind_speed_10m_max"
                ),
                "forecast_days": days,
                "timezone": "auto",
            },
        )

        cur = data.get("current") or {}
        current_obs = CurrentWeatherObservation(
            observed_at=cur.get("time"),
            temperature_c=_opt_float(cur.get("temperature_2m")),
            humidity_percent=_opt_float(cur.get("relative_humidity_2m")),
            precipitation_mm=_opt_float(cur.get("precipitation")),
            wind_speed_kmh=_opt_float(cur.get("wind_speed_10m")),
        )

        daily = data.get("daily") or {}
        t_mins = _float_list(daily.get("temperature_2m_min"))
        t_maxs = _float_list(daily.get("temperature_2m_max"))
        rains = _float_list(daily.get("precipitation_sum"))
        rain_probs = _float_list(daily.get("precipitation_probability_max"))
        hums = _float_list(daily.get("relative_humidity_2m_mean"))
        winds = _float_list(daily.get("wind_speed_10m_max"))

        forecast_summary = WeatherForecastSummary(
            days=len(t_maxs) or days,
            temp_min_c=min(t_mins) if t_mins else None,
            temp_max_c=max(t_maxs) if t_maxs else None,
            total_rainfall_mm=round(sum(rains), 2) if rains else None,
            max_precipitation_probability_percent=max(rain_probs) if rain_probs else None,
            max_humidity_percent=max(hums) if hums else None,
            max_wind_speed_kmh=max(winds) if winds else None,
        )
        return current_obs, forecast_summary


def _opt_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        return round(float(val), 2)
    except (TypeError, ValueError):
        return None


def _float_list(values: Any) -> list[float]:
    if not isinstance(values, list):
        return []
    out: list[float] = []
    for v in values:
        f = _opt_float(v)
        if f is not None:
            out.append(f)
    return out


def detect_weather_risks(
    current: CurrentWeatherObservation,
    forecast: WeatherForecastSummary,
    *,
    language: str = "en",
) -> list[WeatherRiskAlert]:
    """Deterministically flag agricultural weather risks from observed & forecast data."""
    is_te = language == "te"
    risks: list[WeatherRiskAlert] = []

    rain_total = forecast.total_rainfall_mm if forecast.total_rainfall_mm is not None else 0.0
    cur_rain = current.precipitation_mm if current.precipitation_mm is not None else 0.0
    if rain_total >= 50.0 or cur_rain >= 15.0:
        risks.append(
            WeatherRiskAlert(
                risk_type="heavy_rain_waterlogging",
                severity="high",
                title=(
                    "భారీ వర్షం మరియు నీరు నిలిచే ప్రమాదం"
                    if is_te
                    else "Heavy Rainfall & Waterlogging Risk"
                ),
                detail=(
                    f"అంచనా మొత్తం వర్షపాతం {rain_total} మి.మీ., ప్రస్తుత వర్షపాతం {cur_rain} మి.మీ."
                    if is_te
                    else f"Forecast total rainfall is {rain_total} mm (current observation: {cur_rain} mm)."
                ),
            )
        )
    elif rain_total >= 15.0:
        risks.append(
            WeatherRiskAlert(
                risk_type="moderate_rainfall",
                severity="medium",
                title="మోస్తరు వర్షపాతం అంచనా" if is_te else "Moderate Rainfall Expected",
                detail=(
                    f"రాబోయే {forecast.days} రోజుల్లో {rain_total} మి.మీ. వర్షపాతం అంచనా."
                    if is_te
                    else f"Forecast rainfall is {rain_total} mm over the next {forecast.days} days."
                ),
            )
        )

    max_hum = max(
        [h for h in (current.humidity_percent, forecast.max_humidity_percent) if h is not None],
        default=0.0,
    )
    if max_hum >= 80.0:
        risks.append(
            WeatherRiskAlert(
                risk_type="high_humidity_fungal_risk",
                severity="high" if max_hum >= 88.0 else "medium",
                title=(
                    "అధిక తేమ — శిలీంధ్ర తెగుళ్ల అనుకూల పరిస్థితి"
                    if is_te
                    else "High Humidity Favorable for Fungal/Foliar Issues"
                ),
                detail=(
                    f"తేమ {max_hum}% వరకు ఉంది. ఆకు మచ్చలు లేదా ఎండు తెగులు లక్షణాల కోసం పంటను పరిశీలించండి."
                    if is_te
                    else f"Humidity reaches {max_hum}%. Monitor foliage closely; high humidity can favor leaf spots or blights."
                ),
            )
        )

    max_temp = max(
        [t for t in (current.temperature_c, forecast.temp_max_c) if t is not None],
        default=0.0,
    )
    if max_temp >= 38.0:
        risks.append(
            WeatherRiskAlert(
                risk_type="heat_stress",
                severity="high" if max_temp >= 41.0 else "medium",
                title=("అధిక ఉష్ణోగ్రత / వేడి ఒత్తిడి ప్రమాదం" if is_te else "Heat Stress Risk"),
                detail=(
                    f"గరిష్ట ఉష్ణోగ్రత {max_temp}°C వరకు చేరవచ్చు."
                    if is_te
                    else f"Peak temperature reaches {max_temp}°C, increasing evapotranspiration and heat stress."
                ),
            )
        )

    min_temp_vals = [t for t in (current.temperature_c, forecast.temp_min_c) if t is not None]
    if min_temp_vals and min(min_temp_vals) <= 10.0:
        min_t = min(min_temp_vals)
        risks.append(
            WeatherRiskAlert(
                risk_type="cold_stress",
                severity="medium",
                title=("చలి / తక్కువ ఉష్ణోగ్రత ఒత్తిడి" if is_te else "Low Temperature / Cold Stress"),
                detail=(
                    f"కనిష్ట ఉష్ణోగ్రత {min_t}°C వరకు తగ్గవచ్చు."
                    if is_te
                    else f"Minimum temperature drops to {min_t}°C."
                ),
            )
        )

    max_wind = max(
        [w for w in (current.wind_speed_kmh, forecast.max_wind_speed_kmh) if w is not None],
        default=0.0,
    )
    if max_wind >= 20.0:
        risks.append(
            WeatherRiskAlert(
                risk_type="high_wind_spray_drift",
                severity="medium",
                title=(
                    "బలమైన గాలులు — పిచికారీకి అనుకూలం కాదు"
                    if is_te
                    else "High Wind Speed (Spray Drift Risk)"
                ),
                detail=(
                    f"గాలి వేగం {max_wind} కి.మీ./గం. వరకు ఉండవచ్చు; గాలి ఎక్కువగా ఉన్నప్పుడు పిచికారీ చేయవద్దు."
                    if is_te
                    else f"Wind speed reaches {max_wind} km/h; avoid foliar spraying during high winds."
                ),
            )
        )

    if rain_total < 2.0 and max_temp >= 32.0:
        risks.append(
            WeatherRiskAlert(
                risk_type="dry_spell_moisture_stress",
                severity="low",
                title=("పొడి వాతావరణం — తేమ ఒత్తిడి అవకాశం" if is_te else "Dry Spell / Soil Moisture Deficit"),
                detail=(
                    f"రాబోయే {forecast.days} రోజుల్లో వర్షపాతం తక్కువగా ({rain_total} మి.మీ.) అంచనా."
                    if is_te
                    else f"Minimal rainfall ({rain_total} mm) expected over {forecast.days} days with warm temperatures."
                ),
            )
        )

    return risks


class WeatherAdvisoryService:
    """Module 5 service combining Open-Meteo weather, RAG agricultural KB, and Groq LLM."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        weather_client: OpenMeteoClient | None = None,
        groq_client: GroqClientWrapper | None = None,
        rag_advisor: RAGAdvisorService | None = None,
        observability: ObservabilityClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.weather_client = weather_client or OpenMeteoClient(settings=self.settings)
        self.groq = groq_client or GroqClientWrapper(self.settings)
        self.rag_advisor = rag_advisor or RAGAdvisorService(
            settings=self.settings,
            groq_client=self.groq,
        )
        self.obs = observability or ObservabilityClient(self.settings)

    def _retrieve_rag_context(
        self,
        crop: str,
        risks: list[WeatherRiskAlert],
    ) -> list[RetrievedChunk]:
        risk_terms = " ".join(r.risk_type.replace("_", " ") for r in risks) or "general management"
        rag_query = f"{crop} weather {risk_terms} prevention irrigation management"
        try:
            return self.rag_advisor.retrieve(
                rag_query,
                top_k=min(3, self.settings.rag_top_k),
                min_score=self.settings.rag_min_score,
                crop=normalize_crop(crop),
            )
        except (FileNotFoundError, RuntimeError) as exc:
            logger.info("Agriculture RAG index unavailable for weather advisory: %s", type(exc).__name__)
            return []

    def advise(self, request: WeatherAdvisoryRequest) -> WeatherAdvisoryResponse:
        """Fetch weather for location, detect risks, retrieve RAG context, and generate advice."""
        lang = normalize_language(request.preferred_language)
        lang_name = language_display_name(lang)
        default_expert = DEFAULT_EXPERT_NOTE_TE if lang == "te" else DEFAULT_EXPERT_NOTE_EN
        disclaimer = DEFAULT_WEATHER_DISCLAIMER_TE if lang == "te" else DEFAULT_WEATHER_DISCLAIMER_EN

        with self.obs.trace(
            "module5_weather_advisory",
            input_data={
                "location": request.location,
                "has_coords": request.latitude is not None and request.longitude is not None,
                "crop": request.crop,
                "growth_stage": request.growth_stage,
                "language": lang,
            },
            tags=["krishimitra", "phase2", "module5", "weather"],
        ) as trace_ctx:
            if request.latitude is not None and request.longitude is not None:
                lat = float(request.latitude)
                lon = float(request.longitude)
                location_name = (request.location or "").strip() or f"{lat:.4f}, {lon:.4f}"
            elif request.location and request.location.strip():
                lat, lon, location_name = self.weather_client.geocode_location(request.location)
            else:
                raise WeatherLocationError(
                    "Please provide either a location name or both latitude and longitude."
                )

            current_obs, forecast_summary = self.weather_client.fetch_weather(lat, lon)
            risks = detect_weather_risks(current_obs, forecast_summary, language=lang)
            retrieved = self._retrieve_rag_context(request.crop, risks)

            context_block = _build_context_block(retrieved) if retrieved else "None available."
            risk_block = (
                "\n".join(f"- [{r.severity.upper()}] {r.title}: {r.detail}" for r in risks)
                if risks
                else "No major weather risks detected."
            )

            user_prompt = (
                f"Output language: {lang_name} ({lang})\n"
                f"Location: {location_name} (lat={lat:.4f}, lon={lon:.4f})\n"
                f"Crop: {request.crop}\n"
                f"Growth stage: {request.growth_stage}\n\n"
                f"CURRENT OBSERVED WEATHER:\n"
                f"- Observed at: {current_obs.observed_at}\n"
                f"- Temperature: {current_obs.temperature_c} C\n"
                f"- Relative Humidity: {current_obs.humidity_percent} %\n"
                f"- Precipitation: {current_obs.precipitation_mm} mm\n"
                f"- Wind Speed: {current_obs.wind_speed_kmh} km/h\n\n"
                f"FORECAST SUMMARY (Next {forecast_summary.days} days):\n"
                f"- Min/Max Temp: {forecast_summary.temp_min_c} C to {forecast_summary.temp_max_c} C\n"
                f"- Total Rainfall: {forecast_summary.total_rainfall_mm} mm\n"
                f"- Max Precipitation Probability: {forecast_summary.max_precipitation_probability_percent} %\n"
                f"- Max Humidity: {forecast_summary.max_humidity_percent} %\n"
                f"- Max Wind Speed: {forecast_summary.max_wind_speed_kmh} km/h\n\n"
                f"DETECTED WEATHER RISKS:\n{risk_block}\n\n"
                f"AGRICULTURAL REFERENCE EXCERPTS:\n{context_block}\n\n"
                "Generate the weather-based irrigation and crop-protection advisory JSON."
            )

            raw_response = self.groq.chat_completion(
                model=self.settings.groq_llm_model,
                messages=[
                    {"role": "system", "content": _WEATHER_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=1536,
                json_mode=True,
            )
            parsed = extract_json_object(raw_response)

            verified_citations: list[Citation] = (
                verify_citations(parsed.get("cited_source_ids"), retrieved) if retrieved else []
            )
            rag_grounded = bool(verified_citations)

            irrigation_advice = [
                str(x).strip() for x in (parsed.get("irrigation_advice") or []) if str(x).strip()
            ]
            crop_protection_advice = [
                str(x).strip()
                for x in (parsed.get("crop_protection_advice") or [])
                if str(x).strip()
            ]

            response = WeatherAdvisoryResponse(
                location_name=location_name,
                latitude=lat,
                longitude=lon,
                crop=request.crop.strip(),
                growth_stage=request.growth_stage.strip() or "Unknown",
                language=lang,
                current_weather=current_obs,
                forecast_summary=forecast_summary,
                weather_risks=risks,
                irrigation_advice=irrigation_advice,
                crop_protection_advice=crop_protection_advice,
                summary=str(parsed.get("summary") or "").strip(),
                citations=verified_citations,
                rag_grounded=rag_grounded,
                expert_consultation_note=str(
                    parsed.get("expert_consultation_note") or default_expert
                ).strip(),
                disclaimer=disclaimer,
                model_used=self.settings.groq_llm_model,
            )
            trace_ctx["output"] = response.model_dump()
            trace_ctx["metadata"]["rag_grounded"] = rag_grounded
            trace_ctx["metadata"]["risk_count"] = len(risks)
            return response
