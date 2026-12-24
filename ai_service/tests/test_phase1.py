"""Comprehensive Phase 1 pytest suite for KrishiMitra AI & RAG services.

Covers:
- Config, Langfuse safe fallback (client + decorator), and bilingual language helpers
- Image validation & quality screening (sharp, blurry, dark, tiny, corrupted)
- Module 1: Crop image diagnosis (Tomato, Chilli, Cotton, poor-quality short-circuit, vision-flagged poor quality, disclaimer enforcement, Groq access check)
- Module 2: Multimodal analysis (strict separation of `visible_symptoms` vs `inferred_disease`, growth-stage integration, Telugu/English, poor-image fallback)
- Module 3: RAG pipeline (PDF extraction, overlapping chunking, TF-IDF + FAISS persistence roundtrip, English & Telugu retrieval accuracy, citation verification, out-of-scope anti-hallucination fallback)
- Module 4: Voice transcription (Groq Whisper Telugu/English, RAG handoff, audio validation)
- Module 8: Structured report payload (strict separation, Telugu JSON roundtrip, citations)
- Optional FastAPI APIRouter contract for Member 3 integration
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image, ImageDraw

from ai_service.config import Settings
from ai_service.groq_client import GroqClientWrapper
from ai_service.image_utils import encode_image_to_data_url, validate_image_quality
from ai_service.language import (
    coordinate_language,
    detect_crop,
    detect_language,
    expand_bilingual_query,
    normalize_crop,
    normalize_language,
)
from ai_service.modules.multimodal_analysis import MultimodalAnalysisService
from ai_service.modules.rag_pipeline import (
    RAGAdvisorService,
    RagIndex,
    chunk_text,
    extract_pages_from_directory,
    verify_citations,
)
from ai_service.modules.report_payload import ReportService
from ai_service.modules.vision_diagnosis import VisionDiagnosisService
from ai_service.modules.voice_transcribe import AudioValidationError, VoiceService
from ai_service.observability import ObservabilityClient, observe_operation
from ai_service.schemas import (
    Citation,
    DiseaseHypothesis,
    MultimodalAnalysisRequest,
    MultimodalAnalysisResponse,
    ObservedSymptoms,
    RAGAdvisoryResponse,
    VisionDiagnosisResponse,
)

SCRIPTS_DIR = Path(__file__).resolve().parent.parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
from generate_sample_pdfs import generate_sample_pdfs  # noqa: E402


# ---------------------------------------------------------------------------
# Fakes & Fixtures
# ---------------------------------------------------------------------------


class _FakeModelObj:
    def __init__(self, model_id: str) -> None:
        self.id = model_id


class _FakeModelsResource:
    def __init__(self, ids: list[str]) -> None:
        self._ids = ids

    def list(self):
        class _Resp:
            def __init__(self, data):
                self.data = data

        return _Resp([_FakeModelObj(i) for i in self._ids])


class _FakeSDK:
    def __init__(self, ids: list[str]) -> None:
        self.models = _FakeModelsResource(ids)


class FakeGroqClient:
    """Deterministic fake GroqClientWrapper for offline Phase 1 tests."""

    def __init__(
        self,
        *,
        chat_responses: list[str] | None = None,
        whisper_response: dict[str, Any] | None = None,
        models: list[str] | None = None,
    ) -> None:
        self._chat_responses = list(chat_responses or [])
        self._whisper_response = whisper_response or {
            "text": "What causes brown spots on tomato leaves?",
            "language": "english",
            "duration": 3.2,
        }
        self._models = models or [
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-20b",
            "whisper-large-v3",
        ]
        self.chat_calls: list[dict[str, Any]] = []
        self.whisper_calls: list[dict[str, Any]] = []
        self.settings = Settings(groq_api_key="test-key")

    def list_models(self) -> list[str]:
        return sorted(self._models)

    def verify_access(self):
        return GroqClientWrapper(
            settings=self.settings,
            client=_FakeSDK(self._models),
        ).verify_access()

    def chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        json_mode: bool = True,
    ) -> str:
        self.chat_calls.append(
            {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "json_mode": json_mode,
            }
        )
        if not self._chat_responses:
            return json.dumps({})
        return self._chat_responses.pop(0)

    def transcribe_audio(
        self,
        *,
        file_name: str,
        audio_bytes: bytes,
        model: str | None = None,
        language: str | None = None,
        prompt: str | None = None,
    ) -> dict[str, Any]:
        self.whisper_calls.append(
            {
                "file_name": file_name,
                "size": len(audio_bytes),
                "model": model,
                "language": language,
                "prompt": prompt,
            }
        )
        return dict(self._whisper_response)


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        groq_api_key="test-key",
        langfuse_public_key=None,
        langfuse_secret_key=None,
    )


@pytest.fixture
def noop_obs(test_settings: Settings) -> ObservabilityClient:
    return ObservabilityClient(test_settings)


@pytest.fixture
def sharp_leaf_image_bytes() -> bytes:
    img = Image.new("RGB", (512, 512), color=(45, 95, 40))
    draw = ImageDraw.Draw(img)
    draw.ellipse((80, 60, 430, 450), fill=(62, 138, 52), outline=(25, 60, 20), width=5)
    draw.line((255, 70, 255, 440), fill=(180, 210, 120), width=4)
    for y in range(130, 390, 55):
        draw.line((255, y, 145, y - 35), fill=(160, 195, 110), width=3)
        draw.line((255, y, 365, y - 35), fill=(160, 195, 110), width=3)
    for cx, cy in ((190, 210), (310, 290), (235, 345)):
        draw.ellipse((cx - 28, cy - 28, cx + 28, cy + 28), fill=(195, 185, 55))
        draw.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(110, 62, 28))
        draw.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(60, 32, 12))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


@pytest.fixture
def blurry_image_bytes() -> bytes:
    arr = np.linspace(80, 120, 400, dtype=np.uint8)
    grid = np.tile(arr, (400, 1))
    rgb = np.stack([grid, grid, grid], axis=-1)
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def dark_image_bytes() -> bytes:
    arr = np.full((400, 400, 3), 10, dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def built_sample_rag(tmp_path: Path):
    kb_dir = tmp_path / "knowledge_base" / "agriculture"
    index_dir = tmp_path / "index_store"
    generate_sample_pdfs(kb_dir)
    rag_index = RagIndex.build_from_directory(
        kb_dir,
        knowledge_base="agriculture",
        chunk_size=700,
        chunk_overlap=100,
    )
    rag_index.save(index_dir)
    loaded = RagIndex.load(index_dir)
    return loaded, index_dir


# ---------------------------------------------------------------------------
# Observability & Language Tests
# ---------------------------------------------------------------------------


def test_langfuse_noop_and_decorator(noop_obs: ObservabilityClient):
    assert noop_obs.enabled is False
    with noop_obs.trace("noop_test") as ctx:
        ctx["output"] = {"ok": True}
    noop_obs.flush()

    @observe_operation("decorated_noop_test")
    def _sample(x: int) -> int:
        return x * 2

    assert _sample(21) == 42


def test_normalize_detect_coordinate_language():
    assert normalize_language("English") == "en"
    assert normalize_language("Telugu") == "te"
    assert normalize_language("తెలుగు") == "te"
    assert normalize_language(None, default="en") == "en"

    assert detect_language("My tomato leaves have brown spots") == "en"
    assert detect_language("టమాటా ఆకులపై గోధుమ రంగు మచ్చలు ఉన్నాయి") == "te"
    assert detect_language("tomato ఆకు మచ్చ నివారణ") == "te"
    assert detect_language("", fallback="te") == "te"

    assert coordinate_language("Telugu", "en", "tomato leaf spot") == "te"
    assert coordinate_language("en", "te", "టమాటా") == "en"
    assert coordinate_language("auto", "telugu", "tomato") == "te"
    assert coordinate_language(None, None, "మిర్చి ఆకు ముడత") == "te"


def test_expand_bilingual_query_bridges_telugu_to_english():
    expanded = expand_bilingual_query("టమాటా ఆకులపై గోధుమ రంగు మచ్చలు నివారణ")
    assert "tomato" in expanded
    assert "brown spots" in expanded
    assert "prevention" in expanded
    assert expand_bilingual_query("early blight tomato") == "early blight tomato"


# ---------------------------------------------------------------------------
# Image Validation Tests
# ---------------------------------------------------------------------------


def test_image_quality_checks(sharp_leaf_image_bytes, blurry_image_bytes, dark_image_bytes):
    sharp_report, sharp_img = validate_image_quality(sharp_leaf_image_bytes)
    assert sharp_img is not None
    assert sharp_report.is_acceptable is True
    assert sharp_report.image_quality == "Acceptable"
    assert sharp_report.issues == []
    assert sharp_report.retake_prompt is None
    assert encode_image_to_data_url(sharp_img, max_dim=256).startswith("data:image/jpeg;base64,")

    blurry_report, _ = validate_image_quality(blurry_image_bytes, language="en")
    assert blurry_report.is_acceptable is False
    assert blurry_report.image_quality == "Poor"
    assert blurry_report.retake_prompt is not None

    dark_report, _ = validate_image_quality(dark_image_bytes, language="te")
    assert dark_report.is_acceptable is False
    assert any("dark" in i.lower() for i in dark_report.issues)
    assert dark_report.retake_prompt is not None and "ఫోటో" in dark_report.retake_prompt

    tiny_buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(50, 120, 50)).save(tiny_buf, format="PNG")
    tiny_report, _ = validate_image_quality(tiny_buf.getvalue())
    assert tiny_report.is_acceptable is False
    assert any("resolution" in i.lower() for i in tiny_report.issues)

    bad_report, bad_img = validate_image_quality(b"not-an-image")
    assert bad_img is None
    assert bad_report.is_acceptable is False
    assert bad_report.image_quality == "Poor"


def test_exif_rotated_jpeg_preserves_format():
    img = Image.new("RGB", (400, 300), color=(45, 95, 40))
    draw = ImageDraw.Draw(img)
    draw.ellipse((60, 40, 340, 260), fill=(62, 138, 52), outline=(25, 60, 20), width=5)
    for cx, cy in ((140, 120), (250, 175)):
        draw.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=(195, 185, 55))
        draw.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(90, 45, 20))

    exif = img.getexif()
    exif[274] = 6  # Orientation: Rotate 90 CW (forces ImageOps.exif_transpose copy)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92, exif=exif)

    report, loaded = validate_image_quality(buf.getvalue())
    assert loaded is not None
    assert loaded.format == "JPEG"
    assert report.format == "JPEG"
    assert report.width == 300 and report.height == 400
    assert report.is_acceptable is True
    assert report.image_quality == "Acceptable"


def test_invalid_image_error_messages_hide_internals(monkeypatch):
    from ai_service import image_utils

    # 1. UnidentifiedImageError (real corrupted bytes)
    unid_report, unid_img = validate_image_quality(b"not-an-image")
    assert unid_img is None
    assert unid_report.is_acceptable is False
    assert unid_report.image_quality == "Poor"
    assert unid_report.issues == [
        "Invalid or corrupted image file. Please upload a valid JPEG, PNG, or WebP image."
    ]
    assert "BytesIO" not in unid_report.issues[0]
    assert "0x" not in unid_report.issues[0]

    # 2. OSError during image open/decode
    def _raise_oserror(_stream):
        raise OSError("truncated <_io.BytesIO object at 0x0000DEAD>")

    monkeypatch.setattr(image_utils.Image, "open", _raise_oserror)
    os_report, os_img = validate_image_quality(b"fake-bytes")
    assert os_img is None
    assert os_report.issues == [
        "Invalid or corrupted image file. Unable to decode image data."
    ]
    assert "BytesIO" not in os_report.issues[0]
    assert "0x0000DEAD" not in os_report.issues[0]

    # 3. ValueError during image open/decode
    def _raise_value_error(_stream):
        raise ValueError("bad decode buffer at 0x0000BEEF")

    monkeypatch.setattr(image_utils.Image, "open", _raise_value_error)
    val_report, val_img = validate_image_quality(b"fake-bytes")
    assert val_img is None
    assert val_report.issues == [
        "Invalid or corrupted image file. Unable to decode image data."
    ]
    assert "0x0000BEEF" not in val_report.issues[0]


# ---------------------------------------------------------------------------
# Module 1: Vision Diagnosis Tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "crop,symptoms,disease",
    [
        ("Tomato", ["Brown spots with concentric rings", "Yellow discoloration"], "Early blight"),
        ("Chilli", ["Upward leaf curling", "Crinkled young leaves"], "Leaf curl complex"),
        ("Cotton", ["Angular brown lesions", "Leaf yellowing"], "Bacterial blight"),
    ],
)
def test_module1_diagnose_tomato_chilli_cotton(
    sharp_leaf_image_bytes,
    test_settings,
    noop_obs,
    crop,
    symptoms,
    disease,
):
    fake_groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "crop": crop,
                    "image_quality": "Acceptable",
                    "visible_symptoms": symptoms,
                    "possible_disease": disease,
                    "alternative_diseases": ["Nutrient deficiency"],
                    "assessment": "Looks consistent with visual symptoms.",
                    "retake_prompt": None,
                }
            )
        ]
    )
    service = VisionDiagnosisService(
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    result = service.diagnose(sharp_leaf_image_bytes, crop_hint=crop)

    assert result.crop == crop
    assert result.visible_symptoms == symptoms
    assert result.possible_disease == disease
    assert result.image_quality == "Acceptable"
    assert "Possible, not confirmed." in result.assessment
    assert "Not a calibrated medical-style probability" in result.assessment
    assert result.model_used == test_settings.groq_vision_model
    assert len(fake_groq.chat_calls) == 1


def test_module1_poor_image_handling_and_model_access(
    blurry_image_bytes,
    sharp_leaf_image_bytes,
    test_settings,
    noop_obs,
):
    fake_groq = FakeGroqClient()
    service = VisionDiagnosisService(
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    info = service.verify_vision_access()
    assert info["api_accessible"] is True
    assert info["vision_model_available"] is True
    assert "qwen/qwen3.8-27b" in info["available_vision_candidates"]

    poor_result = service.diagnose(blurry_image_bytes, preferred_language="en")
    assert poor_result.image_quality == "Poor"
    assert poor_result.possible_disease == "Unable to assess"
    assert poor_result.retake_prompt is not None
    assert fake_groq.chat_calls == []

    fake_groq_flagging = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "crop": "Unknown",
                    "image_quality": "Poor",
                    "visible_symptoms": [],
                    "possible_disease": "Unable to assess",
                    "alternative_diseases": [],
                    "assessment": "Subject is obscured.",
                    "retake_prompt": None,
                }
            )
        ]
    )
    service2 = VisionDiagnosisService(
        settings=test_settings,
        groq_client=fake_groq_flagging,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    flagged = service2.diagnose(sharp_leaf_image_bytes, preferred_language="te")
    assert flagged.image_quality == "Poor"
    assert flagged.retake_prompt is not None and "ఫోటో" in flagged.retake_prompt


# ---------------------------------------------------------------------------
# Module 2: Multimodal Analysis Tests
# ---------------------------------------------------------------------------


def test_module2_strict_separation_and_growth_stage(test_settings, noop_obs):
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Brown spots", "Yellow discoloration"],
        possible_disease="Early blight",
        image_quality="Acceptable",
    )
    fake_groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "inferred_disease": "Early blight (Alternaria solani)",
                    "possible_diseases": [
                        {
                            "name": "Early blight",
                            "reasoning": "Concentric brown spots on lower leaves during flowering match early blight patterns.",
                            "matching_symptoms": ["Brown spots", "Yellow discoloration"],
                        }
                    ],
                    "alternative_explanations": [
                        "Septoria leaf spot",
                        "Nitrogen deficiency causing yellowing of lower leaves",
                    ],
                    "growth_stage_notes": "During flowering, maintain airflow and protect foliage.",
                    "assessment": "Consistent with early blight symptoms.",
                    "expert_consultation_note": "Consult local KVK before spraying.",
                    "visible_symptoms": ["Early blight"],  # Attempted contamination — MUST be ignored
                }
            )
        ]
    )

    service = MultimodalAnalysisService(
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    result = service.analyze(
        MultimodalAnalysisRequest(
            vision_output=vision,
            farmer_symptoms="lower leaves dropping, noticed after rain",
            crop_type="Tomato",
            growth_stage="Flowering",
            preferred_language="English",
        )
    )

    assert result.crop == "Tomato"
    assert result.growth_stage == "Flowering"
    assert result.inferred_disease == "Early blight"
    assert "Alternaria solani" not in result.inferred_disease
    assert "Brown spots" in result.visible_symptoms.from_image
    assert "lower leaves dropping" in result.visible_symptoms.from_farmer
    assert "Early blight" not in result.visible_symptoms.combined
    assert len(result.alternative_explanations) == 2
    assert "flowering" in result.growth_stage_notes.lower()
    assert "Possible, not confirmed." in result.assessment
    assert fake_groq.chat_calls[0]["model"] == "openai/gpt-oss-20b"


def test_module2_telugu_poor_image_fallback(test_settings, noop_obs):
    poor_vision = VisionDiagnosisResponse(
        crop="Chilli",
        visible_symptoms=[],
        possible_disease="Unable to assess",
        image_quality="Poor",
    )
    fake_groq = FakeGroqClient()
    service = MultimodalAnalysisService(
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    result = service.analyze(
        MultimodalAnalysisRequest(
            vision_output=poor_vision,
            farmer_symptoms="",
            growth_stage="Flowering",
            preferred_language="Telugu",
        )
    )
    assert result.language == "te"
    assert result.inferred_disease == "Insufficient information"
    assert result.visible_symptoms.combined == []
    assert "Possible, not confirmed." in result.assessment
    assert fake_groq.chat_calls == []


def test_module2_strips_unsupported_scientific_binomials(test_settings, noop_obs):
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Yellow patches on upper leaf surface", "Olive fuzzy growth underneath"],
        possible_disease="Tomato Leaf Mold",
        image_quality="Acceptable",
    )
    fake_groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "inferred_disease": "Tomato Leaf Mold (Botrytis cinerea)",
                    "possible_diseases": [
                        {
                            "name": "Tomato Leaf Mold (Botrytis cinerea)",
                            "reasoning": "Yellow patches (chlorosis) resemble Tomato Leaf Mold (Botrytis cinerea) in humid weather.",
                            "matching_symptoms": ["Yellow patches on upper leaf surface"],
                        }
                    ],
                    "alternative_explanations": [
                        "Gray mold (Botrytis cinerea) in cool damp foliage",
                        "Leaf yellowing from stress (water stress)",
                    ],
                    "growth_stage_notes": "During flowering, high humidity increases risk.",
                    "assessment": "Possible Tomato Leaf Mold (Botrytis cinerea).",
                    "expert_consultation_note": "Consult local KVK for lab confirmation.",
                }
            )
        ]
    )

    service = MultimodalAnalysisService(
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    result = service.analyze(
        MultimodalAnalysisRequest(
            vision_output=vision,
            farmer_symptoms="humid greenhouse conditions",
            crop_type="Tomato",
            growth_stage="Flowering",
            preferred_language="English",
        )
    )

    assert result.inferred_disease == "Tomato Leaf Mold"
    assert result.possible_diseases[0].name == "Tomato Leaf Mold"
    assert "Botrytis cinerea" not in result.model_dump_json()
    # Must NOT invent replacement scientific names
    assert "Passalora fulva" not in result.model_dump_json()
    # Preserves useful non-scientific parenthetical context and common names
    assert "(chlorosis)" in result.possible_diseases[0].reasoning
    assert result.alternative_explanations[0] == "Gray mold in cool damp foliage"
    assert "(water stress)" in result.alternative_explanations[1]
    assert "Possible, not confirmed." in result.assessment
    assert "Tomato Leaf Mold" not in result.visible_symptoms.combined


# ---------------------------------------------------------------------------
# Module 3: RAG Pipeline Tests
# ---------------------------------------------------------------------------


def test_module3_chunk_text_and_index_roundtrip(built_sample_rag, tmp_path: Path):
    paragraph = (
        "Early blight of tomato causes dark brown spots with concentric rings on lower leaves. "
        "It spreads quickly during humid weather and flowering stage. "
        "Crop rotation and removal of infected leaves help limit disease spread."
    )
    chunks = chunk_text(f"{paragraph}\n\n{paragraph}\n\n{paragraph}", chunk_size=260, chunk_overlap=50)
    assert len(chunks) >= 3
    assert all(len(c) <= 320 for c in chunks)

    rag_index, index_dir = built_sample_rag
    assert rag_index.is_built
    assert (index_dir / "faiss.index").exists()
    assert (index_dir / "vectorizer.joblib").exists()
    assert (index_dir / "chunks.json").exists()
    assert (index_dir / "manifest.json").exists()
    assert len(rag_index.manifest["source_files"]) == 3
    assert rag_index.manifest["knowledge_base"] == "agriculture"

    with pytest.raises(FileNotFoundError):
        extract_pages_from_directory(tmp_path / "does_not_exist")


@pytest.mark.parametrize(
    "query,expected_file",
    [
        ("How to prevent early blight brown spots on tomato leaves?", "sample_tomato_disease_guide.pdf"),
        ("chilli upward leaf curl thrips sticky traps", "sample_chilli_disease_guide.pdf"),
        ("cotton pink bollworm pheromone traps flowering", "sample_cotton_disease_guide.pdf"),
        ("టమాటా ఆకులపై గోధుమ రంగు మచ్చలు నివారణ", "sample_tomato_disease_guide.pdf"),
        ("మిర్చి ఆకు ముడత తామర పురుగులు", "sample_chilli_disease_guide.pdf"),
        ("పత్తి గులాబీ రంగు పురుగు పూత దశ", "sample_cotton_disease_guide.pdf"),
    ],
)
def test_module3_retrieval_accuracy_english_and_telugu(built_sample_rag, query, expected_file):
    rag_index, _ = built_sample_rag
    results = rag_index.search(query, top_k=3, min_score=0.05)
    assert len(results) >= 1
    assert results[0].chunk.source_file == expected_file
    assert results[0].source_id == "S1"


def test_module3_citation_verification_and_no_hallucination(
    built_sample_rag, test_settings, noop_obs
):
    rag_index, _ = built_sample_rag
    retrieved = rag_index.search("tomato", top_k=2)
    assert [c.source_id for c in verify_citations(["[S1]", "S2", "S1", "S5"], retrieved)] == ["S1", "S2"]

    fake_groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Early blight starts as dark brown spots on older lower leaves.",
                    "preventive_advice": ["Practice crop rotation with non-solanaceous crops."],
                    "management_advice": ["Remove severely affected lower leaves."],
                    "cited_source_ids": ["S1", "S99", "FAKE"],
                    "expert_consultation_needed": True,
                    "expert_consultation_note": "Consult your nearest KVK before fungicide use.",
                }
            )
        ]
    )
    advisor = RAGAdvisorService(
        index=rag_index,
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    grounded_resp = advisor.advise("What is early blight on tomato and how to prevent it?", preferred_language="en")
    assert grounded_resp.grounded is True
    assert [c.source_id for c in grounded_resp.citations] == ["S1"]
    assert grounded_resp.citations[0].source_file == "sample_tomato_disease_guide.pdf"

    # Out-of-scope query must refuse to invent treatments and skip LLM
    ungrounded_fake = FakeGroqClient()
    advisor2 = RAGAdvisorService(
        index=rag_index,
        settings=test_settings,
        groq_client=ungrounded_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    oos_resp = advisor2.advise("quantum computing cryptocurrency stock market forecast", min_score=0.15)
    assert oos_resp.grounded is False
    assert oos_resp.citations == []
    assert oos_resp.management_advice == []
    assert oos_resp.expert_consultation_needed is True
    assert ungrounded_fake.chat_calls == []


def test_detect_and_normalize_crop_en_and_te():
    assert normalize_crop("Tomato") == "tomato"
    assert normalize_crop("CHILLI") == "chilli"
    assert normalize_crop("capsicum") == "chilli"
    assert normalize_crop("మిర్చి") == "chilli"
    assert normalize_crop("టమాటా") == "tomato"
    assert normalize_crop("పత్తి") == "cotton"
    assert normalize_crop("wheat") is None

    assert detect_crop("Early blight on tomato leaves") == "tomato"
    assert detect_crop("టమాటా ఆకులపై గోధుమ రంగు మచ్చలు") == "tomato"
    assert detect_crop("మిర్చి ఆకు ముడత నియంత్రణ ఎలా?") == "chilli"
    assert detect_crop("cotton pink bollworm pheromone traps") == "cotton"
    assert detect_crop("పత్తి గులాబీ రంగు పురుగు") == "cotton"
    # Multi-crop comparison must return None rather than over-filtering
    assert detect_crop("Compare tomato and chilli leaf curl") is None
    assert detect_crop("soil drainage and field sanitation") is None


def test_module3_crop_subfolder_metadata_and_filtered_retrieval(tmp_path: Path):
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import Paragraph, SimpleDocTemplate
    from reportlab.lib.styles import getSampleStyleSheet

    def _make_pdf(path: Path, title: str, body: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(str(path), pagesize=A4, title=title)
        doc.build([Paragraph(body, getSampleStyleSheet()["BodyText"])])

    kb_dir = tmp_path / "knowledge_base" / "agriculture"
    _make_pdf(
        kb_dir / "tomato" / "tomato_guide.pdf",
        "Tomato Disease Guide",
        "Tomato Yellow Leaf Curl Virus and management control treatment for curling leaves and whiteflies. Early blight causes brown spots.",
    )
    _make_pdf(
        kb_dir / "chilli" / "chilli_guide.pdf",
        "Chilli Protection Guide",
        "Chilli leaf curl complex caused by thrips and mites. Use insect-proof nets and blue sticky traps for management.",
    )
    _make_pdf(
        kb_dir / "cotton" / "cotton_guide.pdf",
        "Cotton Protection Guide",
        "Cotton pink bollworm management during flowering using pheromone traps.",
    )
    _make_pdf(
        kb_dir / "general_sanitation.pdf",
        "General Field Sanitation Guide",
        "Good soil drainage, field sanitation, and removal of crop debris reduce fungal and pest pressure across crops.",
    )

    pages = extract_pages_from_directory(kb_dir)
    crop_by_file = {p.source_file: p.metadata["crop"] for p in pages}
    assert crop_by_file == {
        "tomato_guide.pdf": "tomato",
        "chilli_guide.pdf": "chilli",
        "cotton_guide.pdf": "cotton",
        "general_sanitation.pdf": "general",
    }

    idx = RagIndex.build_from_directory(kb_dir, knowledge_base="agriculture")

    # 1. Telugu Chilli query without explicit crop parameter auto-detects 'chilli' and blocks Tomato bleed
    chilli_hits = idx.search("మిర్చి ఆకు ముడత నియంత్రణ ఎలా?", top_k=3, min_score=0.01)
    assert chilli_hits
    assert chilli_hits[0].chunk.source_file == "chilli_guide.pdf"
    assert all(h.chunk.metadata.get("crop") in {"chilli", "general"} for h in chilli_hits)

    # 2. Tomato retrieval returns Tomato #1 with no Chilli/Cotton bleed
    tomato_hits = idx.search("tomato early blight brown spots", top_k=3, min_score=0.01)
    assert tomato_hits
    assert tomato_hits[0].chunk.source_file == "tomato_guide.pdf"
    assert all(h.chunk.metadata.get("crop") in {"tomato", "general"} for h in tomato_hits)

    # 3. General document remains retrievable under explicit crop filter
    general_hits = idx.search("soil drainage crop debris sanitation", top_k=3, min_score=0.01, crop="chilli")
    assert any(h.chunk.source_file == "general_sanitation.pdf" for h in general_hits)

    # 4. Backward compatibility: legacy chunks without metadata['crop'] remain searchable
    legacy_chunks = [c.model_copy(update={"metadata": {"source_path": c.metadata["source_path"]}}) for c in idx.chunks]
    legacy_idx = RagIndex.from_chunks(legacy_chunks, knowledge_base="agriculture")
    legacy_hits = legacy_idx.search("మిర్చి ఆకు ముడత నియంత్రణ ఎలా?", top_k=2, min_score=0.01)
    assert legacy_hits


def test_module3_sources_manifest_and_sample_exclusion(tmp_path: Path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    def _make_pdf(path: Path, body: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        SimpleDocTemplate(str(path), pagesize=A4, title="legacy_name.pmd").build(
            [Paragraph(body, getSampleStyleSheet()["BodyText"])]
        )

    kb_dir = tmp_path / "agriculture"
    _make_pdf(kb_dir / "sample_fixture.pdf", "Sample test fixture text that must be excluded.")
    _make_pdf(
        kb_dir / "tomato" / "official_tomato.pdf",
        "Official tomato early blight IPM guidance with healthy seedlings.",
    )
    (kb_dir / "sources.json").write_text(
        json.dumps(
            [
                {
                    "crop": "tomato",
                    "filename": "tomato/official_tomato.pdf",
                    "title": "Official Tomato IPM Guide",
                    "institution": "ICAR-NRIIPM, New Delhi",
                    "publication_date": "February 2023",
                    "source_url": "https://nriipm.res.in/example.pdf",
                }
            ]
        ),
        encoding="utf-8",
    )

    idx = RagIndex.build_from_directory(
        kb_dir,
        knowledge_base="agriculture",
        exclude_patterns=("sample_*.pdf",),
    )
    assert idx.manifest["source_files"] == ["official_tomato.pdf"]
    assert idx.manifest["crop_chunk_counts"] == {"tomato": 1}
    chunk = idx.chunks[0]
    assert chunk.source_title == "Official Tomato IPM Guide"
    assert chunk.metadata["crop"] == "tomato"
    assert chunk.metadata["institution"] == "ICAR-NRIIPM, New Delhi"
    assert chunk.metadata["publication_date"] == "February 2023"
    assert chunk.metadata["source_url"] == "https://nriipm.res.in/example.pdf"


def test_module3_rag_completion_tokens_and_json_error_handling(
    built_sample_rag, test_settings, noop_obs
):
    from groq import BadRequestError
    import httpx
    from ai_service.modules.rag_pipeline import _RAG_MAX_COMPLETION_TOKENS

    rag_index, _ = built_sample_rag
    fake_groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Early blight causes dark brown spots on older lower leaves.",
                    "preventive_advice": ["Use disease-free seed."],
                    "management_advice": ["Remove severely affected lower leaves."],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": True,
                    "expert_consultation_note": "Consult your nearest KVK.",
                }
            )
        ]
    )
    advisor = RAGAdvisorService(
        index=rag_index,
        settings=test_settings,
        groq_client=fake_groq,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    ok_resp = advisor.advise("How to manage early blight in tomato?", preferred_language="en")
    assert ok_resp.grounded is True
    assert fake_groq.chat_calls[0]["json_mode"] is True
    assert fake_groq.chat_calls[0]["max_tokens"] == _RAG_MAX_COMPLETION_TOKENS
    assert fake_groq.chat_calls[0]["max_tokens"] >= 4096

    class _FailingJsonGroq(FakeGroqClient):
        def chat_completion(self, **kwargs):
            self.chat_calls.append(kwargs)
            req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
            resp = httpx.Response(400, request=req)
            raise BadRequestError(
                "max completion tokens reached before generating a valid document",
                response=resp,
                body={
                    "error": {
                        "message": "max completion tokens reached before generating a valid document",
                        "code": "json_validate_failed",
                    }
                },
            )

    failing_advisor = RAGAdvisorService(
        index=rag_index,
        settings=test_settings,
        groq_client=_FailingJsonGroq(),  # type: ignore[arg-type]
        observability=noop_obs,
    )
    fallback_resp = failing_advisor.advise("How to manage early blight in tomato?", preferred_language="en")
    assert fallback_resp.grounded is False
    assert fallback_resp.citations == []
    assert fallback_resp.expert_consultation_needed is True
    assert fallback_resp.retrieved_count >= 1
    assert "Possible, not confirmed." in fallback_resp.disclaimer
    assert "formatting issue" in fallback_resp.explanation


def test_module3_rejects_irrelevant_borer_chunk_and_unsupported_chemicals(
    tmp_path: Path, test_settings, noop_obs
):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    def _make_pdf(path: Path, title: str, body: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        SimpleDocTemplate(str(path), pagesize=A4, title=title).build(
            [Paragraph(body, getSampleStyleSheet()["BodyText"])]
        )

    kb_dir = tmp_path / "agriculture"
    # Mixed unrelated pest-borer chunk mentioning early blight only once at the end
    _make_pdf(
        kb_dir / "tomato" / "mixed_borer_guide.pdf",
        "Mixed Borer Guide",
        "Tomato fruit borer causes fruit damage. Collect damaged fruits to manage borer. If borer incidence crosses ETL (5% damage), apply Spinosad or endosulfan @ 650 g a.i./ha. Also watch for early blight.",
    )
    # Relevant clean early blight IPM chunk (no chemical pesticides)
    _make_pdf(
        kb_dir / "tomato" / "early_blight_ipm.pdf",
        "Official Tomato Early Blight IPM",
        "Early blight produces dark necrotic lesions with concentric rings on older tomato leaves. Follow crop rotation with cereals and legumes to reduce early blight carry-over. Follow deep summer ploughing and use healthy seedlings.",
    )

    idx = RagIndex.build_from_directory(kb_dir, knowledge_base="agriculture")
    hits = idx.search("How can I manage early blight in tomato?", top_k=4, min_score=0.01)
    assert hits
    assert all(h.chunk.source_file == "early_blight_ipm.pdf" for h in hits)
    assert all("mixed_borer_guide.pdf" != h.chunk.source_file for h in hits)

    # Unsupported pesticide / dosage invented by LLM must be dropped & force expert review
    fake_unsupported = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Early blight causes concentric rings on older tomato leaves.",
                    "preventive_advice": ["Follow crop rotation with cereals and legumes."],
                    "management_advice": [
                        "Spray 0.25% mancozeb @ 2.5 g/l every 7 days for control.",
                        "Follow deep summer ploughing to reduce inoculum.",
                    ],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "Consult local KVK.",
                }
            )
        ]
    )
    advisor = RAGAdvisorService(
        index=idx,
        settings=test_settings,
        groq_client=fake_unsupported,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    res = advisor.advise("How can I manage early blight in tomato?", preferred_language="en")
    assert all("mancozeb" not in m.lower() for m in res.management_advice)
    assert any("deep summer ploughing" in m.lower() for m in res.management_advice)
    assert res.expert_consultation_needed is True

    # Unsupported chemical inside explanation itself must flip grounded=False & safe fallback
    fake_bad_exp = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Spray 0.02% chlorothalonil in 700 L of water and repeat after 10 days.",
                    "preventive_advice": [],
                    "management_advice": [],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "Consult local KVK.",
                }
            )
        ]
    )
    advisor_bad = RAGAdvisorService(
        index=idx,
        settings=test_settings,
        groq_client=fake_bad_exp,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    bad_res = advisor_bad.advise("How can I manage early blight in tomato?", preferred_language="en")
    assert bad_res.grounded is False
    assert bad_res.expert_consultation_needed is True
    assert "chlorothalonil" not in bad_res.explanation.lower()

    # Insufficient evidence when query targets a disease absent from KB
    empty_fake = FakeGroqClient()
    advisor_missing = RAGAdvisorService(
        index=idx,
        settings=test_settings,
        groq_client=empty_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    oos = advisor_missing.advise("How to manage powdery mildew in tomato?", preferred_language="en")
    assert oos.grounded is False
    assert oos.citations == []
    assert oos.expert_consultation_needed is True
    assert empty_fake.chat_calls == []


def test_module3_cotton_pbw_grounding_and_rate_verification(test_settings, noop_obs):
    from ai_service.schemas import DocumentChunk

    cotton_chunk = DocumentChunk(
        chunk_id="icar_nriipm_cotton_pbw_t_p1_c1_mock",
        text=(
            "validated in 80 ha during 2018-21 at Wakhari village of Jalna district, Maharashtra. "
            "IPM strategy included sowing in June along with refugia; clean cultivation, border crop "
            "with bajra/maize/sorghum and intercrop with cowpea; foliar application of 2% DAP & "
            "potassium nitrate at flowering; installation of pheromone traps @ 40/ha for mass trapping "
            "of pink bollworm one week prior to flowering; collection & destruction of fallen "
            "squares/flowers/bolls; release of Trichogrammatoidea bactrae Nagaraja (1.5 lakhs/ha); "
            "need-based application of azadirachtin and other safer chemical pesticides and "
            "termination of crop by December end and destruction of crop residues."
        ),
        source_file="icar_nriipm_cotton_pbw_tech_bulletin.pdf",
        source_title="Cotton IPM technology with major focus on the management of pink bollworm (Pectinophora gossypiella)",
        page_number=1,
        chunk_index=1,
        knowledge_base="agriculture",
        metadata={"crop": "cotton"},
    )
    cotton_index = RagIndex.from_chunks([cotton_chunk], knowledge_base="agriculture")

    # 1. Supported Cotton PBW advice (including Unicode ha⁻¹ notation) stays grounded
    #    and forces expert_consultation_needed=True due to azadirachtin / 2% DAP / rates.
    supported_fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Use integrated pink bollworm practices validated in Maharashtra.",
                    "preventive_advice": [
                        "Install pheromone traps (40\u202fha\u207b\u00b9) one week prior to flowering.",
                        "Apply foliar 2% DAP and potassium nitrate at flowering.",
                    ],
                    "management_advice": [
                        "Release Trichogrammatoidea bactrae (1.5\u202flakhs\u202fha\u207b\u00b9).",
                        "Use need-based application of azadirachtin.",
                        "Terminate the crop by December end and destroy crop residues.",
                    ],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "Consult KVK.",
                }
            )
        ]
    )
    adv_ok = RAGAdvisorService(
        index=cotton_index,
        settings=test_settings,
        groq_client=supported_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    ok_res = adv_ok.advise("How can I prevent pink bollworm in cotton?", preferred_language="en")
    assert ok_res.grounded is True
    assert ok_res.expert_consultation_needed is True
    assert len(ok_res.preventive_advice) == 2
    assert len(ok_res.management_advice) == 3
    # Citation excerpt is now long enough to show actual IPM recommendations
    assert "azadirachtin" in ok_res.citations[0].excerpt
    assert "40/ha" in ok_res.citations[0].excerpt

    # 2. Unsupported invented quantities (1500 ppm, 5 lakhs/ha, 100/ha) must be dropped!
    unsupported_fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Follow the Cotton IPM strategy for pink bollworm.",
                    "preventive_advice": [
                        "Install pheromone traps @ 100/ha before flowering.",
                        "Follow clean cultivation and destroy fallen bolls.",
                    ],
                    "management_advice": [
                        "Spray azadirachtin 1500 ppm every 7 days.",
                        "Release Trichogrammatoidea bactrae (5 lakhs/ha).",
                    ],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "Consult KVK.",
                }
            )
        ]
    )
    adv_bad = RAGAdvisorService(
        index=cotton_index,
        settings=test_settings,
        groq_client=unsupported_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    bad_res = adv_bad.advise("How can I prevent pink bollworm in cotton?", preferred_language="en")
    assert bad_res.expert_consultation_needed is True
    assert all("100/ha" not in p for p in bad_res.preventive_advice)
    assert any("clean cultivation" in p.lower() for p in bad_res.preventive_advice)
    assert bad_res.management_advice == []

    # 3. Unsupported azadirachtin in explanation when cited chunk lacks azadirachtin -> grounded=False
    no_chem_chunk = cotton_chunk.model_copy(
        update={
            "chunk_id": "no_chem_mock",
            "text": "Pink bollworm management in cotton uses pheromone traps and clean cultivation.",
        }
    )
    no_chem_idx = RagIndex.from_chunks([no_chem_chunk], knowledge_base="agriculture")
    invented_chem_fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Apply azadirachtin to control pink bollworm in cotton.",
                    "preventive_advice": [],
                    "management_advice": [],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "Consult KVK.",
                }
            )
        ]
    )
    adv_invented = RAGAdvisorService(
        index=no_chem_idx,
        settings=test_settings,
        groq_client=invented_chem_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    inv_res = adv_invented.advise("How can I prevent pink bollworm in cotton?", preferred_language="en")
    assert inv_res.grounded is False
    assert inv_res.expert_consultation_needed is True
    assert "azadirachtin" not in inv_res.explanation.lower()


def test_module3_chilli_telugu_leaf_curl_grounding_and_insufficient_evidence(
    test_settings, noop_obs
):
    from ai_service.schemas import DocumentChunk

    chilli_p1 = DocumentChunk(
        chunk_id="chilli_p1_c5_mock",
        text=(
            "Leaf curl virus (begomo virus) infected chilli leaves are greatly reduced in size "
            "and plant gives stunted look. Plant barrier crops such as maize, sorghum and pearl "
            "millet around chilli field in 2-3 rows to protect the crop against white flies and "
            "black thrips. Grow coriander or local flowering plants"
        ),
        source_file="icar_nriipm_chilli_ipm_english.pdf",
        source_title="Integrated Pest Management in Chilli",
        page_number=1,
        chunk_index=5,
        knowledge_base="agriculture",
        metadata={"crop": "chilli"},
    )
    chilli_p2 = DocumentChunk(
        chunk_id="chilli_p2_c0_mock",
        text=(
            "to encourage natural enemies which feed on nectar and pollens. "
            "Rogue and bury leaf-curl and wilt affected plants at initial stages."
        ),
        source_file="icar_nriipm_chilli_ipm_english.pdf",
        source_title="Integrated Pest Management in Chilli",
        page_number=2,
        chunk_index=0,
        knowledge_base="agriculture",
        metadata={"crop": "chilli"},
    )
    chilli_idx = RagIndex.from_chunks([chilli_p1, chilli_p2], knowledge_base="agriculture")

    # 1. Both p1_c5 and hyphenated 'leaf-curl' p2_c0 must be retrieved for Telugu Chilli query
    hits = chilli_idx.search("మిర్చి ఆకు ముడత నివారణ మరియు నిర్వహణ ఎలా?", top_k=4, min_score=0.01)
    hit_ids = {h.chunk.chunk_id for h in hits}
    assert "chilli_p1_c5_mock" in hit_ids
    assert "chilli_p2_c0_mock" in hit_ids

    # 2. If LLM claims official docs lack treatment advice with empty lists, grounded MUST be False
    insufficient_fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "మిర్చి ఆకు ముడతకు సంబంధించిన చికిత్సా సూచనలు అధికారిక పత్రాల్లో లేవు.",
                    "preventive_advice": [],
                    "management_advice": [],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "స్థానిక KVK ని సంప్రదించండి.",
                }
            )
        ]
    )
    adv_ins = RAGAdvisorService(
        index=chilli_idx,
        settings=test_settings,
        groq_client=insufficient_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    ins_res = adv_ins.advise("మిర్చి ఆకు ముడత నివారణ మరియు నిర్వహణ ఎలా?", preferred_language="te")
    assert ins_res.grounded is False
    assert ins_res.expert_consultation_needed is True

    # 2b. Exact live Swagger Telugu insufficient-evidence phrasing MUST also force grounded=False
    exact_swagger_fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "సూచించిన అధికారిక పత్రాలలో మిర్చి ఆకు ముడత (లీఫ్ కార్ల్ వైరస్) నివారణ లేదా నిర్వహణకు సంబంధించిన స్పష్టమైన సూచనలు లేవు.",
                    "preventive_advice": [],
                    "management_advice": [],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": False,
                    "expert_consultation_note": "స్థానిక KVK ని సంప్రదించండి.",
                }
            )
        ]
    )
    adv_exact = RAGAdvisorService(
        index=chilli_idx,
        settings=test_settings,
        groq_client=exact_swagger_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    exact_res = adv_exact.advise("మిర్చి ఆకు ముడత నివారణ మరియు నిర్వహణ ఎలా?", preferred_language="te")
    assert exact_res.grounded is False
    assert exact_res.expert_consultation_needed is True

    # 3. Supported claims from both p1_c5 and p2_c0 remain grounded=True
    supported_fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "ఆకు ముడత వైరస్ వల్ల ఆకులు చిన్నవిగా మారి మొక్క ఎదుగుదల తగ్గుతుంది.",
                    "preventive_advice": [
                        "తెల్లదోమ మరియు బ్లాక్ త్రిప్స్ నుండి రక్షణకు మొక్కజొన్న, జొన్న, సజ్జలను 2-3 వరుసల్లో సరిహద్దు పంటలుగా వేయండి.",
                        "మిత్ర పురుగులను ప్రోత్సహించడానికి కొత్తిమీర లేదా స్థానిక పూల మొక్కలను పెంచండి.",
                    ],
                    "management_advice": [
                        "ప్రారంభ దశలోనే ఆకు ముడత సోకిన మొక్కలను పీకి భూమిలో పాతిపెట్టండి.",
                    ],
                    "cited_source_ids": ["S1", "S2"],
                    "expert_consultation_needed": True,
                    "expert_consultation_note": "స్థానిక KVK లేదా వ్యవసాయ అధికారిని సంప్రదించండి.",
                }
            )
        ]
    )
    adv_ok = RAGAdvisorService(
        index=chilli_idx,
        settings=test_settings,
        groq_client=supported_fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    ok_res = adv_ok.advise("మిర్చి ఆకు ముడత నివారణ మరియు నిర్వహణ ఎలా?", preferred_language="te")
    assert ok_res.grounded is True
    assert ok_res.expert_consultation_needed is True
    assert len(ok_res.citations) == 2
    assert len(ok_res.preventive_advice) == 2
    assert len(ok_res.management_advice) == 1


# ---------------------------------------------------------------------------
# Module 4: Voice Transcription Tests
# ---------------------------------------------------------------------------


def test_module4_whisper_telugu_and_rag_handoff(built_sample_rag, test_settings, noop_obs):
    rag_index, _ = built_sample_rag
    fake_te = FakeGroqClient(
        whisper_response={
            "text": "టమాటా ఆకులపై గోధుమ రంగు మచ్చలు నివారణ ఎలా",
            "language": "telugu",
            "duration": 4.1,
        }
    )
    voice_te = VoiceService(
        settings=test_settings,
        groq_client=fake_te,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    te_result = voice_te.transcribe(b"RIFF....fake-wav-data", file_name="farmer_query.wav")
    assert te_result.language == "te"
    assert te_result.detected_language_raw == "telugu"
    assert te_result.model_used == "whisper-large-v3"
    assert te_result.duration_seconds == 4.1

    fake_en = FakeGroqClient(
        whisper_response={
            "text": "How do I manage chilli leaf curl and thrips?",
            "language": "english",
            "duration": 2.8,
        },
        chat_responses=[
            json.dumps(
                {
                    "explanation": "Chilli leaf curl is associated with thrips, mites, or viral infection.",
                    "preventive_advice": ["Install blue sticky traps for thrips monitoring."],
                    "management_advice": ["Inspect tender shoots weekly."],
                    "cited_source_ids": ["S1"],
                    "expert_consultation_needed": True,
                    "expert_consultation_note": "Consult your local KVK.",
                }
            )
        ],
    )
    advisor = RAGAdvisorService(
        index=rag_index,
        settings=test_settings,
        groq_client=fake_en,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    voice_en = VoiceService(
        settings=test_settings,
        groq_client=fake_en,  # type: ignore[arg-type]
        rag_advisor=advisor,
        observability=noop_obs,
    )
    combined = voice_en.transcribe_and_advise(b"RIFF....wav", file_name="chilli.wav")
    assert combined.transcription.language == "en"
    assert combined.advisory.language == "en"
    assert combined.advisory.grounded is True
    assert combined.advisory.citations[0].source_file == "sample_chilli_disease_guide.pdf"

    with pytest.raises(AudioValidationError, match="Unsupported audio format"):
        voice_te.transcribe(b"abc", file_name="notes.txt")
    with pytest.raises(AudioValidationError, match="empty"):
        voice_te.transcribe(b"", file_name="empty.wav")


def test_module4_voice_endpoint_error_handling(test_settings, noop_obs):
    pytest.importorskip("fastapi")
    import httpx
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from groq import (
        APIConnectionError,
        AuthenticationError,
        BadRequestError,
        InternalServerError,
        RateLimitError,
    )
    from ai_service.api_contract import create_router

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/audio/transcriptions")

    def _make_error(kind: str) -> Exception:
        if kind == "invalid_media":
            return BadRequestError(
                "internal gsk_secret_token invalid_media_file trace",
                response=httpx.Response(400, request=req),
                body={"error": {"code": "invalid_media_file", "message": "raw provider detail"}},
            )
        if kind == "auth":
            return AuthenticationError(
                "bad api key gsk_secret_token",
                response=httpx.Response(401, request=req),
                body={"error": {"message": "bad key"}},
            )
        if kind == "rate_limit":
            return RateLimitError(
                "rate limit reached",
                response=httpx.Response(429, request=req),
                body={"error": {"message": "too many requests"}},
            )
        if kind == "server":
            return InternalServerError(
                "provider stack trace",
                response=httpx.Response(500, request=req),
                body={"error": {"message": "internal failure"}},
            )
        return APIConnectionError(message="upstream connection reset", request=req)

    cases = [
        ("invalid_media", 400, "Invalid or unreadable audio file. Please upload a valid audio recording."),
        ("auth", 503, "Voice transcription service is currently unavailable."),
        ("rate_limit", 503, "Voice transcription service is temporarily unavailable. Please try again later."),
        ("server", 502, "Voice transcription service encountered an error. Please try again later."),
        ("connection", 503, "Voice transcription service is temporarily unavailable. Please try again later."),
    ]

    for kind, expected_status, expected_detail in cases:
        class _ErrGroq(FakeGroqClient):
            def transcribe_audio(self, **kwargs):
                raise _make_error(kind)

        voice_svc = VoiceService(
            settings=test_settings,
            groq_client=_ErrGroq(),  # type: ignore[arg-type]
            rag_advisor=RAGAdvisorService(settings=test_settings, groq_client=_ErrGroq(), observability=noop_obs),  # type: ignore[arg-type]
            observability=noop_obs,
        )
        app = FastAPI()
        app.include_router(create_router(voice_service=voice_svc))
        client = TestClient(app)

        for endpoint in ("/api/v1/ai/voice/transcribe", "/api/v1/ai/voice/advise"):
            resp = client.post(
                endpoint,
                files={"file": ("corrupt.wav", b"bad-audio-bytes", "audio/wav")},
            )
            assert resp.status_code == expected_status, f"{endpoint} {kind}: {resp.status_code}"
            assert resp.json() == {"detail": expected_detail}
            assert "gsk_secret_token" not in resp.text
            assert "raw provider detail" not in resp.text
            assert "stack trace" not in resp.text


# ---------------------------------------------------------------------------
# Module 8: Report Payload Tests
# ---------------------------------------------------------------------------


def test_module8_report_payload_separation_and_citations():
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Brown spots", "Yellow halo"],
        possible_disease="Early blight",
        image_quality="Acceptable",
    )
    multimodal = MultimodalAnalysisResponse(
        crop="Tomato",
        growth_stage="Flowering",
        language="te",
        image_quality="Acceptable",
        visible_symptoms=ObservedSymptoms(
            from_image=["Brown spots", "Yellow halo"],
            from_farmer=["lower leaves drying"],
            combined=["Brown spots", "Yellow halo", "lower leaves drying"],
        ),
        inferred_disease="Early blight",
        possible_diseases=[
            DiseaseHypothesis(name="Early blight", reasoning="Matches concentric leaf spots.")
        ],
        alternative_explanations=["Nutrient stress"],
        growth_stage_notes="Monitor lower canopy during flowering.",
    )
    advisory = RAGAdvisoryResponse(
        query="టమాటా ముందస్తు ఎండు తెగులు",
        language="te",
        grounded=True,
        explanation="ఇది ఆకులపై గోధుమ రంగు మచ్చలుగా కనిపిస్తుంది.",
        preventive_advice=["పంట మార్పిడి పాటించండి."],
        management_advice=["ప్రభావిత ఆకులను తొలగించండి."],
        citations=[
            Citation(
                source_id="S1",
                source_title="Sample Tomato Guide",
                source_file="sample_tomato_disease_guide.pdf",
                page_number=1,
                chunk_id="tomato_p1_c0",
                score=0.62,
                excerpt="Early blight commonly begins on older lower leaves...",
            )
        ],
    )

    report = ReportService().build_report(
        vision_output=vision,
        multimodal_output=multimodal,
        rag_advisory=advisory,
        farmer_symptoms="lower leaves drying",
        report_id="KM-TEST001",
    )

    assert report.report_id == "KM-TEST001"
    assert report.language == "te"
    assert report.crop == "Tomato"
    assert report.advisory_query == "టమాటా ముందస్తు ఎండు తెగులు"
    assert report.possible_disease == "Early blight"
    assert "Early blight" not in report.visible_symptoms.combined
    assert len(report.citations) == 1
    assert report.rag_grounded is True
    assert "Possible, not confirmed." in report.assessment_disclaimer

    parsed = json.loads(report.to_json())
    assert parsed["report_id"] == "KM-TEST001"
    assert parsed["citations"][0]["source_id"] == "S1"
    assert "టమాటా" in json.dumps(parsed, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Backend Integration Contract Test
# ---------------------------------------------------------------------------


def test_fastapi_router_contract_registers_phase1_routes():
    pytest.importorskip("fastapi")
    from ai_service.api_contract import create_router

    router = create_router()
    paths = {route.path for route in router.routes}
    expected = {
        "/api/v1/ai/health",
        "/api/v1/ai/vision/diagnose",
        "/api/v1/ai/multimodal/analyze",
        "/api/v1/ai/rag/advise",
        "/api/v1/ai/voice/transcribe",
        "/api/v1/ai/voice/advise",
        "/api/v1/ai/report/build",
    }
    assert expected.issubset(paths)


def test_api_error_handling_vision_multimodal_rag_voice_health(
    sharp_leaf_image_bytes, built_sample_rag, test_settings, noop_obs
):
    pytest.importorskip("fastapi")
    import httpx
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from groq import (
        APIConnectionError,
        APITimeoutError,
        AuthenticationError,
        InternalServerError,
        RateLimitError,
    )
    from ai_service.api_contract import create_router
    from ai_service.groq_client import GroqAvailabilityReport, GroqConfigurationError

    rag_index, _ = built_sample_rag
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")

    def _make_err(kind: str) -> Exception:
        if kind == "config":
            return GroqConfigurationError("GROQ_API_KEY gsk_secret_token missing")
        if kind == "auth":
            return AuthenticationError(
                "invalid key gsk_secret_token",
                response=httpx.Response(401, request=req),
                body={"error": {"message": "bad key"}},
            )
        if kind == "rate_limit":
            return RateLimitError(
                "rate limit gsk_secret_token",
                response=httpx.Response(429, request=req),
                body={"error": {"message": "too many requests"}},
            )
        if kind == "timeout":
            return APITimeoutError(request=req)
        if kind == "connection":
            return APIConnectionError(message="connection reset gsk_secret_token", request=req)
        return InternalServerError(
            "raw provider traceback gsk_secret_token",
            response=httpx.Response(500, request=req),
            body={"error": {"message": "internal server failure"}},
        )

    def _assert_no_leak(text: str) -> None:
        for forbidden in ("gsk_secret_token", "bad key", "traceback", "internal server failure", "C:\\Users"):
            assert forbidden not in text

    mm_payload = {
        "vision_output": {
            "crop": "Tomato",
            "visible_symptoms": ["Brown spots"],
            "possible_disease": "Early blight",
            "image_quality": "Acceptable",
        },
        "farmer_symptoms": "lower leaves yellowing",
        "growth_stage": "Flowering",
        "preferred_language": "en",
    }

    cases = [
        ("config", 503),
        ("auth", 503),
        ("rate_limit", 503),
        ("timeout", 503),
        ("connection", 503),
        ("server", 502),
    ]

    for kind, expected_status in cases:
        class _FailGroq(FakeGroqClient):
            def chat_completion(self, **kwargs):
                raise _make_err(kind)

        failing = _FailGroq()
        vision_svc = VisionDiagnosisService(settings=test_settings, groq_client=failing, observability=noop_obs)  # type: ignore[arg-type]
        mm_svc = MultimodalAnalysisService(settings=test_settings, groq_client=failing, observability=noop_obs)  # type: ignore[arg-type]
        rag_svc = RAGAdvisorService(index=rag_index, settings=test_settings, groq_client=failing, observability=noop_obs)  # type: ignore[arg-type]

        class _OkWhisperFailRag(FakeGroqClient):
            def chat_completion(self, **kwargs):
                raise _make_err(kind)

        ok_whisper = _OkWhisperFailRag(
            whisper_response={"text": "tomato early blight", "language": "english", "duration": 2.0}
        )
        voice_svc = VoiceService(settings=test_settings, groq_client=ok_whisper, rag_advisor=rag_svc, observability=noop_obs)  # type: ignore[arg-type]

        app = FastAPI()
        app.include_router(
            create_router(
                vision_service=vision_svc,
                multimodal_service=mm_svc,
                rag_advisor=rag_svc,
                voice_service=voice_svc,
            )
        )
        client = TestClient(app)

        r_vis = client.post(
            "/api/v1/ai/vision/diagnose",
            files={"file": ("leaf.jpg", sharp_leaf_image_bytes, "image/jpeg")},
        )
        assert r_vis.status_code == expected_status, f"vision {kind}: {r_vis.status_code}"
        _assert_no_leak(r_vis.text)

        r_mm = client.post("/api/v1/ai/multimodal/analyze", json=mm_payload)
        assert r_mm.status_code == expected_status, f"multimodal {kind}: {r_mm.status_code}"
        _assert_no_leak(r_mm.text)

        r_rag = client.post("/api/v1/ai/rag/advise", json={"query": "early blight tomato"})
        assert r_rag.status_code == expected_status, f"rag {kind}: {r_rag.status_code}"
        _assert_no_leak(r_rag.text)

        r_va = client.post(
            "/api/v1/ai/voice/advise",
            files={"file": ("q.wav", b"RIFFfake", "audio/wav")},
        )
        assert r_va.status_code == expected_status, f"voice_advise {kind}: {r_va.status_code}"
        _assert_no_leak(r_va.text)

    # Malformed JSON from Vision and Multimodal -> HTTP 502 with safe message
    bad_json_groq = FakeGroqClient(chat_responses=["not valid json {{{", "still not json"])
    app_bad_json = FastAPI()
    app_bad_json.include_router(
        create_router(
            vision_service=VisionDiagnosisService(settings=test_settings, groq_client=bad_json_groq, observability=noop_obs),  # type: ignore[arg-type]
            multimodal_service=MultimodalAnalysisService(settings=test_settings, groq_client=bad_json_groq, observability=noop_obs),  # type: ignore[arg-type]
        )
    )
    client_bad_json = TestClient(app_bad_json)
    r_vis_j = client_bad_json.post(
        "/api/v1/ai/vision/diagnose",
        files={"file": ("leaf.jpg", sharp_leaf_image_bytes, "image/jpeg")},
    )
    assert r_vis_j.status_code == 502
    assert r_vis_j.json() == {"detail": "Vision diagnosis returned an invalid response. Please try again."}

    r_mm_j = client_bad_json.post("/api/v1/ai/multimodal/analyze", json=mm_payload)
    assert r_mm_j.status_code == 502
    assert r_mm_j.json() == {"detail": "Multimodal analysis returned an invalid response. Please try again."}

    # FileNotFoundError on /rag/advise and /voice/advise hides local disk paths
    missing_rag = RAGAdvisorService(index=None, index_dir=r"C:\Users\secret_user\missing_index", settings=test_settings, groq_client=FakeGroqClient(), observability=noop_obs)  # type: ignore[arg-type]
    ok_whisper_only = FakeGroqClient(whisper_response={"text": "tomato early blight", "language": "english", "duration": 1.0})
    app_missing = FastAPI()
    app_missing.include_router(
        create_router(
            rag_advisor=missing_rag,
            voice_service=VoiceService(settings=test_settings, groq_client=ok_whisper_only, rag_advisor=missing_rag, observability=noop_obs),  # type: ignore[arg-type]
        )
    )
    client_missing = TestClient(app_missing)
    for ep, kw in [
        ("/api/v1/ai/rag/advise", {"json": {"query": "tomato early blight"}}),
        ("/api/v1/ai/voice/advise", {"files": {"file": ("q.wav", b"RIFFfake", "audio/wav")}}),
    ]:
        resp = client_missing.post(ep, **kw)
        assert resp.status_code == 503
        assert resp.json() == {"detail": "Knowledge base index is not available. Please contact the administrator."}
        assert "secret_user" not in resp.text

    # /health never leaks raw provider exception text
    import ai_service.api_contract as ac
    orig_wrapper = ac.GroqClientWrapper

    class _DegradedGroq(orig_wrapper):
        def verify_access(self):
            return GroqAvailabilityReport(
                api_accessible=False,
                vision_model="qwen/qwen3.8-27b",
                vision_model_available=False,
                llm_model="openai/gpt-oss-20b",
                llm_model_available=False,
                whisper_model="whisper-large-v3",
                whisper_model_available=False,
                error="AuthenticationError: gsk_secret_token bad key",
            )

    ac.GroqClientWrapper = _DegradedGroq  # type: ignore[misc]
    try:
        app_h = FastAPI()
        app_h.include_router(create_router())
        r_h = TestClient(app_h).get("/api/v1/ai/health")
        assert r_h.status_code == 200
        h_body = r_h.json()
        assert h_body["status"] == "degraded"
        assert h_body["error"] == "Groq API is currently unavailable."
        _assert_no_leak(r_h.text)
    finally:
        ac.GroqClientWrapper = orig_wrapper  # type: ignore[misc]
