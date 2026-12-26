"""Module 2: Multimodal Crop Analysis Service (openai/gpt-oss-20b).

Combines Module 1 vision output with farmer-reported symptoms, crop type,
growth stage, and preferred language (Telugu/English). Strictly separates
`visible_symptoms` (observed facts) from `inferred_disease` (AI assessment).
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from ..config import (
    DEFAULT_EXPERT_NOTE_EN,
    DEFAULT_EXPERT_NOTE_TE,
    Settings,
    get_settings,
)
from ..groq_client import GroqClientWrapper, extract_json_object
from ..language import language_display_name, normalize_language
from ..observability import ObservabilityClient
from ..schemas import (
    DiseaseHypothesis,
    MultimodalAnalysisRequest,
    MultimodalAnalysisResponse,
    ObservedSymptoms,
    VisionDiagnosisResponse,
    ensure_assessment_disclaimer,
)

logger = logging.getLogger(__name__)

_MULTIMODAL_SYSTEM_PROMPT = """You are an agricultural crop diagnostic reasoning assistant for KrishiMitra.
You receive structured observations from a leaf image analysis plus farmer-reported context (crop type, farmer symptoms, growth stage, preferred language).

CRITICAL SEPARATION RULE:
- Observed symptoms (`visible_symptoms`) come strictly from image observations and farmer descriptions.
- Disease names are AI inferences (`inferred_disease` and `possible_diseases`). NEVER mix disease inferences into symptom descriptions.

Return ONLY a valid JSON object matching this exact schema:
{
  "inferred_disease": "Primary possible common disease name or abiotic condition (or 'Insufficient information')",
  "possible_diseases": [
    {
      "name": "Common disease name only (no Latin binomial)",
      "reasoning": "Why this fits the observed symptoms and growth stage",
      "matching_symptoms": ["symptom from the provided observations"],
      "likelihood_note": "Possible, not confirmed. Not a calibrated medical-style probability."
    }
  ],
  "alternative_explanations": ["Non-disease or alternative cause, e.g., nitrogen deficiency, water stress, insect damage"],
  "growth_stage_notes": "How the given growth stage affects risk or what to watch for",
  "assessment": "Cautious summary. MUST include the phrase: Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed.",
  "expert_consultation_note": "Brief recommendation to consult KVK or local Agricultural Officer"
}

Rules:
1. Do NOT invent numeric probabilities (no percentages like '85% sure').
2. If the image shows a healthy plant with NO visible disease symptoms and the farmer reports no disease symptoms, do NOT invent diseases: set `inferred_disease` to "No disease detected" (English) or "వ్యాధి ఏదీ కనిపించలేదు" (Telugu), leave `possible_diseases` and `alternative_explanations` empty, and state clearly in `assessment` that the crop appears healthy with practical preventive care tips (balanced watering, good airflow, routine field monitoring).
3. Use common plant disease names only (e.g., 'Tomato leaf mold', 'Gray mold', 'Early blight'). Do NOT append unverified Latin or scientific pathogen binomial names (such as genus/species in parentheses).
4. Never claim a causal pathogen is confirmed from a photograph or farmer description alone; laboratory or extension specialist confirmation is required.
5. Provide rich, specific, actionable reasoning: explain clearly in each `possible_diseases` entry how the observed symptoms match or differ, note any crop-mismatch or multi-crop observations if present, and include practical immediate non-chemical precautions/monitoring steps in `assessment` and `growth_stage_notes`.
6. Account explicitly for the crop growth stage (e.g., Seedling, Vegetative, Flowering, Fruiting) and describe what to watch for next.
7. Include 2-4 realistic alternative explanations (nutrient deficiency, environmental/water stress, pest damage, or similar look-alike issues) when symptoms are present.
8. Write ALL user-facing values (`inferred_disease`, `possible_diseases[].name`, `possible_diseases[].reasoning`, `possible_diseases[].matching_symptoms`, `possible_diseases[].likelihood_note`, `alternative_explanations`, `growth_stage_notes`, `assessment`, `expert_consultation_note`) strictly in the requested output language. When the requested language is Telugu, write naturally in **Telugu script (తెలుగు)**, NOT English (keep JSON keys exact and keep the mandatory disclaimer phrase inside `assessment`).
"""

_COMMON_NON_GENUS_WORDS = {
    "about", "after", "also", "another", "avoid", "bacterial", "below", "black",
    "brown", "check", "cold", "common", "cool", "crop", "dark", "dry", "early",
    "excess", "excessive", "flowering", "fruit", "fruiting", "fungal", "gray",
    "grey", "heat", "high", "humid", "insect", "keep", "late", "leaf", "leaves",
    "light", "low", "lower", "mild", "moisture", "more", "natural", "nitrogen",
    "nutrient", "older", "other", "pest", "plant", "poor", "possible", "potassium",
    "rain", "root", "seedling", "severe", "shade", "small", "soil", "stem",
    "summer", "temperature", "upper", "vegetative", "viral", "warm", "water",
    "weak", "wet", "white", "winter", "yellow", "young",
}

_PAREN_SCIENTIFIC_RE = re.compile(
    r"\s*\(\s*([A-Z][a-z]{2,})\s+([a-z]{3,}(?:\s+(?:pv|subsp|ssp|var|f\.\s*sp)\.\s*[a-z]{2,})?)\s*\)"
)


def _strip_parenthetical_scientific_names(text: str) -> str:
    """Remove unsupported parenthetical Latin binomial/trinomial names without replacing them."""
    if not text or "(" not in text:
        return text

    def _replace(match: re.Match[str]) -> str:
        first_word = match.group(1)
        if first_word.lower() in _COMMON_NON_GENUS_WORDS:
            return match.group(0)
        return ""

    cleaned = _PAREN_SCIENTIFIC_RE.sub(_replace, text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    return cleaned.strip()


def parse_farmer_symptoms(text: str | None) -> list[str]:
    """Split farmer free-text symptom notes into clean discrete observations."""
    if not text or not text.strip():
        return []
    parts = re.split(r"[,;\n•]+", text)
    seen: set[str] = set()
    items: list[str] = []
    for part in parts:
        cleaned = part.strip(" -*\t")
        if not cleaned:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            items.append(cleaned)
    return items


def build_observed_symptoms(
    vision_output: VisionDiagnosisResponse,
    farmer_symptoms_text: str,
) -> ObservedSymptoms:
    """Deterministically build strictly observed symptoms (never LLM-inferred diseases)."""
    from_image = [s.strip() for s in vision_output.visible_symptoms if s and s.strip()]
    from_farmer = parse_farmer_symptoms(farmer_symptoms_text)
    seen: set[str] = set()
    combined: list[str] = []
    for item in (*from_image, *from_farmer):
        key = item.lower()
        if key not in seen:
            seen.add(key)
            combined.append(item)
    return ObservedSymptoms(
        from_image=from_image,
        from_farmer=from_farmer,
        combined=combined,
    )


class MultimodalAnalysisService:
    """Combines vision output with farmer context using Groq `openai/gpt-oss-20b`."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        groq_client: GroqClientWrapper | None = None,
        observability: ObservabilityClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.groq = groq_client or GroqClientWrapper(self.settings)
        self.obs = observability or ObservabilityClient(self.settings)

    def analyze(self, request: MultimodalAnalysisRequest) -> MultimodalAnalysisResponse:
        """Run multimodal synthesis and return strictly separated symptoms vs inferred diseases."""
        vision = request.vision_output
        lang = normalize_language(request.preferred_language)
        lang_name = language_display_name(lang)
        crop = (request.crop_type or vision.crop or "Unknown").strip()
        growth_stage = (request.growth_stage or "Unknown").strip()
        observed = build_observed_symptoms(vision, request.farmer_symptoms)
        default_expert = DEFAULT_EXPERT_NOTE_TE if lang == "te" else DEFAULT_EXPERT_NOTE_EN

        with self.obs.trace(
            "module2_multimodal_analysis",
            input_data={
                "crop": crop,
                "growth_stage": growth_stage,
                "language": lang,
                "image_quality": vision.image_quality,
            },
            tags=["krishimitra", "phase1", "module2", "multimodal"],
        ) as trace_ctx:
            if vision.image_quality == "Poor" and not observed.combined:
                logger.info("Poor image and no farmer symptoms; returning safe fallback.")
                note = (
                    "చిత్రం స్పష్టంగా లేదు మరియు లక్షణాలు ఇవ్వబడలేదు. దయచేసి స్పష్టమైన ఫోటోను అప్‌లోడ్ చేయండి లేదా లక్షణాలను వివరించండి."
                    if lang == "te"
                    else "Image quality is poor and no farmer symptoms were provided. Please upload a clearer leaf photo or describe the visible symptoms."
                )
                response = MultimodalAnalysisResponse(
                    crop=crop,
                    growth_stage=growth_stage,
                    language=lang,
                    image_quality=vision.image_quality,
                    visible_symptoms=observed,
                    inferred_disease="Insufficient information",
                    possible_diseases=[],
                    alternative_explanations=[note],
                    growth_stage_notes="",
                    assessment=ensure_assessment_disclaimer(note, language=lang),
                    expert_consultation_note=default_expert,
                    model_used=None,
                )
                trace_ctx["output"] = response.model_dump()
                return response

            context_payload = {
                "crop": crop,
                "growth_stage": growth_stage,
                "preferred_language": lang_name,
                "image_quality": vision.image_quality,
                "vision_crop_detected": vision.crop,
                "vision_possible_disease_hint": vision.possible_disease,
                "vision_alternative_diseases_hint": vision.alternative_diseases,
                "observed_visible_symptoms": {
                    "from_image": observed.from_image,
                    "from_farmer": observed.from_farmer,
                },
            }

            lang_instruction = (
                "IMPORTANT: Write ALL user-facing JSON values strictly in natural, farmer-friendly Telugu script (తెలుగు), NOT English. "
                "Translate disease names, reasoning, growth stage notes, alternative explanations, assessment, and expert consultation note into Telugu "
                "(keep JSON keys exact and retain the mandatory English disclaimer sentence in parentheses inside `assessment`)."
                if lang == "te"
                else f"Output language: {lang_name}."
            )
            messages = [
                {"role": "system", "content": _MULTIMODAL_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"{lang_instruction}\n"
                        f"Give specific, detailed, practical observations and reasoning.\n"
                        f"Structured context:\n{json.dumps(context_payload, ensure_ascii=False, indent=2)}"
                    ),
                },
            ]

            raw = self.groq.chat_completion(
                model=self.settings.groq_llm_model,
                messages=messages,
                temperature=0.2,
                max_tokens=4096 if lang == "te" else 2200,
                json_mode=True,
            )
            parsed = extract_json_object(raw)

            possible_diseases = _parse_hypotheses(parsed.get("possible_diseases"))
            raw_inferred = str(
                parsed.get("inferred_disease")
                or (possible_diseases[0].name if possible_diseases else vision.possible_disease)
                or "Insufficient information"
            ).strip()
            inferred_disease = (
                _strip_parenthetical_scientific_names(raw_inferred) or "Insufficient information"
            )

            alt_explanations = [
                _strip_parenthetical_scientific_names(item)
                for item in _clean_str_list(parsed.get("alternative_explanations"))
            ]
            alt_explanations = [item for item in alt_explanations if item]
            growth_stage_notes = _strip_parenthetical_scientific_names(
                str(parsed.get("growth_stage_notes") or "").strip()
            )
            expert_note = str(parsed.get("expert_consultation_note") or default_expert).strip()
            assessment_text = _strip_parenthetical_scientific_names(
                str(parsed.get("assessment") or "").strip()
            )

            response = MultimodalAnalysisResponse(
                crop=crop,
                growth_stage=growth_stage,
                language=lang,
                image_quality=vision.image_quality,
                # Strictly deterministic observed symptoms — never overwritten by LLM output!
                visible_symptoms=observed,
                inferred_disease=inferred_disease,
                possible_diseases=possible_diseases,
                alternative_explanations=alt_explanations,
                growth_stage_notes=growth_stage_notes,
                assessment=ensure_assessment_disclaimer(assessment_text, language=lang),
                expert_consultation_note=expert_note,
                model_used=self.settings.groq_llm_model,
            )
            trace_ctx["model"] = self.settings.groq_llm_model
            trace_ctx["output"] = response.model_dump()
            return response


def _parse_hypotheses(value: Any) -> list[DiseaseHypothesis]:
    if not isinstance(value, list):
        return []
    hypotheses: list[DiseaseHypothesis] = []
    for item in value:
        if isinstance(item, dict) and item.get("name"):
            cleaned_name = _strip_parenthetical_scientific_names(str(item["name"]).strip())
            if not cleaned_name:
                continue
            cleaned_reasoning = _strip_parenthetical_scientific_names(
                str(item.get("reasoning") or "").strip()
            )
            hypotheses.append(
                DiseaseHypothesis(
                    name=cleaned_name,
                    reasoning=cleaned_reasoning,
                    matching_symptoms=_clean_str_list(item.get("matching_symptoms")),
                    likelihood_note=str(
                        item.get("likelihood_note")
                        or "Possible, not confirmed. Not a calibrated medical-style probability."
                    ).strip(),
                )
            )
        elif isinstance(item, str) and item.strip():
            cleaned_name = _strip_parenthetical_scientific_names(item.strip())
            if cleaned_name:
                hypotheses.append(
                    DiseaseHypothesis(name=cleaned_name, reasoning="", matching_symptoms=[])
                )
    return hypotheses


def _clean_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(x).strip() for x in value if str(x).strip()]
