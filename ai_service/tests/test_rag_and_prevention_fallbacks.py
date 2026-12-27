"""Tests for Telugu RAG translation/fallback and diagnosis prevention fallbacks."""

from __future__ import annotations

import json
from pathlib import Path

from ai_service.config import Settings
from ai_service.modules.multimodal_analysis import MultimodalAnalysisService
from ai_service.modules.rag_pipeline import RAGAdvisorService, RagIndex
from ai_service.observability import ObservabilityClient
from ai_service.schemas import MultimodalAnalysisRequest, VisionDiagnosisResponse
from ai_service.tests.test_phase1 import FakeGroqClient, generate_sample_pdfs


def test_rag_general_llm_fallback_in_telugu_when_no_pdf_matches(tmp_path: Path):
    kb_dir = tmp_path / "kb"
    generate_sample_pdfs(kb_dir)
    idx = RagIndex.build_from_directory(kb_dir, knowledge_base="agriculture")
    settings = Settings(groq_api_key="test-key", rag_min_score=0.5)
    noop_obs = ObservabilityClient(Settings())

    fake = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "explanation": "మొక్కజొన్న కాటుక తెగులుకు సాధారణ నివారణ చర్యలు పాటించాలి.",
                    "preventive_advice": ["**తొలగించండి** — సోకిన కంకులను దూరంగా నాశనం చేయండి."],
                    "management_advice": ["**మార్పిడి** — వచ్చే సీజన్‌లో ఇతర పంటలు వేయండి."],
                    "expert_consultation_note": "సరైన మందుల కోసం స్థానిక KVK ను సంప్రదించండి.",
                }
            )
        ]
    )
    advisor = RAGAdvisorService(
        index=idx,
        settings=settings,
        groq_client=fake,  # type: ignore[arg-type]
        observability=noop_obs,
    )
    res = advisor.advise("మొక్కజొన్న కాటుక తెగులు నివారణ ఎలా?", preferred_language="te")
    assert res.grounded is False
    assert res.citations == []
    assert "సాధారణ AI వ్యవసాయ మార్గదర్శకత్వం" in res.explanation
    assert len(res.preventive_advice) == 1
    assert len(res.management_advice) == 1
    assert res.expert_consultation_needed is True


def test_diagnosis_replaces_doc_refusal_in_prevention_steps_en_and_te():
    vision = VisionDiagnosisResponse(
        crop="Maize",
        visible_symptoms=["Swollen white-grey galls on cob"],
        possible_disease="Common smut",
        image_quality="Acceptable",
        language="en",
    )
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "crop_name": "Maize",
                    "condition_name": "Common smut",
                    "inferred_disease": "Common smut",
                    "prevention_steps": [
                        "The provided documents do not contain specific information on Common Smut."
                    ],
                }
            ),
            json.dumps(
                {
                    "crop_name": "మొక్కజొన్న",
                    "condition_name": "కాటుక తెగులు",
                    "inferred_disease": "కాటుక తెగులు",
                    "prevention_steps": [],
                }
            ),
        ]
    )
    service = MultimodalAnalysisService(
        settings=Settings(groq_api_key="test-key"),
        groq_client=groq,  # type: ignore[arg-type]
        observability=ObservabilityClient(Settings()),
    )

    res_en = service.analyze(
        MultimodalAnalysisRequest(vision_output=vision, crop_type="Maize", preferred_language="en")
    )
    assert len(res_en.prevention_steps) == 4
    assert all("do not contain specific information" not in s.lower() for s in res_en.prevention_steps)

    res_te = service.analyze(
        MultimodalAnalysisRequest(vision_output=vision, crop_type="మొక్కజొన్న", preferred_language="te")
    )
    assert len(res_te.prevention_steps) == 4
    assert any("KVK" in s for s in res_te.prevention_steps)
