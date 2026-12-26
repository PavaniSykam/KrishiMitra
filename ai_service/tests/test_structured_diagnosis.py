"""Tests for Team Lead's Structured Farmer-Friendly Diagnosis Output (Module 2)."""

from __future__ import annotations

import json

from ai_service.config import Settings
from ai_service.modules.multimodal_analysis import MultimodalAnalysisService
from ai_service.observability import ObservabilityClient
from ai_service.schemas import MultimodalAnalysisRequest, VisionDiagnosisResponse
from ai_service.tests.test_phase1 import FakeGroqClient


def test_structured_diagnosis_fields_and_legacy_compatibility():
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Concentric brown ring spots", "Lower leaf yellowing"],
        possible_disease="Early blight",
        image_quality="Acceptable",
        language="en",
    )
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "inferred_disease": "Early blight",
                    "condition_name": "Early blight",
                    "confidence_label": "Moderate",
                    "confidence_percent": None,
                    "severity": "Moderate",
                    "one_line_summary": "Older tomato leaves show brown ring spots suggestive of possible early blight.",
                    "immediate_actions": ["Remove heavily spotted lower leaves", "Avoid overhead watering"],
                    "prevention_steps": ["Water at the root zone in the morning", "Maintain spacing for airflow"],
                    "treatment_schedule": {
                        "spray_effective": True,
                        "spray_note": "Consult KVK or Agricultural Officer before any fungicide spray.",
                        "options": [
                            {
                                "purpose": "Field sanitation",
                                "recommended_input": "Prune affected lower foliage and dispose away from field",
                                "duration_and_interval": "Once immediately, inspect every 4 days",
                            }
                        ],
                    },
                    "possible_diseases": [
                        {
                            "name": "Early blight",
                            "reasoning": "Concentric rings on lower leaves match early blight pattern.",
                            "matching_symptoms": ["Concentric brown ring spots"],
                        }
                    ],
                    "alternative_explanations": ["Magnesium or nitrogen deficiency"],
                    "growth_stage_notes": "Fruiting stage increases stress on lower foliage.",
                    "assessment": "Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed.",
                    "expert_consultation_note": "Consult local KVK.",
                }
            )
        ]
    )
    service = MultimodalAnalysisService(
        settings=Settings(groq_api_key="test-key"),
        groq_client=groq,  # type: ignore[arg-type]
        observability=ObservabilityClient(Settings()),
    )
    res = service.analyze(
        MultimodalAnalysisRequest(
            vision_output=vision,
            farmer_symptoms="Spots spreading after rain",
            crop_type="Tomato",
            growth_stage="Fruiting",
            preferred_language="en",
        )
    )

    # New structured farmer-friendly fields
    assert res.crop_name == "Tomato"
    assert res.condition_name == "Early blight"
    assert res.confidence_percent is None
    assert res.confidence_label == "Moderate"
    assert res.severity == "Moderate"
    assert "early blight" in res.one_line_summary.lower()
    assert res.what_we_see == [
        "Concentric brown ring spots",
        "Lower leaf yellowing",
        "Spots spreading after rain",
    ]
    assert len(res.immediate_actions) == 2
    assert len(res.prevention_steps) == 2
    assert res.treatment_schedule.spray_effective is True
    assert len(res.treatment_schedule.options) == 1
    assert res.treatment_schedule.options[0].purpose == "Field sanitation"
    assert res.technical_details.growth_stage_note == "Fruiting stage increases stress on lower foliage."
    assert res.technical_details.alternative_causes == ["Magnesium or nitrogen deficiency"]
    assert "possible, not confirmed" in res.technical_details.disclaimer.lower()

    # Legacy fields preserved identically
    assert res.crop == "Tomato"
    assert res.inferred_disease == "Early blight"
    assert res.visible_symptoms.combined == res.what_we_see
    assert res.growth_stage_notes == res.technical_details.growth_stage_note


def test_structured_diagnosis_poor_image_fallback_and_no_invented_confidence():
    vision = VisionDiagnosisResponse(
        crop="Chilli",
        visible_symptoms=[],
        possible_disease="Unable to assess",
        image_quality="Poor",
        language="te",
    )
    service = MultimodalAnalysisService(
        settings=Settings(groq_api_key="test-key"),
        groq_client=FakeGroqClient(),  # type: ignore[arg-type]
        observability=ObservabilityClient(Settings()),
    )
    res = service.analyze(
        MultimodalAnalysisRequest(
            vision_output=vision,
            farmer_symptoms="",
            preferred_language="te",
        )
    )
    assert res.crop_name == "Chilli"
    assert res.confidence_percent is None
    assert res.confidence_label == "Uncertain"
    assert res.what_we_see == []
    assert "possible, not confirmed" in res.technical_details.disclaimer.lower()
