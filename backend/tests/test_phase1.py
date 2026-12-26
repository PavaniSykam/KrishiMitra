import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
for path_str in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if path_str not in sys.path:
        sys.path.insert(0, path_str)

from ai_service.schemas import (
    Citation,
    DiseaseHypothesis,
    MultimodalAnalysisResponse,
    ObservedSymptoms,
    RAGAdvisoryResponse,
    VisionDiagnosisResponse,
    VoiceTranscriptionResponse,
)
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


def test_upload_valid_png(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    sample_vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Dark concentric spots on older leaves"],
        possible_disease="Early blight",
        image_quality="Acceptable",
        alternative_diseases=["Nutrient deficiency"],
        language="en",
    )
    sample_multimodal = MultimodalAnalysisResponse(
        crop="Tomato",
        growth_stage="vegetative",
        language="en",
        image_quality="Acceptable",
        visible_symptoms=ObservedSymptoms(
            from_image=["Dark concentric spots on older leaves"],
            from_farmer=["yellow spots", "curling leaves"],
            combined=["Dark concentric spots on older leaves", "yellow spots", "curling leaves"],
        ),
        inferred_disease="Early blight",
        possible_diseases=[
            DiseaseHypothesis(
                name="Early blight",
                reasoning="Concentric lesions fit early blight.",
                matching_symptoms=["yellow spots"],
            ),
            DiseaseHypothesis(
                name="Late blight",
                reasoning="Could be considered if humidity is high.",
                matching_symptoms=["curling leaves"],
            ),
        ],
        alternative_explanations=["Nitrogen deficiency"],
        growth_stage_notes="Monitor lower leaves closely during vegetative growth.",
        assessment="Preliminary visual match. Possible, not confirmed.",
        expert_consultation_note="Consult your local KVK officer before applying fungicides.",
    )

    captured: dict = {}

    class FakeVisionService:
        def __init__(self, *args, **kwargs):
            pass

        def diagnose(self, image_input, *, preferred_language="en", crop_hint=None):
            captured["image_bytes"] = image_input
            captured["preferred_language"] = preferred_language
            captured["crop_hint"] = crop_hint
            return sample_vision

    class FakeMultimodalService:
        def __init__(self, *args, **kwargs):
            pass

        def analyze(self, request):
            captured["multimodal_request"] = request
            return sample_multimodal

    monkeypatch.setattr(
        "ai_service.modules.vision_diagnosis.VisionDiagnosisService",
        FakeVisionService,
    )
    monkeypatch.setattr(
        "ai_service.modules.multimodal_analysis.MultimodalAnalysisService",
        FakeMultimodalService,
    )

    response = client.post(
        "/upload",
        files={"file": ("leaf.png", b"\x89PNG\r\n\x1a\nfake-image", "image/png")},
        data={
            "crop_type": "Tomato",
            "growth_stage": "vegetative",
            "symptoms": "yellow spots, curling leaves",
            "language": "en",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert captured["crop_hint"] == "tomato"
    assert captured["preferred_language"] == "en"
    assert captured["multimodal_request"].growth_stage == "vegetative"
    assert body["crop"] == "Tomato"
    assert body["visible_symptoms"] == [
        "Dark concentric spots on older leaves",
        "yellow spots",
        "curling leaves",
    ]
    assert body["possible_diseases"] == ["Early blight", "Late blight"]
    assert body["confidence"] == 0.6
    assert body["image_quality"] == "acceptable"
    assert "Growth stage note:" in body["advisory_summary"]
    assert "Alternative possibilities:" in body["advisory_summary"]
    assert "KVK" in body["disclaimer"]


def test_upload_invalid_extension(client: TestClient):
    response = client.post(
        "/upload",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
        data={"crop_type": "Rice"},
    )
    assert response.status_code == 400


def test_chat_returns_expected_fields(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    captured: dict = {}

    sample_advisory = RAGAdvisoryResponse(
        query="How can I prevent early blight in tomatoes?",
        language="en",
        grounded=True,
        explanation="Early blight can be managed using crop rotation and sanitation.",
        preventive_advice=["Rotate crops every season", "Remove infected lower leaves"],
        management_advice=["Avoid overhead watering"],
        citations=[
            Citation(
                source_id="S1",
                source_title="ICAR Tomato IPM Guide",
                source_file="icar_tomato.pdf",
                page_number=4,
                chunk_id="chunk-1",
                score=0.82,
                excerpt="Remove infected foliage and rotate crops.",
            )
        ],
    )

    class FakeRAGAdvisorService:
        def __init__(self, *args, **kwargs):
            pass

        def advise(self, query, *, preferred_language=None, context_hint=None, crop=None):
            captured["query"] = query
            captured["preferred_language"] = preferred_language
            captured["context_hint"] = context_hint
            captured["crop"] = crop
            return sample_advisory

    monkeypatch.setattr(
        "ai_service.modules.rag_pipeline.RAGAdvisorService",
        FakeRAGAdvisorService,
    )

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
    assert captured["preferred_language"] == "en"
    assert captured["crop"] == "tomato"
    assert captured["context_hint"] == "Early Blight"
    assert "Early blight can be managed" in body["answer"]
    assert "Preventive advice:" in body["answer"]
    assert "Management advice:" in body["answer"]
    assert body["language"] == "en"
    assert body["sources"] == ["ICAR Tomato IPM Guide (p. 4)"]


def test_transcribe_non_empty_audio(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    captured: dict = {}

    sample_transcription = VoiceTranscriptionResponse(
        text="టమాటా ఆకులపై పసుపు మచ్చలు ఉన్నాయి",
        language="te",
        detected_language_raw="telugu",
        model_used="whisper-large-v3",
        duration_seconds=3.2,
    )

    class FakeVoiceService:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, audio_input, *, file_name=None, language_hint=None):
            captured["file_name"] = file_name
            captured["language_hint"] = language_hint
            return sample_transcription

    monkeypatch.setattr(
        "ai_service.modules.voice_transcribe.VoiceService",
        FakeVoiceService,
    )

    response = client.post(
        "/transcribe",
        files={"file": ("sample.wav", b"RIFF0000WAVEfake", "audio/wav")},
        data={"language": "te"},
    )
    assert response.status_code == 200
    body = response.json()
    assert captured["file_name"] == "sample.wav"
    assert captured["language_hint"] == "te"
    assert body["transcript"] == "టమాటా ఆకులపై పసుపు మచ్చలు ఉన్నాయి"
    assert body["language"] == "te"


def test_transcribe_invalid_extension(client: TestClient):
    response = client.post(
        "/transcribe",
        files={"file": ("notes.txt", b"not audio", "text/plain")},
        data={"language": "en"},
    )
    assert response.status_code == 400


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


def test_report_telugu_pdf(client: TestClient):
    response = client.post(
        "/report",
        json={
            "crop": "మొక్కజొన్న",
            "growth_stage": "పుష్పించే దశ",
            "visible_symptoms": ["మొక్కజొన్న నల్లని పురుగు కనిపించింది"],
            "possible_diseases": ["వ్యాధి ఏదీ కనిపించలేదు"],
            "preventive_advice": ["ప్రతిరోజూ పొలాన్ని పర్యవేక్షించండి"],
            "sources": ["ICAR Guide"],
            "language": "te",
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 1000


def test_tts_returns_audio_mpeg(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.routers.tts._synthesize_mp3", lambda text, lang: b"ID3fake-mp3-bytes")
    response = client.post("/tts", json={"text": "నమస్కారం రైతు!", "language": "te"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/mpeg")
    assert response.content == b"ID3fake-mp3-bytes"


def test_tts_empty_after_cleanup_returns_400(client: TestClient):
    response = client.post("/tts", json={"text": " *** ", "language": "en"})
    assert response.status_code == 400


def test_upload_crop_mismatch_and_healthy(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    sample_vision = VisionDiagnosisResponse(
        crop="Rice",
        visible_symptoms=[],
        possible_disease="No disease detected",
        image_quality="Acceptable",
        alternative_diseases=[],
        language="en",
    )
    sample_multimodal = MultimodalAnalysisResponse(
        crop="Rice",
        growth_stage="vegetative",
        language="en",
        image_quality="Acceptable",
        visible_symptoms=ObservedSymptoms(),
        inferred_disease="No disease detected",
        possible_diseases=[],
        alternative_explanations=[],
        assessment="The crop looks healthy. Possible, not confirmed.",
        expert_consultation_note="Continue routine monitoring.",
    )

    class FakeVisionService:
        def __init__(self, *args, **kwargs):
            pass

        def diagnose(self, image_input, *, preferred_language="en", crop_hint=None):
            return sample_vision

    class FakeMultimodalService:
        def __init__(self, *args, **kwargs):
            pass

        def analyze(self, request):
            return sample_multimodal

    monkeypatch.setattr(
        "ai_service.modules.vision_diagnosis.VisionDiagnosisService",
        FakeVisionService,
    )
    monkeypatch.setattr(
        "ai_service.modules.multimodal_analysis.MultimodalAnalysisService",
        FakeMultimodalService,
    )

    response = client.post(
        "/upload",
        files={"file": ("rice.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        data={"crop_type": "Tomato", "language": "en"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["possible_diseases"] == ["No disease detected"]
    assert body["confidence"] == 0.0
    assert "Crop Mismatch Warning" in body["advisory_summary"]
    assert "Tomato" in body["advisory_summary"]
    assert "Rice" in body["advisory_summary"]
