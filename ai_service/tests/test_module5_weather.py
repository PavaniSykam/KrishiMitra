"""Offline mocked unit and FastAPI contract tests for Module 5 (Weather Advisory)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_service.api_contract import create_router
from ai_service.config import Settings
from ai_service.modules.rag_pipeline import RAGAdvisorService, RagIndex
from ai_service.modules.weather_advisory import (
    OpenMeteoClient,
    WeatherAdvisoryService,
    WeatherLocationError,
    WeatherServiceError,
    detect_weather_risks,
)
from ai_service.observability import ObservabilityClient
from ai_service.schemas import (
    CurrentWeatherObservation,
    WeatherAdvisoryRequest,
    WeatherForecastSummary,
)
from ai_service.tests.test_phase1 import FakeGroqClient, generate_sample_pdfs


def _sample_geocoding_payload() -> dict[str, Any]:
    return {
        "results": [
            {
                "name": "Guntur",
                "latitude": 16.3067,
                "longitude": 80.4365,
                "country_code": "IN",
                "country": "India",
                "admin1": "Andhra Pradesh",
            }
        ]
    }


def _sample_forecast_payload(*, high_rain: bool = False, heatwave: bool = False) -> dict[str, Any]:
    if heatwave:
        return {
            "current": {
                "time": "2026-12-26T14:00",
                "temperature_2m": 39.5,
                "relative_humidity_2m": 32,
                "precipitation": 0.0,
                "wind_speed_10m": 12.0,
            },
            "daily": {
                "temperature_2m_min": [26.0, 27.0, 26.5],
                "temperature_2m_max": [40.2, 41.5, 39.8],
                "precipitation_sum": [0.0, 0.0, 0.0],
                "precipitation_probability_max": [5, 0, 5],
                "relative_humidity_2m_mean": [35, 32, 34],
                "wind_speed_10m_max": [14.0, 15.0, 13.0],
            },
        }
    rain_vals = [22.0, 18.0, 16.0] if high_rain else [2.0, 4.0, 1.5]
    return {
        "current": {
            "time": "2026-12-26T14:00",
            "temperature_2m": 29.4,
            "relative_humidity_2m": 84,
            "precipitation": 3.5 if high_rain else 0.0,
            "wind_speed_10m": 22.5 if high_rain else 10.0,
        },
        "daily": {
            "temperature_2m_min": [22.0, 21.5, 22.2],
            "temperature_2m_max": [31.0, 30.5, 31.8],
            "precipitation_sum": rain_vals,
            "precipitation_probability_max": [85, 80, 75] if high_rain else [20, 30, 15],
            "relative_humidity_2m_mean": [88, 86, 82] if high_rain else [68, 70, 65],
            "wind_speed_10m_max": [24.0, 21.0, 18.0] if high_rain else [12.0, 11.0, 10.0],
        },
    }


def _mock_open_meteo_transport(*, high_rain: bool = False, heatwave: bool = False, empty_geo: bool = False, timeout: bool = False):
    def handler(request: httpx.Request) -> httpx.Response:
        if timeout:
            raise httpx.ReadTimeout("Simulated timeout", request=request)
        url_str = str(request.url)
        if "geocoding-api.open-meteo.com" in url_str:
            payload = {"results": []} if empty_geo else _sample_geocoding_payload()
            return httpx.Response(200, json=payload, request=request)
        return httpx.Response(
            200,
            json=_sample_forecast_payload(high_rain=high_rain, heatwave=heatwave),
            request=request,
        )

    return httpx.MockTransport(handler)


def test_open_meteo_geocoding_and_forecast_separation():
    http_client = httpx.Client(transport=_mock_open_meteo_transport(high_rain=True))
    om = OpenMeteoClient(http_client=http_client)
    lat, lon, name = om.geocode_location("Guntur")
    assert lat == pytest.approx(16.3067)
    assert lon == pytest.approx(80.4365)
    assert "Guntur" in name

    cur, forecast = om.fetch_weather(lat, lon)
    assert cur.observed_at == "2026-12-26T14:00"
    assert cur.temperature_c == 29.4
    assert cur.humidity_percent == 84.0
    assert forecast.days == 3
    assert forecast.total_rainfall_mm == 56.0
    assert forecast.max_humidity_percent == 88.0


def test_open_meteo_location_and_timeout_errors():
    empty_client = OpenMeteoClient(
        http_client=httpx.Client(transport=_mock_open_meteo_transport(empty_geo=True))
    )
    with pytest.raises(WeatherLocationError):
        empty_client.geocode_location("NonexistentVillageXYZ")

    timeout_client = OpenMeteoClient(
        http_client=httpx.Client(transport=_mock_open_meteo_transport(timeout=True))
    )
    with pytest.raises(WeatherServiceError) as exc_info:
        timeout_client.fetch_weather(16.3, 80.4)
    assert exc_info.value.status_code == 503


def test_deterministic_weather_risk_detection_en_and_te():
    cur = CurrentWeatherObservation(
        temperature_c=29.0, humidity_percent=85.0, precipitation_mm=4.0, wind_speed_kmh=22.0
    )
    forecast = WeatherForecastSummary(
        days=5,
        temp_min_c=21.0,
        temp_max_c=32.0,
        total_rainfall_mm=58.0,
        max_humidity_percent=90.0,
        max_wind_speed_kmh=24.0,
    )
    risks_en = detect_weather_risks(cur, forecast, language="en")
    types_en = {r.risk_type for r in risks_en}
    assert {"heavy_rain_waterlogging", "high_humidity_fungal_risk", "high_wind_spray_drift"} <= types_en

    risks_te = detect_weather_risks(
        CurrentWeatherObservation(temperature_c=40.0, humidity_percent=30.0),
        WeatherForecastSummary(days=5, temp_min_c=26.0, temp_max_c=41.5, total_rainfall_mm=0.0),
        language="te",
    )
    types_te = {r.risk_type for r in risks_te}
    assert {"heat_stress", "dry_spell_moisture_stress"} <= types_te


def test_weather_advisory_with_rag_grounding_and_missing_index_fallback(tmp_path: Path):
    kb_dir = tmp_path / "kb"
    generate_sample_pdfs(kb_dir)
    idx = RagIndex.build_from_directory(kb_dir, knowledge_base="agriculture")
    settings = Settings(groq_api_key="test-key", rag_min_score=0.02)
    noop_obs = ObservabilityClient(Settings())

    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "summary": "High humidity and rain forecast in Guntur require drainage and foliage monitoring.",
                    "irrigation_advice": ["Pause irrigation during expected rainfall."],
                    "crop_protection_advice": ["Monitor tomato leaves for early blight symptoms."],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_note": "Consult local KVK before spraying.",
                }
            )
        ]
    )
    rag_advisor = RAGAdvisorService(
        index=idx, settings=settings, groq_client=groq, observability=noop_obs  # type: ignore[arg-type]
    )
    om = OpenMeteoClient(
        settings=settings,
        http_client=httpx.Client(transport=_mock_open_meteo_transport(high_rain=True)),
    )
    service = WeatherAdvisoryService(
        settings=settings,
        weather_client=om,
        groq_client=groq,  # type: ignore[arg-type]
        rag_advisor=rag_advisor,
        observability=noop_obs,
    )

    res = service.advise(
        WeatherAdvisoryRequest(
            location="Guntur",
            crop="Tomato",
            growth_stage="Flowering",
            preferred_language="en",
        )
    )
    assert res.rag_grounded is True
    assert len(res.citations) == 1
    assert res.citations[0].source_id == "S1"
    assert res.forecast_summary.total_rainfall_mm == 56.0
    assert "do not confirm" in res.disclaimer.lower()

    # Fallback when RAG index is missing on disk
    missing_rag = RAGAdvisorService(
        index=None,
        index_dir=tmp_path / "does_not_exist",
        settings=settings,
        groq_client=groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    groq_te = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "summary": "రాబోయే రోజుల్లో అధిక వేడి ఉంది; సాయంత్రం వేళల్లో నీరు పెట్టండి.",
                    "irrigation_advice": ["సాయంత్రం లేదా ఉదయం వేళల్లో తేలికపాటి నీటిపారుదల చేయండి."],
                    "crop_protection_advice": ["ఆకులపై వేడి ఒత్తిడిని గమనించండి."],
                    "cited_source_ids": [],
                    "expert_consultation_note": "స్థానిక KVK నిపుణులను సంప్రదించండి.",
                }
            )
        ]
    )
    om_heat = OpenMeteoClient(
        settings=settings,
        http_client=httpx.Client(transport=_mock_open_meteo_transport(heatwave=True)),
    )
    service_te = WeatherAdvisoryService(
        settings=settings,
        weather_client=om_heat,
        groq_client=groq_te,  # type: ignore[arg-type]
        rag_advisor=missing_rag,
        observability=noop_obs,
    )
    res_te = service_te.advise(
        WeatherAdvisoryRequest(
            latitude=17.385,
            longitude=78.4867,
            crop="Chilli",
            growth_stage="Vegetative",
            preferred_language="te",
        )
    )
    assert res_te.language == "te"
    assert res_te.rag_grounded is False
    assert res_te.citations == []
    assert any(r.risk_type == "heat_stress" for r in res_te.weather_risks)


def test_weather_fastapi_endpoint_and_error_handling(tmp_path: Path):
    settings = Settings(groq_api_key="test-key")
    noop_obs = ObservabilityClient(Settings())
    missing_rag = RAGAdvisorService(
        index=None,
        index_dir=tmp_path / "missing",
        settings=settings,
        groq_client=FakeGroqClient(),  # type: ignore[arg-type]
        observability=noop_obs,
    )
    groq_ok = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "summary": "Weather is warm and humid.",
                    "irrigation_advice": ["Check soil moisture before irrigating."],
                    "crop_protection_advice": ["Inspect foliage after rain."],
                    "cited_source_ids": [],
                }
            )
        ]
    )
    service_ok = WeatherAdvisoryService(
        settings=settings,
        weather_client=OpenMeteoClient(
            settings=settings,
            http_client=httpx.Client(transport=_mock_open_meteo_transport()),
        ),
        groq_client=groq_ok,  # type: ignore[arg-type]
        rag_advisor=missing_rag,
        observability=noop_obs,
    )
    app = FastAPI()
    app.include_router(create_router(weather_service=service_ok, rag_advisor=missing_rag))
    client = TestClient(app)

    r_ok = client.post(
        "/api/v1/ai/weather/advise",
        json={"location": "Guntur", "crop": "Cotton", "growth_stage": "Flowering"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["crop"] == "Cotton"

    # Missing both location and coordinates -> 400
    r_bad = client.post("/api/v1/ai/weather/advise", json={"crop": "Cotton"})
    assert r_bad.status_code == 400

    # Timeout -> 503 without internal leakage
    service_timeout = WeatherAdvisoryService(
        settings=settings,
        weather_client=OpenMeteoClient(
            settings=settings,
            http_client=httpx.Client(transport=_mock_open_meteo_transport(timeout=True)),
        ),
        groq_client=groq_ok,  # type: ignore[arg-type]
        rag_advisor=missing_rag,
        observability=noop_obs,
    )
    app_to = FastAPI()
    app_to.include_router(create_router(weather_service=service_timeout, rag_advisor=missing_rag))
    r_to = TestClient(app_to).post(
        "/api/v1/ai/weather/advise",
        json={"location": "Guntur", "crop": "Cotton"},
    )
    assert r_to.status_code == 503
    assert "open-meteo" not in r_to.text.lower()
