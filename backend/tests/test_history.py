import sys
from copy import deepcopy
from pathlib import Path
from typing import Any
from unittest.mock import patch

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
from ai_service.schemas import CropHealthAnalysisResponse, DiagnosisHistoryEntry


class _InsertResult:
    def __init__(self, inserted_id: ObjectId):
        self.inserted_id = inserted_id


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = docs

    def sort(self, field: str, direction: int):
        reverse = direction < 0
        self._docs = sorted(self._docs, key=lambda d: d.get(field, ""), reverse=reverse)
        return self

    def limit(self, count: int):
        self._docs = self._docs[:count]
        return self

    async def to_list(self, length: int):
        return [deepcopy(d) for d in self._docs[:length]]


class _FakeCollection:
    def __init__(self, docs: list[dict[str, Any]] | None = None):
        self.docs: list[dict[str, Any]] = docs or []

    async def find_one(self, query: dict[str, Any]):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return deepcopy(d)
        return None

    async def insert_one(self, doc: dict[str, Any]):
        new_doc = deepcopy(doc)
        new_doc["_id"] = ObjectId()
        self.docs.append(new_doc)
        return _InsertResult(new_doc["_id"])

    def find(self, query: dict[str, Any]):
        matched = [
            deepcopy(d)
            for d in self.docs
            if all(d.get(k) == v for k, v in query.items())
        ]
        return _FakeCursor(matched)


class _FakeDB:
    def __init__(self, users: list[dict[str, Any]]):
        self.users = _FakeCollection(users)
        self.history = _FakeCollection()

    def __getitem__(self, name: str):
        if name == "users":
            return self.users
        if name == "crop_health_history":
            return self.history
        raise KeyError(name)


def test_history_endpoints_require_jwt_401():
    client = TestClient(app)
    assert client.get("/history/diagnoses").status_code == 401
    assert client.post("/history/diagnoses", json={"crop": "Tomato"}).status_code == 401
    assert client.post("/history/analyze", json={"crop": "Tomato"}).status_code == 401


def test_history_user_isolation_and_trend_analysis():
    user_a = {"_id": ObjectId(), "full_name": "Farmer A", "identifier": "a@example.com"}
    user_b = {"_id": ObjectId(), "full_name": "Farmer B", "identifier": "b@example.com"}
    fake_db = _FakeDB([user_a, user_b])

    secret = "unit-test-secret-key-for-history-12345"
    with (
        patch.object(settings, "JWT_SECRET", secret),
        patch("app.services.auth.security.get_database", return_value=fake_db),
        patch("app.routers.history.get_database", return_value=fake_db),
    ):
        token_a = create_access_token(str(user_a["_id"]), "a@example.com")
        token_b = create_access_token(str(user_b["_id"]), "b@example.com")
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        client = TestClient(app)
        r1 = client.post(
            "/history/diagnoses",
            headers=headers_a,
            json={
                "crop": "Tomato",
                "visible_symptoms": ["Brown spots", "Yellowing"],
                "created_at": "2026-12-10T10:00:00Z",
            },
        )
        assert r1.status_code == 201

        r2 = client.post(
            "/history/diagnoses",
            headers=headers_a,
            json={
                "crop": "Tomato",
                "visible_symptoms": ["Brown spots"],
                "created_at": "2026-12-18T10:00:00Z",
            },
        )
        assert r2.status_code == 201

        # User B saves a Chilli record
        r_b = client.post(
            "/history/diagnoses",
            headers=headers_b,
            json={"crop": "Chilli", "visible_symptoms": ["Leaf curl"]},
        )
        assert r_b.status_code == 201

        # User A only sees User A's 2 records; User B only sees User B's 1 record
        list_a = client.get("/history/diagnoses", headers=headers_a).json()
        list_b = client.get("/history/diagnoses", headers=headers_b).json()
        assert len(list_a) == 2
        assert len(list_b) == 1
        assert all(item["user_id"] == str(user_a["_id"]) for item in list_a)
        assert list_b[0]["crop"] == "Chilli"

        mock_analysis = CropHealthAnalysisResponse(
            crop="Tomato",
            language="en",
            trend="improving",
            records_analyzed=2,
            timeline=[
                DiagnosisHistoryEntry(crop="Tomato", visible_symptoms=["Brown spots", "Yellowing"], recorded_at="2026-12-10T10:00:00Z"),
                DiagnosisHistoryEntry(crop="Tomato", visible_symptoms=["Brown spots"], recorded_at="2026-12-18T10:00:00Z"),
            ],
            ai_explanation="Yellowing has resolved.",
            recommended_actions=["Continue monitoring."],
            model_used="openai/gpt-oss-20b",
        )
        with patch("ai_service.modules.crop_health_monitor.CropHealthMonitorService.analyze", return_value=mock_analysis):
            r_analyze = client.post(
                "/history/analyze",
                headers=headers_a,
                json={"crop": "Tomato", "preferred_language": "en"},
            )
        assert r_analyze.status_code == 200
        assert r_analyze.json()["trend"] == "improving"
