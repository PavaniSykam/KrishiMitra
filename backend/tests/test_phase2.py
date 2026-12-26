import asyncio
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any
from unittest.mock import patch

import httpx
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app
from app.schemas.phase2 import ImageMetadata
from app.services.auth.security import create_access_token
from app.services.history_service import save_diagnosis_record


SAMPLE_OPEN_METEO_FORECAST = {
    "latitude": 16.31,
    "longitude": 80.44,
    "timezone": "Asia/Kolkata",
    "timezone_abbreviation": "IST",
    "current_units": {
        "time": "iso8601",
        "temperature_2m": "°C",
        "relative_humidity_2m": "%",
        "precipitation": "mm",
        "rain": "mm",
        "wind_speed_10m": "km/h",
    },
    "current": {
        "time": "2026-12-26T13:00",
        "temperature_2m": 31.4,
        "relative_humidity_2m": 84,
        "precipitation": 1.2,
        "rain": 1.2,
        "wind_speed_10m": 12.5,
    },
    "daily_units": {
        "time": "iso8601",
        "temperature_2m_max": "°C",
        "temperature_2m_min": "°C",
        "precipitation_sum": "mm",
        "precipitation_probability_max": "%",
        "wind_speed_10m_max": "km/h",
    },
    "daily": {
        "time": ["2026-12-26", "2026-12-27"],
        "temperature_2m_max": [33.0, 32.5],
        "temperature_2m_min": [22.1, 21.8],
        "precipitation_sum": [6.5, 0.0],
        "precipitation_probability_max": [70, 15],
        "wind_speed_10m_max": [18.0, 14.0],
    },
}

SAMPLE_GEOCODING_RESULT = {
    "results": [
        {
            "name": "Guntur",
            "latitude": 16.3067,
            "longitude": 80.4365,
            "country": "India",
            "admin1": "Andhra Pradesh",
            "timezone": "Asia/Kolkata",
        }
    ]
}


class InsertResult:
    def __init__(self, inserted_id: ObjectId):
        self.inserted_id = inserted_id


class FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = list(docs)

    def sort(self, field: str, direction: int) -> "FakeCursor":
        self._docs.sort(key=lambda d: d.get(field, ""), reverse=(direction < 0))
        return self

    def skip(self, count: int) -> "FakeCursor":
        self._docs = self._docs[count:]
        return self

    def limit(self, count: int) -> "FakeCursor":
        self._docs = self._docs[:count]
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        if length is None:
            return deepcopy(self._docs)
        return deepcopy(self._docs[:length])


class FakeCollection:
    def __init__(self, should_fail: bool = False):
        self.docs: list[dict[str, Any]] = []
        self.should_fail = should_fail

    def _matches(self, doc: dict[str, Any], query: dict[str, Any]) -> bool:
        return all(doc.get(k) == v for k, v in query.items())

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        if self.should_fail:
            raise RuntimeError("Simulated MongoDB read error")
        for doc in self.docs:
            if self._matches(doc, query):
                return deepcopy(doc)
        return None

    async def insert_one(self, doc: dict[str, Any]) -> InsertResult:
        if self.should_fail:
            raise RuntimeError("Simulated MongoDB write error")
        new_doc = deepcopy(doc)
        new_doc["_id"] = new_doc.get("_id") or ObjectId()
        self.docs.append(new_doc)
        return InsertResult(new_doc["_id"])

    async def count_documents(self, query: dict[str, Any]) -> int:
        if self.should_fail:
            raise RuntimeError("Simulated MongoDB count error")
        return sum(1 for doc in self.docs if self._matches(doc, query))

    def find(self, query: dict[str, Any]) -> FakeCursor:
        return FakeCursor([doc for doc in self.docs if self._matches(doc, query)])


class FakeDatabase:
    def __init__(self):
        self.collections = {
            "users": FakeCollection(),
            "crop_health_history": FakeCollection(),
        }

    def __getitem__(self, name: str) -> FakeCollection:
        return self.collections[name]


@pytest.fixture
def phase2_client():
    fake_db = FakeDatabase()
    with (
        patch.object(settings, "MONGODB_URI", ""),
        patch.object(settings, "JWT_SECRET", "phase2-unit-test-secret-not-for-prod-123"),
        patch("app.services.auth.security.get_database", return_value=fake_db),
        patch("app.services.history_service.get_database", return_value=fake_db),
    ):
        with TestClient(app) as client:
            yield client, fake_db


def _make_mock_async_client(handler):
    transport = httpx.MockTransport(handler)
    return httpx.AsyncClient(transport=transport)


# ---------------------------------------------------------------------------
# Module 5: Weather Tests
# ---------------------------------------------------------------------------


def test_weather_valid_coordinates(phase2_client):
    client, _ = phase2_client

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.open-meteo.com"
        assert request.url.params["latitude"] == "16.31"
        assert request.url.params["longitude"] == "80.44"
        assert "temperature_2m" in request.url.params["current"]
        assert "relative_humidity_2m" in request.url.params["current"]
        assert "precipitation" in request.url.params["current"]
        assert "rain" in request.url.params["current"]
        assert "wind_speed_10m" in request.url.params["current"]
        return httpx.Response(200, json=SAMPLE_OPEN_METEO_FORECAST)

    with patch(
        "app.services.weather_service.httpx.AsyncClient",
        return_value=_make_mock_async_client(handler),
    ):
        res = client.get("/weather", params={"lat": 16.31, "lon": 80.44, "language": "en"})

    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "open-meteo"
    assert body["location"]["timezone"] == "Asia/Kolkata"
    assert body["current"]["time"] == "2026-12-26T13:00"
    assert body["current"]["temperature_2m"] == 31.4
    assert body["current_units"]["temperature_2m"] == "°C"
    assert body["current_units"]["wind_speed_10m"] == "km/h"
    assert len(body["forecast"]) == 2
    assert body["forecast"][0]["date"] == "2026-12-26"
    assert body["forecast_units"]["precipitation_sum"] == "mm"
    # Current conditions and forecast are strictly separate objects.
    assert "temperature_2m_max" not in body["current"]
    assert "relative_humidity_2m" not in body["forecast"][0]
    assert len(body["advisory_notes"]) >= 1


def test_weather_valid_location_geocoding_telugu(phase2_client):
    client, _ = phase2_client

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "geocoding-api.open-meteo.com":
            assert request.url.params["name"] == "Guntur"
            return httpx.Response(200, json=SAMPLE_GEOCODING_RESULT)
        return httpx.Response(200, json=SAMPLE_OPEN_METEO_FORECAST)

    with patch(
        "app.services.weather_service.httpx.AsyncClient",
        return_value=_make_mock_async_client(handler),
    ):
        res = client.get("/weather", params={"location": "Guntur", "language": "te"})

    assert res.status_code == 200
    body = res.json()
    assert body["location"]["name"] == "Guntur"
    assert body["location"]["country"] == "India"
    assert body["location"]["admin1"] == "Andhra Pradesh"
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in " ".join(body["advisory_notes"]))


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"lat": 16.3},
        {"lon": 80.4},
        {"lat": 95.0, "lon": 80.4},
        {"lat": 16.3, "lon": -190.0},
        {"lat": 16.3, "lon": 80.4, "location": "Guntur"},
        {"location": "   "},
    ],
)
def test_weather_invalid_and_conflicting_inputs(phase2_client, params):
    client, _ = phase2_client
    res = client.get("/weather", params=params)
    assert res.status_code == 400
    assert "detail" in res.json()


def test_weather_location_not_found(phase2_client):
    client, _ = phase2_client

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"results": []})

    with patch(
        "app.services.weather_service.httpx.AsyncClient",
        return_value=_make_mock_async_client(handler),
    ):
        res = client.get("/weather", params={"location": "NowhereVillageXYZ"})

    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_weather_timeout_returns_504(phase2_client):
    client, _ = phase2_client

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    with patch(
        "app.services.weather_service.httpx.AsyncClient",
        return_value=_make_mock_async_client(handler),
    ):
        res = client.get("/weather", params={"lat": 16.3, "lon": 80.4})

    assert res.status_code == 504
    assert "timed out" in res.json()["detail"].lower()


def test_weather_upstream_failure_returns_502(phase2_client):
    client, _ = phase2_client

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"reason": "internal error"})

    with patch(
        "app.services.weather_service.httpx.AsyncClient",
        return_value=_make_mock_async_client(handler),
    ):
        res = client.get("/weather", params={"lat": 16.3, "lon": 80.4})

    assert res.status_code == 502
    assert "detail" in res.json()


def test_weather_incomplete_payload_returns_502(phase2_client):
    client, _ = phase2_client

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"latitude": 16.3})

    with patch(
        "app.services.weather_service.httpx.AsyncClient",
        return_value=_make_mock_async_client(handler),
    ):
        res = client.get("/weather", params={"lat": 16.3, "lon": 80.4})

    assert res.status_code == 502


# ---------------------------------------------------------------------------
# Module 6: Crop Health History Tests
# ---------------------------------------------------------------------------


def _seed_user(fake_db: FakeDatabase, identifier: str) -> tuple[str, dict[str, str]]:
    oid = ObjectId()
    fake_db.collections["users"].docs.append(
        {
            "_id": oid,
            "full_name": identifier,
            "identifier": identifier,
            "password_hash": "hashed",
            "preferred_language": "en",
            "created_at": "2026-12-26T00:00:00+00:00",
        }
    )
    token = create_access_token(str(oid), identifier)
    return str(oid), {"Authorization": f"Bearer {token}"}


def test_history_list_pagination_and_user_isolation(phase2_client):
    client, fake_db = phase2_client
    user1_id, headers1 = _seed_user(fake_db, "farmer1@example.com")
    user2_id, headers2 = _seed_user(fake_db, "farmer2@example.com")

    # Seed 3 records for user1 and 1 for user2
    oid1 = ObjectId()
    oid2 = ObjectId()
    oid3 = ObjectId()
    oid_other = ObjectId()
    fake_db.collections["crop_health_history"].docs.extend(
        [
            {
                "_id": oid1,
                "user_id": user1_id,
                "crop_name": "Tomato",
                "growth_stage": "vegetative",
                "visible_symptoms": ["spots"],
                "possible_diseases": ["Early blight"],
                "advisory_summary": "Summary 1",
                "image_metadata": {"filename": "a.png", "size_bytes": 123, "content_type": "image/png"},
                "language": "en",
                "created_at": "2026-12-24T10:00:00+00:00",
            },
            {
                "_id": oid2,
                "user_id": user1_id,
                "crop_name": "Rice",
                "growth_stage": "flowering",
                "visible_symptoms": [],
                "possible_diseases": ["No disease detected"],
                "advisory_summary": "Summary 2",
                "image_metadata": {"filename": "b.jpg", "size_bytes": 456, "content_type": "image/jpeg"},
                "language": "en",
                "created_at": "2026-12-25T10:00:00+00:00",
            },
            {
                "_id": oid3,
                "user_id": user1_id,
                "crop_name": "Chilli",
                "growth_stage": None,
                "visible_symptoms": ["curling"],
                "possible_diseases": ["Leaf curl"],
                "advisory_summary": "Summary 3",
                "image_metadata": {"filename": "c.png", "size_bytes": 789, "content_type": "image/png"},
                "language": "te",
                "created_at": "2026-12-26T10:00:00+00:00",
            },
            {
                "_id": oid_other,
                "user_id": user2_id,
                "crop_name": "Cotton",
                "growth_stage": None,
                "visible_symptoms": [],
                "possible_diseases": [],
                "advisory_summary": "User 2 private",
                "image_metadata": {},
                "language": "en",
                "created_at": "2026-12-26T11:00:00+00:00",
            },
        ]
    )

    # Unauthenticated returns 401
    assert client.get("/history").status_code == 401

    # Paginated list for user1 (newest first, total=3)
    res = client.get("/history", params={"limit": 2, "skip": 0}, headers=headers1)
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["skip"] == 0
    assert [item["record_id"] for item in body["items"]] == [str(oid3), str(oid2)]
    assert all(isinstance(item["record_id"], str) for item in body["items"])

    # Second page
    res_page2 = client.get("/history", params={"limit": 2, "skip": 2}, headers=headers1)
    assert [item["record_id"] for item in res_page2.json()["items"]] == [str(oid1)]

    # Single record owned by user1
    single = client.get(f"/history/{oid2}", headers=headers1)
    assert single.status_code == 200
    assert single.json()["record_id"] == str(oid2)
    assert single.json()["crop_name"] == "Rice"

    # Cross-user access is denied with 404
    assert client.get(f"/history/{oid_other}", headers=headers1).status_code == 404
    assert client.get(f"/history/{oid1}", headers=headers2).status_code == 404

    # Invalid ID format -> 400; missing valid ObjectId -> 404
    assert client.get("/history/not-an-object-id", headers=headers1).status_code == 400
    assert client.get(f"/history/{ObjectId()}", headers=headers1).status_code == 404


def test_save_diagnosis_record_helper_and_db_failure_fallback(phase2_client):
    _, fake_db = phase2_client

    async def _run():
        saved = await save_diagnosis_record(
            user_id="user-123",
            crop_name="Tomato",
            growth_stage="flowering",
            visible_symptoms=["yellow spots"],
            possible_diseases=["Early blight"],
            advisory_summary="Monitor lower leaves.",
            image_metadata=ImageMetadata(
                filename="leaf.png", size_bytes=2048, content_type="image/png"
            ),
            language="en",
        )
        assert saved is not None
        assert isinstance(saved.record_id, str)
        assert ObjectId.is_valid(saved.record_id)
        assert "image_bytes" not in fake_db.collections["crop_health_history"].docs[0]

        # Graceful fallback when insert fails
        fake_db.collections["crop_health_history"].should_fail = True
        failed = await save_diagnosis_record(
            user_id="user-123",
            crop_name="Tomato",
            growth_stage=None,
            visible_symptoms=[],
            possible_diseases=[],
            advisory_summary="",
            image_metadata=ImageMetadata(),
            language="en",
        )
        assert failed is None

        # Graceful fallback when DB is None
        with patch("app.services.history_service.get_database", return_value=None):
            unavailable = await save_diagnosis_record(
                user_id="user-123",
                crop_name="Tomato",
                growth_stage=None,
                visible_symptoms=[],
                possible_diseases=[],
                advisory_summary="",
                image_metadata=ImageMetadata(),
                language="en",
            )
            assert unavailable is None

    asyncio.run(_run())


def test_history_mongodb_unavailable_returns_503():
    fake_db = FakeDatabase()
    with (
        patch.object(settings, "MONGODB_URI", ""),
        patch.object(settings, "JWT_SECRET", "phase2-unit-test-secret-not-for-prod-123"),
        patch("app.services.auth.security.get_database", return_value=fake_db),
        patch("app.services.history_service.get_database", return_value=None),
    ):
        _, headers = _seed_user(fake_db, "farmer_offline@example.com")
        with TestClient(app) as client:
            assert client.get("/history", headers=headers).status_code == 503
            assert client.get(f"/history/{ObjectId()}", headers=headers).status_code == 503


# ---------------------------------------------------------------------------
# Module 7: Government Schemes Tests
# ---------------------------------------------------------------------------


def test_schemes_chat_stub_en_and_te(phase2_client):
    client, _ = phase2_client

    res_en = client.post(
        "/schemes/chat",
        json={"question": "What is PM-KISAN eligibility?", "language": "en"},
    )
    assert res_en.status_code == 200
    body_en = res_en.json()
    assert body_en["status"] == "stub"
    assert body_en["language"] == "en"
    assert body_en["sources"] == []
    assert body_en["answer"]

    res_te = client.post(
        "/schemes/chat",
        json={"question": "రైతు భరోసా పథకం వివరాలు ఏమిటి?", "language": "te"},
    )
    assert res_te.status_code == 200
    body_te = res_te.json()
    assert body_te["status"] == "stub"
    assert body_te["language"] == "te"
    assert body_te["sources"] == []
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in body_te["answer"])


def test_schemes_chat_invalid_question_returns_422(phase2_client):
    client, _ = phase2_client
    assert client.post("/schemes/chat", json={"question": "", "language": "en"}).status_code == 422
    assert client.post("/schemes/chat", json={"question": "   ", "language": "en"}).status_code == 422


# ---------------------------------------------------------------------------
# Application Docs & Route Integrity
# ---------------------------------------------------------------------------


def test_docs_and_no_duplicate_routes():
    with patch.object(settings, "MONGODB_URI", ""):
        with TestClient(app) as client:
            docs_res = client.get("/docs")
            assert docs_res.status_code == 200

            openapi = app.openapi()
            seen_ops: set[tuple[str, str]] = set()
            for path, methods in openapi["paths"].items():
                for method in methods:
                    key = (path, method.upper())
                    assert key not in seen_ops, f"Duplicate route detected: {key}"
                    seen_ops.add(key)

            for expected in (
                ("/health", "GET"),
                ("/upload", "POST"),
                ("/chat", "POST"),
                ("/transcribe", "POST"),
                ("/tts", "POST"),
                ("/report", "POST"),
                ("/weather", "GET"),
                ("/history", "GET"),
                ("/history/{record_id}", "GET"),
                ("/schemes/chat", "POST"),
            ):
                assert expected in seen_ops, f"Missing expected route: {expected}"
