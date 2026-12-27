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
                    "one_line_summary": (
                        "Older tomato leaves show brown ring spots "
                        "suggestive of possible early blight."
                    ),
                    "immediate_actions": [
                        "Remove heavily spotted lower leaves",
                        "Avoid overhead watering",
                    ],
                    "prevention_steps": [
                        "Water at the root zone in the morning",
                        "Maintain spacing for airflow",
                    ],
                    "treatment_schedule": {
                        "spray_effective": True,
                        "spray_note": (
                            "Consult KVK or Agricultural Officer "
                            "before any fungicide spray."
                        ),
                        "options": [
                            {
                                "purpose": "Field sanitation",
                                "recommended_input": (
                                    "Prune affected lower foliage and "
                                    "dispose away from field"
                                ),
                                "duration_and_interval": (
                                    "Once immediately, inspect every 4 days"
                                ),
                            }
                        ],
                    },
                    "possible_diseases": [
                        {
                            "name": "Early blight",
                            "reasoning": (
                                "Concentric rings on lower leaves "
                                "match early blight pattern."
                            ),
                            "matching_symptoms": [
                                "Concentric brown ring spots"
                            ],
                        }
                    ],
                    "alternative_explanations": [
                        "Magnesium or nitrogen deficiency"
                    ],
                    "growth_stage_notes": (
                        "Fruiting stage increases stress on lower foliage."
                    ),
                    "assessment": (
                        "Possible, not confirmed. Not a calibrated "
                        "medical-style probability; expert consultation may be needed."
                    ),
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

    assert (
        res.technical_details.growth_stage_note
        == "Fruiting stage increases stress on lower foliage."
    )
    assert res.technical_details.alternative_causes == [
        "Magnesium or nitrogen deficiency"
    ]
    assert (
        "possible, not confirmed"
        in res.technical_details.disclaimer.lower()
    )

    # Legacy fields compatibility
    assert res.crop == "Tomato"
    assert res.inferred_disease == "Early blight"
    assert res.visible_symptoms.combined == res.what_we_see
    assert (
        res.growth_stage_notes
        == res.technical_details.growth_stage_note
    )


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
    assert (
        "possible, not confirmed"
        in res.technical_details.disclaimer.lower()
    )


def test_maize_smut_spray_not_effective_and_string_false_bool():
    vision = VisionDiagnosisResponse(
        crop="Maize",
        visible_symptoms=[
            "Swollen white-grey galls on cob",
            "Black powdery mass inside galls",
        ],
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
                    "confidence_percent": 65,
                    "confidence_label": "Moderate",
                    "severity": "Moderate",
                    "one_line_summary": (
                        "Swollen galls on maize ears indicate possible "
                        "common smut, which sprays cannot cure now."
                    ),
                    "immediate_actions": [
                        "Remove affected galls carefully.",
                        "Dispose of removed galls safely away from the field.",
                    ],
                    "prevention_steps": [
                        "Use resistant maize hybrids next season.",
                        "Rotate maize with non-cereal crops.",
                    ],
                    "treatment_schedule": {
                        "spray_effective": "false",
                        "spray_note": (
                            "Chemical sprays cannot cure established smut "
                            "galls; seek local agricultural guidance."
                        ),
                        "options": [
                            {
                                "purpose": "Seed treatment (next season)",
                                "recommended_input": (
                                    "Trichoderma viride or Thiram seed treatment"
                                ),
                                "duration_and_interval": (
                                    "Confirm the appropriate treatment "
                                    "with KVK before sowing."
                                ),
                            }
                        ],
                    },
                    "possible_diseases": [
                        {
                            "name": "Common smut",
                            "likelihood": "Primary",
                            "short_reason": (
                                "Large galls turning into dark spores "
                                "match common smut."
                            ),
                        }
                    ],
                    "alternative_explanations": [
                        "Mechanical cob injury",
                        "Head smut",
                    ],
                    "growth_stage_notes": (
                        "Cob-filling stage is vulnerable when plants "
                        "suffer hail or insect injury."
                    ),
                    "assessment": (
                        "Possible, not confirmed. Not a calibrated "
                        "medical-style probability; expert consultation may be needed."
                    ),
                    "expert_consultation_note": (
                        "Consult your local KVK or Agricultural Officer "
                        "before spraying."
                    ),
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
            farmer_symptoms="",
            crop_type="Maize",
            growth_stage="Fruiting",
            preferred_language="en",
        )
    )

    assert res.crop_name == "Maize"
    assert res.condition_name == "Common smut"
    assert res.confidence_percent is None
    assert res.treatment_schedule.spray_effective is False
    assert res.possible_diseases[0].likelihood == "Primary"
    assert "common smut" in res.possible_diseases[0].short_reason.lower()
    assert res.advisory_summary == res.one_line_summary

def test_confidence_label_validation_and_invalid_hypothesis_ordering():
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Brown spots"],
        possible_disease="Early blight",
        image_quality="Acceptable",
        language="en",
    )
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "inferred_disease": "Early blight",
                    "confidence_label": "Very High 99%",
                    "possible_diseases": [
                        {"name": ""},
                        "   ",
                        {"name": "Early blight", "short_reason": "Matches ring spots."},
                        {"name": "Septoria leaf spot", "short_reason": "Secondary possibility."},
                    ],
                    "assessment": "Preliminary visual match.",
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
            crop_type="Tomato",
            preferred_language="en",
        )
    )
    assert res.confidence_label == "Uncertain"
    assert len(res.possible_diseases) == 2
    assert res.possible_diseases[0].name == "Early blight"
    assert res.possible_diseases[0].likelihood == "Primary"
    assert res.possible_diseases[1].name == "Septoria leaf spot"
    assert res.possible_diseases[1].likelihood == "Secondary"


def test_telugu_assessment_retains_telugu_and_english_disclaimer():
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["ఆకులపై గోధుమ రంగు మచ్చలు"],
        possible_disease="ముందస్తు ఎండు తెగులు",
        image_quality="Acceptable",
        language="te",
    )
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps(
                {
                    "crop_name": "టమాటా",
                    "inferred_disease": "ముందస్తు ఎండు తెగులు",
                    "condition_name": "ముందస్తు ఎండు తెగులు",
                    "confidence_label": "Moderate",
                    "severity": "Moderate",
                    "one_line_summary": "ఆకులపై గోధుమ రంగు మచ్చలు కనిపిస్తున్నాయి.",
                    "assessment": "ఇది ప్రాథమిక దృశ్య అంచనా మాత్రమే, ప్రయోగశాల నిర్ధారణ కాదు.",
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
            crop_type="టమాటా",
            preferred_language="te",
        )
    )
    assert "ఇది ప్రాథమిక దృశ్య అంచనా మాత్రమే" in res.assessment
    assert "Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed." in res.assessment
    assert res.technical_details.disclaimer == res.assessment


def test_parse_hypotheses_enforces_primary_then_secondary_regardless_of_model_values():
    from ai_service.modules.multimodal_analysis import _parse_hypotheses

    parsed = _parse_hypotheses(
        [
            {"name": ""},
            12345,
            "   ",
            {
                "name": "Early blight",
                "likelihood": "Secondary",
                "short_reason": "First valid condition.",
                "matching_symptoms": ["Brown spots"],
            },
            {
                "name": "Septoria leaf spot",
                "likelihood": "Primary",
                "reasoning": "Second valid condition.",
            },
        ]
    )
    assert len(parsed) == 2
    assert parsed[0].name == "Early blight"
    assert parsed[0].likelihood == "Primary"
    assert parsed[0].short_reason == "First valid condition."
    assert parsed[0].reasoning == "First valid condition."
    assert parsed[0].matching_symptoms == ["Brown spots"]
    assert parsed[1].name == "Septoria leaf spot"
    assert parsed[1].likelihood == "Secondary"
    assert parsed[1].short_reason == "Second valid condition."
    assert parsed[1].reasoning == "Second valid condition."


def test_treatment_schedule_safeguards_and_bilingual_referrals():
    from ai_service.modules.multimodal_analysis import _parse_treatment_schedule

    raw = {
        "spray_effective": True,
        "spray_note": "Targeted sprays may reduce spread.",
        "options": [
            {
                "purpose": "Chemical spray",
                "recommended_input": "Mancozeb 75% WP @ 2.5 g/litre",
                "duration_and_interval": "3 sprays, 10 days apart",
            },
            {
                "purpose": "Field sanitation",
                "recommended_input": "Prune affected lower leaves and burn away from field",
                "duration_and_interval": "Once immediately, inspect every 4 days",
            },
            {
                "purpose": "Drainage",
                "recommended_input": "Clear field drainage channels to avoid standing water",
                "duration_and_interval": "Before next irrigation",
            },
            {
                "purpose": "Spacing",
                "recommended_input": "Maintain proper plant spacing for airflow",
                "duration_and_interval": "Ongoing",
            },
            {
                "purpose": "Extra cultural check",
                "recommended_input": "Inspect neighboring plants",
                "duration_and_interval": "Weekly",
            },
            {
                "purpose": "Extra chemical",
                "recommended_input": "Azoxystrobin 1 ml/L",
                "duration_and_interval": "2 sprays every 14 days",
            },
        ],
    }

    ts_en = _parse_treatment_schedule(raw, default_note="Consult KVK.", language="en")
    assert ts_en.spray_effective is True
    assert len(ts_en.options) == 4
    # Cultural practices preserved verbatim and prioritized
    assert ts_en.options[0].purpose == "Field sanitation"
    assert "Prune affected lower leaves" in ts_en.options[0].recommended_input
    assert ts_en.options[0].duration_and_interval == "Once immediately, inspect every 4 days"
    # Spray note includes KVK / Agricultural Officer / product label reminder
    assert "kvk" in ts_en.spray_note.lower()
    assert "product label" in ts_en.spray_note.lower()

    # Unsupported chemical option replaced when within cap
    chem_only = _parse_treatment_schedule(
        {
            "spray_effective": "true",
            "spray_note": "పిచికారీ అవసరం కావచ్చు.",
            "options": [
                {
                    "purpose": "Fungal control",
                    "recommended_input": "Carbendazim 2 g/litre",
                    "duration_and_interval": "2 sprays every 10 days",
                }
            ],
        },
        default_note="KVK ని సంప్రదించండి.",
        language="te",
    )
    assert chem_only.spray_effective is True
    assert "Carbendazim" not in chem_only.options[0].recommended_input
    assert "2 g/litre" not in chem_only.options[0].recommended_input
    assert "KVK" in chem_only.options[0].recommended_input
    assert "వ్యవసాయ అధికారి" in chem_only.options[0].recommended_input
    assert "వ్యవసాయ అధికారి" in chem_only.spray_note

    # Existing string-to-boolean "false" behavior preserved
    ts_false = _parse_treatment_schedule({"spray_effective": "false", "options": []}, default_note="Consult KVK.")
    assert ts_false.spray_effective is False


def test_unfamiliar_product_and_kvk_only_spray_note():
    from ai_service.modules.multimodal_analysis import _parse_treatment_schedule

    ts = _parse_treatment_schedule(
        {
            "spray_effective": True,
            "spray_note": "Consult KVK.",
            "options": [
                {
                    "purpose": "Leaf spot control",
                    "recommended_input": "ZetaGuard Ultra",
                    "duration_and_interval": "As needed",
                },
                {
                    "purpose": "Field sanitation",
                    "recommended_input": "Prune affected leaves and destroy",
                    "duration_and_interval": "Once immediately",
                },
            ],
        },
        default_note="Consult KVK.",
        language="en",
    )
    assert len(ts.options) == 2
    assert ts.options[0].purpose == "Field sanitation"
    assert "Prune affected leaves" in ts.options[0].recommended_input
    assert ts.options[1].purpose == "Treatment verification"
    assert "ZetaGuard Ultra" not in ts.options[1].recommended_input
    assert "KVK" in ts.options[1].recommended_input
    assert "product label" in ts.options[1].recommended_input.lower()
    assert "Consult KVK." in ts.spray_note
    assert "dose" in ts.spray_note.lower()
    assert "product label" in ts.spray_note.lower()


def test_unfamiliar_product_combined_with_cultural_keyword():
    from ai_service.modules.multimodal_analysis import _parse_treatment_schedule

    ts = _parse_treatment_schedule(
        {
            "spray_effective": True,
            "spray_note": "Consult KVK.",
            "options": [
                {
                    "purpose": "ZetaGuard Ultra monitoring",
                    "recommended_input": "Use ZetaGuard Ultra while monitoring leaves",
                    "duration_and_interval": "Inspect every 4 days",
                },
                {
                    "purpose": "Field monitoring",
                    "recommended_input": "NovaCrop X-400",
                    "duration_and_interval": "Inspect every 5 days",
                },
            ],
        },
        default_note="Consult KVK.",
        language="en",
    )
    assert len(ts.options) == 2
    for opt in ts.options:
        assert "ZetaGuard" not in opt.purpose
        assert "ZetaGuard" not in opt.recommended_input
        assert "NovaCrop" not in opt.recommended_input
        assert "X-400" not in opt.recommended_input
        assert "KVK" in opt.recommended_input
        assert "product label" in opt.recommended_input.lower()
    assert ts.options[0].purpose == "Treatment verification"
    assert ts.options[1].purpose == "Treatment verification"
    assert "dose" in ts.spray_note.lower()
    assert "product label" in ts.spray_note.lower()


def test_severity_validation_and_nonregex_product_purpose_sanitization():
    from ai_service.modules.multimodal_analysis import _parse_treatment_schedule

    # Non-regex unfamiliar product name in both purpose and recommended_input
    ts = _parse_treatment_schedule(
        {
            "spray_effective": False,
            "spray_note": "Consult KVK.",
            "options": [
                {
                    "purpose": "Blightstop",
                    "recommended_input": "Blightstop",
                    "duration_and_interval": "Weekly",
                }
            ],
        },
        default_note="Consult KVK.",
        language="Telugu",
    )
    assert len(ts.options) == 1
    assert "Blightstop" not in ts.options[0].purpose
    assert "Blightstop" not in ts.options[0].recommended_input
    assert ts.options[0].purpose == "చికిత్స నిర్ధారణ"
    assert "KVK" in ts.options[0].recommended_input

    # Severity validation: invalid/missing -> Unknown; valid case-insensitive -> canonical
    vision = VisionDiagnosisResponse(
        crop="Tomato",
        visible_symptoms=["Brown spots"],
        possible_disease="Early blight",
        image_quality="Acceptable",
        language="en",
    )
    groq = FakeGroqClient(
        chat_responses=[
            json.dumps({"inferred_disease": "Early blight", "severity": "Critical Extreme"}),
            json.dumps({"inferred_disease": "Early blight", "severity": "severe"}),
        ]
    )
    service = MultimodalAnalysisService(
        settings=Settings(groq_api_key="test-key"),
        groq_client=groq,  # type: ignore[arg-type]
        observability=ObservabilityClient(Settings()),
    )
    res_invalid = service.analyze(
        MultimodalAnalysisRequest(vision_output=vision, crop_type="Tomato", preferred_language="en")
    )
    assert res_invalid.severity == "Unknown"

    res_valid = service.analyze(
        MultimodalAnalysisRequest(vision_output=vision, crop_type="Tomato", preferred_language="en")
    )
    assert res_valid.severity == "Severe"
