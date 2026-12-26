"""Shared Pydantic v2 schemas for KrishiMitra Phase 1 AI & RAG services.

These contracts form the stable integration boundary for Member 2 (Frontend)
and Member 3 (Backend).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from .config import (
    DEFAULT_ASSESSMENT_DISCLAIMER_EN,
    DEFAULT_EXPERT_NOTE_EN,
)
from .language import LanguageCode

ImageQuality = Literal["Acceptable", "Poor"]


def ensure_assessment_disclaimer(value: str | None, language: LanguageCode = "en") -> str:
    """Guarantee the mandatory non-diagnostic disclaimer is present in `assessment`."""
    marker = "Possible, not confirmed."
    base = (value or "").strip()
    if not base:
        if language == "te":
            return (
                "ఇది సాధ్యమైన అంచనా మాత్రమే, నిర్ధారణ కాదు. "
                f"({DEFAULT_ASSESSMENT_DISCLAIMER_EN})"
            )
        return DEFAULT_ASSESSMENT_DISCLAIMER_EN
    if marker.lower() not in base.lower():
        return f"{base} {DEFAULT_ASSESSMENT_DISCLAIMER_EN}"
    return base


# ---------------------------------------------------------------------------
# Module 1: Crop Image Upload & Disease Identification
# ---------------------------------------------------------------------------


class ImageQualityReport(BaseModel):
    """Result of local image validation & quality screening."""

    is_acceptable: bool
    image_quality: ImageQuality
    width: int = 0
    height: int = 0
    format: str | None = None
    size_bytes: int = 0
    blur_score: float = 0.0
    brightness: float = 0.0
    contrast: float = 0.0
    issues: list[str] = Field(default_factory=list)
    retake_prompt: str | None = None


class VisionDiagnosisResponse(BaseModel):
    """Structured Module 1 output consumed by Backend (Member 3) and Module 2."""

    crop: str = Field(..., description="Identified crop species (e.g., Tomato, Chilli, Cotton)")
    visible_symptoms: list[str] = Field(
        default_factory=list,
        description="Observed visual symptoms strictly grounded in the image.",
    )
    possible_disease: str = Field(
        ...,
        description="Most plausible disease hypothesis, or 'Unknown' / 'Healthy' / 'Unable to assess'.",
    )
    assessment: str = Field(
        default=DEFAULT_ASSESSMENT_DISCLAIMER_EN,
        description="Assessment note always containing the non-diagnostic disclaimer.",
    )
    image_quality: ImageQuality = Field(
        ...,
        description="'Acceptable' or 'Poor'.",
    )
    alternative_diseases: list[str] = Field(
        default_factory=list,
        description="Other visually plausible conditions.",
    )
    retake_prompt: str | None = Field(
        default=None,
        description="Actionable prompt asking for a clearer image when image_quality is 'Poor'.",
    )
    quality_issues: list[str] = Field(default_factory=list)
    language: LanguageCode = "en"
    model_used: str | None = None

    @field_validator("assessment", mode="after")
    @classmethod
    def _enforce_disclaimer(cls, v: str) -> str:
        return ensure_assessment_disclaimer(v)


# ---------------------------------------------------------------------------
# Module 2: Multimodal Crop Analysis
# ---------------------------------------------------------------------------


class ObservedSymptoms(BaseModel):
    """Strictly separates observed symptoms from AI disease inference."""

    from_image: list[str] = Field(default_factory=list)
    from_farmer: list[str] = Field(default_factory=list)
    combined: list[str] = Field(default_factory=list)


class DiseaseHypothesis(BaseModel):
    """An AI-inferred possible disease or alternative explanation."""

    name: str
    reasoning: str
    matching_symptoms: list[str] = Field(default_factory=list)
    likelihood_note: str = Field(
        default="Possible, not confirmed. Not a calibrated medical-style probability."
    )


class MultimodalAnalysisRequest(BaseModel):
    """Input payload for Module 2 multimodal synthesis."""

    vision_output: VisionDiagnosisResponse
    farmer_symptoms: str = Field(default="", description="Free-text symptoms reported by farmer")
    crop_type: str | None = Field(
        default=None,
        description="Farmer-provided crop name; falls back to vision_output.crop if omitted.",
    )
    growth_stage: str = Field(
        default="Unknown",
        description="Crop growth stage (e.g., Seedling, Vegetative, Flowering, Fruiting).",
    )
    preferred_language: str = Field(
        default="en",
        description="Preferred response language ('en'/'English' or 'te'/'Telugu').",
    )




class TreatmentScheduleOption(BaseModel):
    """A single farmer-friendly treatment or management option."""

    purpose: str = ""
    recommended_input: str = ""
    duration_and_interval: str = ""


class TreatmentSchedule(BaseModel):
    """Structured spray/treatment guidance for farmers."""

    spray_effective: bool = False
    spray_note: str = ""
    options: list[TreatmentScheduleOption] = Field(default_factory=list)


class TechnicalDetails(BaseModel):
    """Technical context and non-diagnostic disclaimer."""

    growth_stage_note: str = ""
    alternative_causes: list[str] = Field(default_factory=list)
    disclaimer: str = DEFAULT_ASSESSMENT_DISCLAIMER_EN

    @field_validator("disclaimer", mode="after")
    @classmethod
    def _enforce_disclaimer(cls, v: str) -> str:
        return ensure_assessment_disclaimer(v)


class MultimodalAnalysisResponse(BaseModel):
    """Structured Module 2 output strictly separating visible_symptoms from inferred_disease."""

    crop: str
    growth_stage: str
    language: LanguageCode
    image_quality: ImageQuality
    # Strictly separated fields per specification:
    visible_symptoms: ObservedSymptoms = Field(
        ...,
        description="OBSERVED facts only (from leaf image + farmer text). Never contains inferred diseases.",
    )
    inferred_disease: str = Field(
        ...,
        description="AI-INFERRED primary possible disease assessment (separate from visible_symptoms).",
    )
    possible_diseases: list[DiseaseHypothesis] = Field(default_factory=list)
    alternative_explanations: list[str] = Field(
        default_factory=list,
        description="Non-disease or alternative causes (e.g., nutrient deficiency, water stress, pest damage).",
    )
    growth_stage_notes: str = Field(default="")
    assessment: str = Field(default=DEFAULT_ASSESSMENT_DISCLAIMER_EN)
    expert_consultation_note: str = Field(default=DEFAULT_EXPERT_NOTE_EN)
    model_used: str | None = None
    # Structured farmer-friendly fields (Phase 2 Team Lead spec)
    crop_name: str = ""
    condition_name: str = ""
    confidence_percent: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Optional model-estimated confidence (0-100), not a confirmed diagnosis.",
    )
    confidence_label: str = "Uncertain"
    severity: str = "Unknown"
    one_line_summary: str = ""
    what_we_see: list[str] = Field(
        default_factory=list,
        description="Farmer-friendly observed symptoms strictly grounded in image + farmer input.",
    )
    immediate_actions: list[str] = Field(default_factory=list)
    prevention_steps: list[str] = Field(default_factory=list)
    treatment_schedule: TreatmentSchedule = Field(default_factory=TreatmentSchedule)
    technical_details: TechnicalDetails = Field(default_factory=TechnicalDetails)

    @field_validator("assessment", mode="after")
    @classmethod
    def _enforce_disclaimer(cls, v: str) -> str:
        return ensure_assessment_disclaimer(v)


# ---------------------------------------------------------------------------
# Module 3: Document-Grounded RAG Advisory Chatbot
# ---------------------------------------------------------------------------


class DocumentChunk(BaseModel):
    """A single indexed text chunk with full source provenance."""

    chunk_id: str
    text: str
    source_file: str
    source_title: str
    page_number: int = 1
    chunk_index: int = 0
    knowledge_base: str = "agriculture"
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedChunk(BaseModel):
    """A retrieved chunk paired with its cosine similarity score."""

    source_id: str = Field(..., description="Short citation handle such as 'S1', 'S2'.")
    chunk: DocumentChunk
    score: float


class Citation(BaseModel):
    """Verified citation referencing a retrieved document chunk."""

    source_id: str
    source_title: str
    source_file: str
    page_number: int
    chunk_id: str
    score: float
    excerpt: str


class RAGAdvisoryResponse(BaseModel):
    """Structured Module 3 output grounded strictly in retrieved documents."""

    query: str
    language: LanguageCode
    knowledge_base: str = "agriculture"
    grounded: bool = Field(
        ...,
        description="True when answer is supported by retrieved documents meeting the similarity threshold.",
    )
    explanation: str
    preventive_advice: list[str] = Field(default_factory=list)
    management_advice: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    expert_consultation_needed: bool = True
    expert_consultation_note: str = Field(default=DEFAULT_EXPERT_NOTE_EN)
    disclaimer: str = Field(default=DEFAULT_ASSESSMENT_DISCLAIMER_EN)
    model_used: str | None = None
    retrieved_count: int = 0


# ---------------------------------------------------------------------------
# Module 4: Voice Transcription Support (Groq Whisper)
# ---------------------------------------------------------------------------


class VoiceTranscriptionResponse(BaseModel):
    """Output of Groq Whisper transcription."""

    text: str
    language: LanguageCode
    detected_language_raw: str | None = None
    model_used: str
    duration_seconds: float | None = None


class VoiceAdvisoryResponse(BaseModel):
    """Combined Module 4 + Module 3 response for voice queries."""

    transcription: VoiceTranscriptionResponse
    advisory: RAGAdvisoryResponse


# ---------------------------------------------------------------------------
# Module 8: Structured PDF Report Data Contract
# ---------------------------------------------------------------------------


class DiagnosisReport(BaseModel):
    """JSON-serializable diagnosis report payload for Member 3 (PDF) and Member 2 (UI)."""

    report_id: str
    generated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    language: LanguageCode = "en"
    crop: str
    growth_stage: str = "Unknown"
    image_quality: ImageQuality = "Acceptable"
    farmer_symptoms: str = ""
    # Strict separation preserved in report payload
    visible_symptoms: ObservedSymptoms
    vision_possible_disease: str | None = None
    possible_disease: str
    possible_diseases: list[DiseaseHypothesis] = Field(default_factory=list)
    alternative_explanations: list[str] = Field(default_factory=list)
    growth_stage_notes: str = ""
    # Advisory & verified citations
    advisory_query: str = ""
    advisory_explanation: str = ""
    preventive_advice: list[str] = Field(default_factory=list)
    management_advice: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    rag_grounded: bool = False
    # Disclaimers & expert guidance
    assessment_disclaimer: str = DEFAULT_ASSESSMENT_DISCLAIMER_EN
    expert_consultation_note: str = DEFAULT_EXPERT_NOTE_EN
    rag_grounding_note: str = (
        "Advisory recommendations are restricted strictly to the cited source documents."
    )

    def to_dict(self) -> dict[str, Any]:
        """Return a plain JSON-compatible dictionary."""
        return self.model_dump(mode="json")

    def to_json(self, indent: int = 2) -> str:
        """Return a UTF-8 JSON string (preserving Telugu script unescaped)."""
        return self.model_dump_json(indent=indent)
