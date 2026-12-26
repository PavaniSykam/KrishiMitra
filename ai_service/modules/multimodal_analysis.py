"""Module 2: Multimodal Crop Analysis Service (openai/gpt-oss-20b).

Combines Module 1 vision output with farmer-reported symptoms, crop type,
growth stage, and preferred language (Telugu/English). Strictly separates
`visible_symptoms` (observed facts) from `inferred_disease` (AI assessment),
and exposes farmer-friendly structured diagnosis fields alongside legacy fields.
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
    TechnicalDetails,
    TreatmentSchedule,
    TreatmentScheduleOption,
    VisionDiagnosisResponse,
    ensure_assessment_disclaimer,
)

logger = logging.getLogger(__name__)

_MULTIMODAL_SYSTEM_PROMPT = """You are an agricultural crop diagnostic reasoning assistant for KrishiMitra.
You receive structured observations from a leaf image analysis plus farmer-reported context (crop type, farmer symptoms, growth stage, preferred language).

CRITICAL SEPARATION RULE:
- Observed symptoms (`visible_symptoms` / `what_we_see`) come strictly from image observations and farmer descriptions.
- Disease names are AI inferences (`inferred_disease`, `condition_name`, and `possible_diseases`). NEVER mix disease inferences into symptom descriptions.

Return ONLY a valid JSON object matching this exact schema:
{
  "crop_name": "Crop name (e.g., Tomato, Chilli, Cotton)",
  "inferred_disease": "Primary possible common disease name or abiotic condition (or 'Insufficient information')",
  "condition_name": "Farmer-friendly primary condition name matching inferred_disease",
  "confidence_label": "Uncertain" | "Low" | "Moderate" | "High",
  "confidence_percent": null,
  "severity": "Unknown" | "Mild" | "Moderate" | "Severe",
  "one_line_summary": "Single plain-language sentence summarizing what was observed and the preliminary possibility",
  "what_we_see": ["Concise observed symptom 1", "Concise observed symptom 2"],
  "immediate_actions": ["Practical immediate field step 1", "Practical immediate field step 2"],
  "prevention_steps": ["Preventive hygiene or cultural step 1", "Preventive step 2"],
  "treatment_schedule": {
    "spray_effective": false,
    "spray_note": "Clear note on whether spraying helps and advising KVK/Agricultural Officer verification before chemical use",
    "options": [
      {
        "purpose": "Short goal (e.g., Field sanitation / Supportive care)",
        "recommended_input": "Safe cultural/preventive measure or KVK-verified input guidance without inventing chemical dosages",
        "duration_and_interval": "Timing or frequency guidance"
      }
    ]
  },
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
  "technical_details": {
    "growth_stage_note": "How the given growth stage affects risk or what to watch for",
    "alternative_causes": ["Non-disease or alternative cause"],
    "disclaimer": "Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed."
  },
  "assessment": "Cautious summary. MUST include the phrase: Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed.",
  "expert_consultation_note": "Brief recommendation to consult KVK or local Agricultural Officer"
}

Rules:
1. Do NOT invent numeric `confidence_percent` probabilities. Keep `confidence_percent` as `null` unless clearly warranted as an approximate model estimate (0-100) and always pair it with a cautious `confidence_label` and disclaimer.
2. Use common plant disease names only (e.g., 'Tomato leaf mold', 'Gray mold', 'Early blight'). Do NOT append unverified Latin or scientific pathogen binomial names (such as genus/species in parentheses).
3. Never claim a causal pathogen is confirmed from a photograph or farmer description alone; laboratory or extension specialist confirmation is required.
4. Do NOT invent unverified chemical pesticide/fungicide dosages or spray schedules.
5. Account explicitly for the crop growth stage (e.g., Seedling, Vegetative, Flowering, Fruiting).
6. Include realistic alternative explanations (nutrient deficiency, environmental stress, pest damage) where relevant.
7. Write all user-facing values in the requested output language (English or Telugu), while keeping JSON keys exact and keeping the mandatory disclaimer phrase inside `assessment`.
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


def _clean_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(x).strip() for x in value if str(x or "").strip()]


def _parse_confidence_percent(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        num = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    if 0 <= num <= 100:
        return num
    return None


def _parse_bool(value: Any, *, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        cleaned = value.strip().lower()
        if cleaned in {"true", "1", "yes", "y"}:
            return True
        if cleaned in {"false", "0", "no", "n", ""}:
            return False
        return default
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def _parse_treatment_schedule(value: Any, *, default_note: str) -> TreatmentSchedule:
    if not isinstance(value, dict):
        return TreatmentSchedule(spray_effective=False, spray_note=default_note, options=[])
    raw_options = value.get("options")
    options: list[TreatmentScheduleOption] = []
    if isinstance(raw_options, list):
        for item in raw_options:
            if not isinstance(item, dict):
                continue
            purpose = _strip_parenthetical_scientific_names(str(item.get("purpose") or "").strip())
            rec_input = _strip_parenthetical_scientific_names(
                str(item.get("recommended_input") or "").strip()
            )
            interval = _strip_parenthetical_scientific_names(
                str(item.get("duration_and_interval") or "").strip()
            )
            if purpose or rec_input or interval:
                options.append(
                    TreatmentScheduleOption(
                        purpose=purpose,
                        recommended_input=rec_input,
                        duration_and_interval=interval,
                    )
                )
    spray_note = _strip_parenthetical_scientific_names(
        str(value.get("spray_note") or default_note).strip()
    )
    return TreatmentSchedule(
        spray_effective=_parse_bool(value.get("spray_effective", False)),
        spray_note=spray_note or default_note,
        options=options,
    )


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
                disclaimer = ensure_assessment_disclaimer(note, language=lang)
                condition = "అవసరమైన సమాచారం లేదు" if lang == "te" else "Insufficient information"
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
                    assessment=disclaimer,
                    expert_consultation_note=default_expert,
                    model_used=None,
                    crop_name=crop,
                    condition_name=condition,
                    confidence_percent=None,
                    confidence_label="Uncertain",
                    severity="Unknown",
                    one_line_summary=note,
                    what_we_see=[],
                    immediate_actions=[note],
                    prevention_steps=[],
                    treatment_schedule=TreatmentSchedule(
                        spray_effective=False,
                        spray_note=default_expert,
                        options=[],
                    ),
                    technical_details=TechnicalDetails(
                        growth_stage_note="",
                        alternative_causes=[note],
                        disclaimer=disclaimer,
                    ),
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
                "Translate disease names, condition_name, one_line_summary, immediate_actions, prevention_steps, treatment_schedule notes/options, "
                "reasoning, growth stage notes, alternative explanations, assessment, and expert consultation note into Telugu "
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
                max_tokens=4096 if lang == "te" else 2400,
                json_mode=True,
            )
            parsed = extract_json_object(raw)

            possible_diseases = _parse_hypotheses(parsed.get("possible_diseases"))
            raw_inferred = str(
                parsed.get("inferred_disease")
                or parsed.get("condition_name")
                or (possible_diseases[0].name if possible_diseases else vision.possible_disease)
                or "Insufficient information"
            ).strip()
            inferred_disease = (
                _strip_parenthetical_scientific_names(raw_inferred) or "Insufficient information"
            )
            condition_name = (
                _strip_parenthetical_scientific_names(
                    str(parsed.get("condition_name") or inferred_disease).strip()
                )
                or inferred_disease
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
            final_assessment = ensure_assessment_disclaimer(assessment_text, language=lang)

            confidence_percent = _parse_confidence_percent(parsed.get("confidence_percent"))
            confidence_label = str(parsed.get("confidence_label") or "Uncertain").strip() or "Uncertain"
            severity = str(parsed.get("severity") or "Unknown").strip() or "Unknown"
            one_line_summary = _strip_parenthetical_scientific_names(
                str(parsed.get("one_line_summary") or "").strip()
            )
            if not one_line_summary:
                one_line_summary = (
                    f"{crop}: {condition_name} (possible, not confirmed)."
                    if lang == "en"
                    else f"{crop}: {condition_name} (సాధ్యమైన అంచనా మాత్రమే, నిర్ధారణ కాదు)."
                )

            immediate_actions = [
                _strip_parenthetical_scientific_names(item)
                for item in _clean_str_list(parsed.get("immediate_actions"))
            ]
            immediate_actions = [item for item in immediate_actions if item]

            prevention_steps = [
                _strip_parenthetical_scientific_names(item)
                for item in _clean_str_list(parsed.get("prevention_steps"))
            ]
            prevention_steps = [item for item in prevention_steps if item]

            treatment_schedule = _parse_treatment_schedule(
                parsed.get("treatment_schedule"),
                default_note=expert_note,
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
                assessment=final_assessment,
                expert_consultation_note=expert_note,
                model_used=self.settings.groq_llm_model,
                # Structured farmer-friendly fields
                crop_name=crop,
                condition_name=condition_name,
                confidence_percent=confidence_percent,
                confidence_label=confidence_label,
                severity=severity,
                one_line_summary=one_line_summary,
                what_we_see=list(observed.combined),
                immediate_actions=immediate_actions,
                prevention_steps=prevention_steps,
                treatment_schedule=treatment_schedule,
                technical_details=TechnicalDetails(
                    growth_stage_note=growth_stage_notes,
                    alternative_causes=alt_explanations,
                    disclaimer=final_assessment,
                ),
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
