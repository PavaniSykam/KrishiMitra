import sys
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

import jwt
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app


class InsertResult:
    def __init__(self, inserted_id: ObjectId):
        self.inserted_id = inserted_id


class FakeUsersCollection:
    """Minimal async in-memory users collection for isolated unit tests."""

    def __init__(self):
        self.docs: list[dict[str, Any]] = []

    def _matches(self, doc: dict[str, Any], query: dict[str, Any]) -> bool:
        for key, value in query.items():
            if isinstance(value, dict) and "$ne" in value:
                if doc.get(key) == value["$ne"]:
                    return False
            elif doc.get(key) != value:
                return False
        return True

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        for doc in self.docs:
            if self._matches(doc, query):
                return deepcopy(doc)
        return None

    async def insert_one(self, doc: dict[str, Any]) -> InsertResult:
        if any(d.get("identifier") == doc.get("identifier") for d in self.docs):
            raise DuplicateKeyError("Duplicate identifier")
        new_doc = deepcopy(doc)
        new_doc["_id"] = ObjectId()
        self.docs.append(new_doc)
        return InsertResult(new_doc["_id"])

    async def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> None:
        for doc in self.docs:
            if self._matches(doc, query):
                set_fields = update.get("$set", {})
                if "identifier" in set_fields:
                    new_id = set_fields["identifier"]
                    if any(
                        other is not doc and other.get("identifier") == new_id
                        for other in self.docs
                    ):
                        raise DuplicateKeyError("Duplicate identifier")
                for k, v in set_fields.items():
                    doc[k] = deepcopy(v)
                for k in update.get("$unset", {}):
                    doc.pop(k, None)
                return

    async def delete_one(self, query: dict[str, Any]) -> None:
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, query):
                self.docs.pop(idx)
                return


class FakeDatabase:
    def __init__(self):
        self.users = FakeUsersCollection()

    def __getitem__(self, name: str) -> FakeUsersCollection:
        assert name == "users"
        return self.users


@pytest.fixture
def auth_env():
    fake_db = FakeDatabase()
    with (
        patch.object(settings, "MONGODB_URI", ""),
        patch.object(settings, "JWT_SECRET", "unit-test-secret-key-not-for-prod-123456"),
        patch.object(settings, "JWT_ALGORITHM", "HS256"),
        patch.object(settings, "JWT_EXPIRE_MINUTES", 60),
        patch.object(settings, "APP_ENV", "development"),
        patch("app.services.auth.security.get_database", return_value=fake_db),
    ):
        with TestClient(app) as client:
            yield client, fake_db


def _register(
    client: TestClient,
    full_name: str = "Ramesh Kumar",
    identifier: str = "Ramesh@Example.com",
    password: str = "secret123",
    preferred_language: str = "te",
):
    return client.post(
        "/auth/register",
        json={
            "full_name": full_name,
            "identifier": identifier,
            "password": password,
            "preferred_language": preferred_language,
        },
    )


def test_register_login_and_me(auth_env):
    client, fake_db = auth_env

    reg = _register(client)
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["token_type"] == "bearer"
    assert reg_body["access_token"]
    user = reg_body["user"]
    assert user["full_name"] == "Ramesh Kumar"
    assert user["identifier"] == "ramesh@example.com"
    assert user["preferred_language"] == "te"
    assert user["district"] is None
    assert user["primary_crops"] == []
    assert "created_at" in user
    assert "password_hash" not in user

    # Stored password must be bcrypt-hashed, never plaintext
    assert fake_db.users.docs[0]["password_hash"].startswith("$2")
    assert fake_db.users.docs[0]["password_hash"] != "secret123"

    # Duplicate register returns 409
    dup = _register(client, identifier="ramesh@example.com")
    assert dup.status_code == 409
    assert "detail" in dup.json()

    # Login with valid credentials
    login_ok = client.post(
        "/auth/login",
        json={"identifier": "RAMESH@example.com", "password": "secret123"},
    )
    assert login_ok.status_code == 200
    token = login_ok.json()["access_token"]

    # Login with wrong password returns 401
    login_bad = client.post(
        "/auth/login",
        json={"identifier": "ramesh@example.com", "password": "wrongpassword"},
    )
    assert login_bad.status_code == 401
    assert "detail" in login_bad.json()

    # Protected GET /auth/me
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]
    assert "password_hash" not in me.json()

    # Missing/invalid token returns 401
    assert client.get("/auth/me").status_code == 401
    assert (
        client.get("/auth/me", headers={"Authorization": "Bearer bad.token.here"}).status_code
        == 401
    )


def test_expired_token_returns_401(auth_env):
    client, _ = auth_env
    reg = _register(client)
    user_id = reg.json()["user"]["id"]
    expired_token = jwt.encode(
        {
            "sub": user_id,
            "identifier": "ramesh@example.com",
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert res.status_code == 401
    assert "expired" in res.json()["detail"].lower()


def test_update_profile_and_conflict(auth_env):
    client, _ = auth_env
    r1 = _register(client, identifier="farmer1@example.com")
    _register(client, full_name="Sita", identifier="farmer2@example.com")
    headers = {"Authorization": f"Bearer {r1.json()['access_token']}"}

    # Empty PATCH returns 400
    assert client.patch("/auth/me", json={}, headers=headers).status_code == 400

    # Partial update works
    patched = client.patch(
        "/auth/me",
        json={
            "district": "Guntur",
            "primary_crops": ["Rice", " Tomato ", ""],
            "preferred_language": "en",
        },
        headers=headers,
    )
    assert patched.status_code == 200
    body = patched.json()
    assert body["district"] == "Guntur"
    assert body["primary_crops"] == ["Rice", "Tomato"]
    assert body["preferred_language"] == "en"
    assert body["full_name"] == "Ramesh Kumar"

    # Updating identifier to one already owned returns 409
    conflict = client.patch(
        "/auth/me",
        json={"identifier": "farmer2@example.com"},
        headers=headers,
    )
    assert conflict.status_code == 409
    assert "detail" in conflict.json()


def test_change_password(auth_env):
    client, _ = auth_env
    reg = _register(client, identifier="+919876543210", password="oldpassword")
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    bad = client.post(
        "/auth/change-password",
        json={"current_password": "wrong", "new_password": "newpassword123"},
        headers=headers,
    )
    assert bad.status_code == 400

    ok = client.post(
        "/auth/change-password",
        json={"current_password": "oldpassword", "new_password": "newpassword123"},
        headers=headers,
    )
    assert ok.status_code == 200
    assert ok.json()["message"] == "Password changed successfully"

    assert (
        client.post(
            "/auth/login",
            json={"identifier": "+919876543210", "password": "oldpassword"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/auth/login",
            json={"identifier": "+919876543210", "password": "newpassword123"},
        ).status_code
        == 200
    )


def test_forgot_and_reset_password_flow(auth_env):
    client, fake_db = auth_env
    _register(client, identifier="reset@example.com", password="initialpass")

    # Unknown user returns 404
    assert (
        client.post("/auth/forgot-password", json={"identifier": "missing@example.com"}).status_code
        == 404
    )

    # Dev mode returns dev_reset_code
    forgot = client.post("/auth/forgot-password", json={"identifier": "reset@example.com"})
    assert forgot.status_code == 200
    code = forgot.json()["dev_reset_code"]
    assert len(code) == 6 and code.isdigit()

    # Invalid code returns 400
    wrong = client.post(
        "/auth/reset-password",
        json={
            "identifier": "reset@example.com",
            "reset_code": "000000" if code != "000000" else "111111",
            "new_password": "resetpassword123",
        },
    )
    assert wrong.status_code == 400

    # Valid code resets password and clears stored reset code
    reset_ok = client.post(
        "/auth/reset-password",
        json={
            "identifier": "reset@example.com",
            "reset_code": code,
            "new_password": "resetpassword123",
        },
    )
    assert reset_ok.status_code == 200
    assert reset_ok.json()["message"] == "Password reset successfully"
    assert "reset_code_hash" not in fake_db.users.docs[0]

    # Reusing the cleared code fails
    reuse = client.post(
        "/auth/reset-password",
        json={
            "identifier": "reset@example.com",
            "reset_code": code,
            "new_password": "anotherpassword",
        },
    )
    assert reuse.status_code == 400

    # New password works for login
    assert (
        client.post(
            "/auth/login",
            json={"identifier": "reset@example.com", "password": "resetpassword123"},
        ).status_code
        == 200
    )

    # Production mode hides dev_reset_code
    with patch.object(settings, "APP_ENV", "production"):
        prod_forgot = client.post(
            "/auth/forgot-password",
            json={"identifier": "reset@example.com"},
        )
        assert prod_forgot.status_code == 200
        assert "dev_reset_code" not in prod_forgot.json()

    # Expired code returns 400
    fake_db.users.docs[0]["reset_code_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    ).isoformat()
    expired = client.post(
        "/auth/reset-password",
        json={
            "identifier": "reset@example.com",
            "reset_code": "123456",
            "new_password": "expiredpassword",
        },
    )
    assert expired.status_code == 400
    assert "expired" in expired.json()["detail"].lower()


def test_delete_account(auth_env):
    client, _ = auth_env
    reg = _register(client, identifier="delete@example.com", password="deletepass")
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    deleted = client.delete("/auth/me", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["message"] == "Account deleted successfully"

    assert client.get("/auth/me", headers=headers).status_code == 401
    assert (
        client.post(
            "/auth/login",
            json={"identifier": "delete@example.com", "password": "deletepass"},
        ).status_code
        == 401
    )


def test_database_unavailable_returns_503():
    with (
        patch.object(settings, "MONGODB_URI", ""),
        patch("app.services.auth.security.get_database", return_value=None),
    ):
        with TestClient(app) as client:
            res = client.post(
                "/auth/login",
                json={"identifier": "any@example.com", "password": "secret"},
            )
            assert res.status_code == 503
            assert "detail" in res.json()
