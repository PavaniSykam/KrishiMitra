import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app


@pytest.fixture
def client():
    with patch.object(settings, "MONGODB_URI", ""):
        with TestClient(app) as test_client:
            yield test_client


def test_health_check(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_valid_png(client: TestClient):
    response = client.post(
        "/upload",
        files={"file": ("leaf.png", b"\x89PNG\r\n\x1a\nfake-image", "image/png")},
        data={
            "crop_type": "Tomato",
            "growth_stage": "vegetative",
            "symptoms": "yellow spots, curling leaves",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["crop"] == "Tomato"
    assert body["visible_symptoms"] == ["yellow spots", "curling leaves"]
    assert "possible_diseases" in body
    assert "confidence" in body
    assert "image_quality" in body
    assert "advisory_summary" in body
    assert "disclaimer" in body


def test_upload_invalid_extension(client: TestClient):
    response = client.post(
        "/upload",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
        data={"crop_type": "Rice"},
    )
    assert response.status_code == 400


def test_chat_returns_expected_fields(client: TestClient):
    response = client.post(
        "/chat",
        json={
            "question": "How can I prevent early blight in tomatoes?",
            "language": "en",
            "crop": "Tomato",
            "disease_context": "Early Blight",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "answer" in body and body["answer"]
    assert body["language"] == "en"
    assert "sources" in body and isinstance(body["sources"], list)


def test_transcribe_non_empty_audio(client: TestClient):
    response = client.post(
        "/transcribe",
        files={"file": ("sample.wav", b"RIFF0000WAVEfake", "audio/wav")},
        data={"language": "te"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "transcript" in body and body["transcript"]
    assert body["language"] == "te"


def test_transcribe_empty_audio(client: TestClient):
    response = client.post(
        "/transcribe",
        files={"file": ("empty.wav", b"", "audio/wav")},
        data={"language": "en"},
    )
    assert response.status_code == 400


def test_report_returns_pdf(client: TestClient):
    response = client.post(
        "/report",
        json={
            "crop": "Tomato",
            "growth_stage": "Flowering",
            "visible_symptoms": ["Brown spots on lower leaves"],
            "possible_diseases": ["Early Blight"],
            "preventive_advice": ["Ensure good air circulation", "Rotate crops"],
            "sources": ["ICAR Advisory"],
            "language": "en",
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="krishimitra_report.pdf"'
    )
    assert len(response.content) > 0
    assert response.content.startswith(b"%PDF")
