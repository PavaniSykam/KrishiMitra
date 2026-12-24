"""Module 8: Structured PDF Report Payload Builder.

Exposes clean, JSON-serializable diagnosis data combining Module 1 (vision),
Module 2 (multimodal analysis), and Module 3 (RAG advisory + verified citations)
so Member 3 can generate PDFs and Member 2 can display the download UI.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from ..config import (
    DEFAULT_ASSESSMENT_DISCLAIMER_EN,
    DEFAULT_ASSESSMENT_DISCLAIMER_TE,
    DEFAULT_EXPERT_NOTE_EN,
    DEFAULT_EXPERT_NOTE_TE,
)
from ..language import normalize_language
from ..schemas import (
    DiagnosisReport,
    MultimodalAnalysisResponse,
    ObservedSymptoms,
    RAGAdvisoryResponse,
    VisionDiagnosisResponse,
)
from .multimodal_analysis import build_observed_symptoms, parse_farmer_symptoms


class ReportService:
    """Assembles structured diagnosis report data for PDF generation and UI download."""

    def build_report(
        self,
        *,
        vision_output: VisionDiagnosisResponse | None = None,
        multimodal_output: MultimodalAnalysisResponse | None = None,
        rag_advisory: RAGAdvisoryResponse | None = None,
        farmer_symptoms: str = "",
        growth_stage: str | None = None,
        preferred_language: str | None = None,
        report_id: str | None = None,
    ) -> DiagnosisReport:
        """Build a complete, strictly separated `DiagnosisReport` payload."""
        if vision_output is None and multimodal_output is None and rag_advisory is None:
            raise ValueError(
                "At least one of vision_output, multimodal_output, or rag_advisory is required."
            )

        inferred_lang = (
            preferred_language
            or (multimodal_output.language if multimodal_output else None)
            or (rag_advisory.language if rag_advisory else None)
            or (vision_output.language if vision_output else None)
            or "en"
        )
        lang = normalize_language(inferred_lang)

        default_disclaimer = (
            DEFAULT_ASSESSMENT_DISCLAIMER_TE if lang == "te" else DEFAULT_ASSESSMENT_DISCLAIMER_EN
        )
        default_expert = DEFAULT_EXPERT_NOTE_TE if lang == "te" else DEFAULT_EXPERT_NOTE_EN

        if multimodal_output is not None:
            visible_symptoms = multimodal_output.visible_symptoms
        elif vision_output is not None:
            visible_symptoms = build_observed_symptoms(vision_output, farmer_symptoms)
        else:
            parsed = parse_farmer_symptoms(farmer_symptoms)
            visible_symptoms = ObservedSymptoms(from_image=[], from_farmer=parsed, combined=parsed)

        crop = (
            (multimodal_output.crop if multimodal_output else None)
            or (vision_output.crop if vision_output else None)
            or "Unknown"
        )
        stage = growth_stage or (multimodal_output.growth_stage if multimodal_output else "Unknown")
        image_quality = (
            multimodal_output.image_quality
            if multimodal_output
            else (vision_output.image_quality if vision_output else "Acceptable")
        )
        possible_disease = (
            multimodal_output.inferred_disease
            if multimodal_output
            else (vision_output.possible_disease if vision_output else "Unable to assess")
        )
        assessment_disclaimer = (
            multimodal_output.assessment
            if multimodal_output
            else (vision_output.assessment if vision_output else default_disclaimer)
        )
        expert_note = (
            (rag_advisory.expert_consultation_note if rag_advisory else None)
            or (multimodal_output.expert_consultation_note if multimodal_output else None)
            or default_expert
        )

        rag_note = (
            "సలహాలు కేవలం ఉదహరించబడిన నమ్మకమైన పత్రాలపై మాత్రమే ఆధారపడి ఉన్నాయి."
            if lang == "te"
            else "Advisory recommendations are restricted strictly to the cited source documents."
        )

        return DiagnosisReport(
            report_id=report_id or f"KM-{uuid.uuid4().hex[:10].upper()}",
            generated_at=datetime.now(timezone.utc).isoformat(),
            language=lang,
            crop=crop,
            growth_stage=stage,
            image_quality=image_quality,
            farmer_symptoms=farmer_symptoms.strip(),
            visible_symptoms=visible_symptoms,
            vision_possible_disease=vision_output.possible_disease if vision_output else None,
            possible_disease=possible_disease,
            possible_diseases=multimodal_output.possible_diseases if multimodal_output else [],
            alternative_explanations=(
                multimodal_output.alternative_explanations if multimodal_output else []
            ),
            growth_stage_notes=multimodal_output.growth_stage_notes if multimodal_output else "",
            advisory_query=rag_advisory.query if rag_advisory else "",
            advisory_explanation=rag_advisory.explanation if rag_advisory else "",
            preventive_advice=rag_advisory.preventive_advice if rag_advisory else [],
            management_advice=rag_advisory.management_advice if rag_advisory else [],
            citations=rag_advisory.citations if rag_advisory else [],
            rag_grounded=rag_advisory.grounded if rag_advisory else False,
            assessment_disclaimer=assessment_disclaimer,
            expert_consultation_note=expert_note,
            rag_grounding_note=rag_note,
        )
