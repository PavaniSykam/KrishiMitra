import sys
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
for p in (str(BACKEND_DIR), str(PROJECT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.config import settings
from app.main import app
from app.services.auth.security import create_access_token
from ai_service.modules.weather_advisory import WeatherLocationError, WeatherServiceError
from ai_service.schemas import (
    CurrentWeatherObservation,
    WeatherAdvisoryResponse,
    WeatherForecastSummary,
)


class _FakeUsersForAuth:
    def __init__(self, user_doc):
        self._user = user_doc

    async def find_one(self, query):
        if query.get("_id") == self._user["_id"]:
            return self._user
        return None


class _FakeDB:
    def __init__(self, user_doc):
        self._users = _FakeUsersForAuth(user_doc)

    def __getitem__(self, name):
        if name == "users":
            return self._users
        raise KeyError(name)


@pytest.fixture
def auth_headers():
    user_id = ObjectId()
    fake_user = {
        "_id": user_id,
        "full_name": "Test Farmer",
        "identifier": "farmer@example.com",
        "preferred_language": "en",
        "district": "Guntur",
        "primary_crops": ["Tomato"],
    }
    with (
        patch.object(settings, "JWT_SECRET", "unit-test-secret-key-for-weather-12345"),
        patch("app.services.auth.security.get_database", return_value=_FakeDB(fake_user)),
    ):
        token = create_access_token(str(user_id), "farmer@example.com")
        yield {"Authorization": f"Bearer {token}"}


def test_weather_requires_jwt_401():
    client = TestClient(app)
    r_missing = client.post("/weather/advise", json={"location": "Guntur", "crop": "Tomato"})
    assert r_missing.status_code == 401

    with patch.object(settings, "JWT_SECRET", "unit-test-secret-key-for-weather-12345"):
        r_invalid = client.post(
            "/weather/advise",
            headers={"Authorization": "Bearer invalid.jwt.token"},
            json={"location": "Guntur", "crop": "Tomato"},
        )
        assert r_invalid.status_code == 401


def test_weather_valid_jwt_returns_200(auth_headers):
    mock_resp = WeatherAdvisoryResponse(
        location_name="Guntur, Andhra Pradesh, India",
        latitude=16.3067,
        longitude=80.4365,
        crop="Tomato",
        growth_stage="Flowering",
        language="en",
        current_weather=CurrentWeatherObservation(temperature_c=30.0, humidity_percent=80.0),
        forecast_summary=WeatherForecastSummary(days=5, temp_min_c=22.0, temp_max_c=33.0, total_rainfall_mm=12.0),
        irrigation_advice=["Check soil moisture before irrigating."],
        crop_protection_advice=["Monitor lower leaves."],
        summary="Warm and humid conditions.",
        rag_grounded=False,
        model_used="openai/gpt-oss-20b",
    )
    client = TestClient(app)
    with patch("ai_service.modules.weather_advisory.WeatherAdvisoryService.advise", return_value=mock_resp):
        r_ok = client.post(
            "/weather/advise",
            headers=auth_headers,
            json={"location": "Guntur", "crop": "Tomato"},
        )
    assert r_ok.status_code == 200
    assert r_ok.json()["crop"] == "Tomato"


def test_weather_groq_rate_limit_and_timeout_safe_errors(auth_headers):
    from groq import APITimeoutError, RateLimitError

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp_429 = httpx.Response(429, request=req)
    rate_err = RateLimitError("gsk_secret_leaked_key rate limit", response=resp_429, body=None)
    timeout_err = APITimeoutError(request=req)

    client = TestClient(app)
    for err in (rate_err, timeout_err):
        with patch("ai_service.modules.weather_advisory.WeatherAdvisoryService.advise", side_effect=err):
            r = client.post(
                "/weather/advise",
                headers=auth_headers,
                json={"location": "Guntur", "crop": "Tomato"},
            )
        assert r.status_code == 503
        assert "gsk_secret" not in r.text


def test_weather_validation_and_location_errors(auth_headers):
    client = TestClient(app)
    r_422 = client.post("/weather/advise", headers=auth_headers, json={"location": "Guntur"})
    assert r_422.status_code == 422

    with patch(
        "ai_service.modules.weather_advisory.WeatherAdvisoryService.advise",
        side_effect=WeatherLocationError("Location name or coordinates are required."),
    ):
        r_400 = client.post("/weather/advise", headers=auth_headers, json={"crop": "Tomato"})
    assert r_400.status_code == 400

    with patch(
        "ai_service.modules.weather_advisory.WeatherAdvisoryService.advise",
        side_effect=WeatherServiceError("Weather service is temporarily unavailable.", status_code=503),
    ):
        r_503 = client.post(
            "/weather/advise",
            headers=auth_headers,
            json={"location": "Guntur", "crop": "Tomato"},
        )
    assert r_503.status_code == 503


def test_short_hs256_jwt_secret_rejected():
    from fastapi import HTTPException
    from app.services.auth.security import _require_jwt_secret

    short_secret = "too-short-hs256-secret"
    with (
        patch.object(settings, "JWT_ALGORITHM", "HS256"),
        patch.object(settings, "JWT_SECRET", short_secret),
    ):
        with pytest.raises(HTTPException) as exc_info:
            _require_jwt_secret()
        assert exc_info.value.status_code == 500
        assert short_secret not in exc_info.value.detail


def test_valid_32_byte_hs256_jwt_secret_works():
    user_id = ObjectId()
    fake_user = {
        "_id": user_id,
        "full_name": "Test Farmer",
        "identifier": "farmer32@example.com",
        "preferred_language": "en",
        "district": "Guntur",
        "primary_crops": ["Tomato"],
    }
    exact_32_secret = "u" * 32
    mock_resp = WeatherAdvisoryResponse(
        location_name="Guntur, Andhra Pradesh, India",
        latitude=16.3067,
        longitude=80.4365,
        crop="Tomato",
        growth_stage="Flowering",
        language="en",
        current_weather=CurrentWeatherObservation(temperature_c=30.0, humidity_percent=80.0),
        forecast_summary=WeatherForecastSummary(days=5, temp_min_c=22.0, temp_max_c=33.0, total_rainfall_mm=12.0),
        irrigation_advice=["Check soil moisture."],
        crop_protection_advice=["Monitor leaves."],
        summary="Warm conditions.",
        rag_grounded=False,
        model_used="openai/gpt-oss-20b",
    )
    client = TestClient(app)
    with (
        patch.object(settings, "JWT_ALGORITHM", "HS256"),
        patch.object(settings, "JWT_SECRET", exact_32_secret),
        patch("app.services.auth.security.get_database", return_value=_FakeDB(fake_user)),
        patch("ai_service.modules.weather_advisory.WeatherAdvisoryService.advise", return_value=mock_resp),
    ):
        token = create_access_token(str(user_id), "farmer32@example.com")
        r = client.post(
            "/weather/advise",
            headers={"Authorization": f"Bearer {token}"},
            json={"location": "Guntur", "crop": "Tomato"},
        )
    assert r.status_code == 200
