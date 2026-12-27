"""Offline unit and FastAPI contract tests for Module 6 (Crop Health Monitoring)."""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_service.api_contract import create_router
from ai_service.config import Settings
from ai_service.modules.crop_health_monitor import (
    CropHealthMonitorService,
    compare_symptoms,
    infer_baseline_trend,
)
from ai_service.observability import ObservabilityClient
from ai_service.schemas import CropHealthAnalysisRequest, DiagnosisHistoryEntry
from ai_service.tests.test_phase1 import FakeGroqClient


def test_deterministic_symptom_comparison_and_trends():
    prev = DiagnosisHistoryEntry(
        crop="Tomato",
        visible_symptoms=["Brown spots", "Yellowing lower leaves"],
        possible_diseases=["Early blight"],
        confidence=0.8,
        recorded_at="2026-12-10T10:00:00Z",
    )
    curr_worsening = DiagnosisHistoryEntry(
        crop="Tomato",
        visible_symptoms=["Brown spots", "Stem lesions", "Leaf curling"],
        possible_diseases=["Early blight"],
        confidence=0.85,
        recorded_at="2026-12-15T10:00:00Z",
    )
    comp = compare_symptoms(prev, curr_worsening)
    assert comp.new_symptoms == ["Stem lesions", "Leaf curling"]
    assert comp.persistent_symptoms == ["Brown spots"]
    assert comp.resolved_symptoms == ["Yellowing lower leaves"]
    assert comp.confidence_delta == 0.05
    assert infer_baseline_trend([prev, curr_worsening], comp) == "worsening"

    curr_improving = DiagnosisHistoryEntry(
        crop="Tomato",
        visible_symptoms=["Brown spots"],
        possible_diseases=["Early blight"],
        confidence=0.65,
        recorded_at="2026-12-20T10:00:00Z",
    )
    comp_imp = compare_symptoms(prev, curr_improving)
    assert comp_imp.resolved_symptoms == ["Yellowing lower leaves"]
    assert comp_imp.new_symptoms == []
    assert infer_baseline_trend([prev, curr_improving], comp_imp) == "improving"

    comp_same = compare_symptoms(prev, prev)
    assert infer_baseline_trend([prev, prev], comp_same) == "stable"


def test_health_monitor_insufficient_history_and_bilingual_ai_trend():
    settings = Settings(groq_api_key="test-key")
    noop_obs = ObservabilityClient(Settings())
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "trend": "improving",
                    "ai_explanation": "పసుపు ఆకుల లక్షణాలు తగ్గాయి మరియు కొత్త మచ్చలు లేవు.",
                    "recommended_actions": ["పంటను 4 రోజులకోసారి పరిశీలించండి."],
                    "expert_consultation_note": "సందేహం ఉంటే KVK నిపుణులను సంప్రదించండి.",
                }
            )
        ]
    )
    service = CropHealthMonitorService(
        settings=settings, groq_client=groq, observability=noop_obs  # type: ignore[arg-type]
    )

    # Single record -> insufficient_history (no LLM call)
    res_one = service.analyze(
        CropHealthAnalysisRequest(
            crop="Tomato",
            records=[
                DiagnosisHistoryEntry(
                    crop="Tomato",
                    visible_symptoms=["Brown spots"],
                    recorded_at="2026-12-10T10:00:00Z",
                )
            ],
            preferred_language="en",
        )
    )
    assert res_one.trend == "insufficient_history"
    assert res_one.symptom_comparison is None
    assert len(groq.chat_calls) == 0
    assert "possible, not confirmed" in res_one.disclaimer.lower()

    # Two records in Telugu -> AI trend analysis
    res_two = service.analyze(
        CropHealthAnalysisRequest(
            crop="Tomato",
            records=[
                DiagnosisHistoryEntry(
                    crop="Tomato",
                    visible_symptoms=["Brown spots", "Yellowing"],
                    possible_diseases=["Early blight"],
                    recorded_at="2026-12-10T10:00:00Z",
                ),
                DiagnosisHistoryEntry(
                    crop="Tomato",
                    visible_symptoms=["Brown spots"],
                    possible_diseases=["Early blight"],
                    recorded_at="2026-12-18T10:00:00Z",
                ),
            ],
            preferred_language="te",
        )
    )
    assert res_two.language == "te"
    assert res_two.trend == "improving"
    assert res_two.symptom_comparison is not None
    assert res_two.symptom_comparison.resolved_symptoms == ["Yellowing"]
    assert len(groq.chat_calls) == 1


def test_health_monitor_fastapi_contract():
    settings = Settings(groq_api_key="test-key")
    noop_obs = ObservabilityClient(Settings())
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "trend": "stable",
                    "ai_explanation": "Symptoms remain unchanged across checkups.",
                    "recommended_actions": ["Continue monitoring."],
                }
            )
        ]
    )
    hm_service = CropHealthMonitorService(
        settings=settings, groq_client=groq, observability=noop_obs  # type: ignore[arg-type]
    )
    app = FastAPI()
    app.include_router(create_router(health_monitor_service=hm_service))
    client = TestClient(app)

    r = client.post(
        "/api/v1/ai/health-monitor/analyze",
        json={
            "crop": "Chilli",
            "preferred_language": "en",
            "records": [
                {"crop": "Chilli", "visible_symptoms": ["Leaf curl"], "recorded_at": "2026-12-01T10:00:00Z"},
                {"crop": "Chilli", "visible_symptoms": ["Leaf curl"], "recorded_at": "2026-12-08T10:00:00Z"},
            ],
        },
    )
    assert r.status_code == 200
    assert r.json()["trend"] == "stable"
