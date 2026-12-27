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
    TechnicalDetails,
    TreatmentSchedule,
    TreatmentScheduleOption,
    VisionDiagnosisResponse,
    ensure_assessment_disclaimer,
)

logger = logging.getLogger(__name__)


_MULTIMODAL_SYSTEM_PROMPT = """You are an agricultural crop diagnostic assistant for KrishiMitra.

You receive leaf image observations and farmer context (crop, symptoms,
growth stage, and preferred language).

Return concise, farmer-friendly JSON. Avoid long or repetitive paragraphs.

CRITICAL SEPARATION RULE:
- Observed symptoms (visible_symptoms / what_we_see) must come strictly
  from image observations and farmer descriptions.
- Disease names are AI inferences (inferred_disease, condition_name,
  possible_diseases).
- Never include disease inferences inside what_we_see.
- Never claim a disease is confirmed from a photograph alone.

Return ONLY a valid JSON object matching this structure:
{
  "crop_name": "Crop name",
  "condition_name": "Farmer-friendly condition name",
  "inferred_disease": "Possible condition or Insufficient information",
  "confidence_percent": null,
  "confidence_label": "Uncertain | Low | Moderate | High",
  "severity": "Unknown | Mild | Moderate | Severe",
  "one_line_summary": "One short sentence explaining the preliminary assessment.",
  "what_we_see": [
    "Short observed symptom 1",
    "Short observed symptom 2"
  ],
  "immediate_actions": [
    "Remove affected plant parts where appropriate.",
    "Monitor nearby plants for additional symptoms."
  ],
  "prevention_steps": [
    "Keep the field clean.",
    "Monitor plants regularly."
  ],
  "treatment_schedule": {
    "spray_effective": false,
    "spray_note": "Explain whether spraying can help this condition.",
    "options": []
  },
  "possible_diseases": [
    {
      "name": "Possible condition name",
      "likelihood": "Primary",
      "short_reason": "Brief explanation based on available observations."
    }
  ],
  "alternative_explanations": [
    "Nutrient deficiency",
    "Water stress"
  ],
  "growth_stage_notes": "Brief growth-stage advisory.",
  "technical_details": {
    "growth_stage_note": "Brief growth-stage advisory.",
    "alternative_causes": [
      "Nutrient deficiency",
      "Water stress"
    ],
    "disclaimer": "Preliminary AI assessment, not a laboratory confirmation."
  },
  "assessment": "Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed.",
  "expert_consultation_note": "Consult your local KVK or Agricultural Officer for confirmation."
}

Writing Rules:
1. Use simple, everyday farmer-friendly language.
2. Maximum 4 bullets per list.
3. Keep each bullet concise and avoid repeating symptoms.
4. Use plain text only. Do not use Markdown bold markers.
5. Set spray_effective to false when spraying cannot cure the established condition.
6. Never invent chemical names, pesticide doses, spray counts, or intervals.
7. Recommend chemical treatment only when supported by reliable agricultural evidence.
8. Ask farmers to confirm chemical choices, doses, and schedules with KVK
   or an Agricultural Officer and the product label.
9. Do not recommend spraying when evidence is insufficient.
10. Output all text values in the requested language (en or te).
11. Keep JSON keys exact.
12. Retain the mandatory assessment disclaimer.
13. Set confidence_percent to null unless a validated, calibrated estimate is available.
14. Use Uncertain when evidence is insufficient.
15. Use Unknown when severity cannot be assessed.
16. Do not append unverified Latin binomial names in parentheses.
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
    """Remove unsupported parenthetical Latin binomial/trinomial names."""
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


_DOC_REFUSAL_RE = re.compile(
    r"(?:provided\s+documents?\s+(?:do|does)\s+not\s+contain|not\s+covered\s+in\s+(?:the\s+)?(?:provided|available)\s+documents?|no\s+specific\s+information\s+(?:found|available)\s+in\s+(?:the\s+)?documents?|అందుబాటులో\s+ఉన్న\s+పత్రాలలో.*సమాచారం\s+లేదు)",
    re.IGNORECASE,
)

_DEFAULT_PREVENTION_STEPS_EN: list[str] = [
    "**Remove** and destroy infected leaves or plant parts away from the field.",
    "**Rotate** crops with non-host plants next season to break disease cycles.",
    "**Space** plants properly and clear field drainage to reduce excess humidity.",
    "**Use** healthy, disease-free seed or resistant varieties recommended by local KVK.",
]

_DEFAULT_PREVENTION_STEPS_TE: list[str] = [
    "**తొలగించండి** — తెగులు సోకిన ఆకులు లేదా మొక్క భాగాలను పొలం నుండి దూరంగా నాశనం చేయండి.",
    "**పంట మార్పిడి** — వచ్చే సీజన్‌లో ఇతర పంటలతో మార్పిడి చేసి తెగులు చక్రాన్ని ఆపండి.",
    "**దూరం & డ్రైనేజీ** — మొక్కల మధ్య సరైన దూరం ఉంచి, నీరు నిలవకుండా చూడండి.",
    "**మంచి విత్తనాలు** — స్థానిక KVK సూచించిన ఆరోగ్యకరమైన లేదా నిరోధక రకాలను వాడండి.",
]


def _filter_doc_refusals(items: list[str]) -> list[str]:
    return [item for item in items if item and not _DOC_REFUSAL_RE.search(item)]


def _clean_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []

    return [str(x).strip() for x in value if str(x or "").strip()]


_ALLOWED_CONFIDENCE_LABELS: dict[str, str] = {
    "uncertain": "Uncertain",
    "low": "Low",
    "moderate": "Moderate",
    "high": "High",
}


def _normalize_confidence_label(value: Any) -> str:
    cleaned = str(value or "").strip().lower()
    return _ALLOWED_CONFIDENCE_LABELS.get(cleaned, "Uncertain")


_ALLOWED_SEVERITIES: dict[str, str] = {
    "unknown": "Unknown",
    "mild": "Mild",
    "moderate": "Moderate",
    "severe": "Severe",
}


def _normalize_severity(value: Any) -> str:
    cleaned = str(value or "").strip().lower()
    return _ALLOWED_SEVERITIES.get(cleaned, "Unknown")


def _parse_confidence_percent(value: Any) -> int | None:
    """Parse a numeric percentage when supplied by a trusted calibrated source."""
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


_CHEMICAL_TERMS_RE = re.compile(
    r"(?:\b(?:"
    r"fungicide|pesticide|insecticide|bactericide|acaricide|herbicide|nematicide|"
    r"mancozeb|carbendazim|chlorothalonil|azoxystrobin|tebuconazole|hexaconazole|"
    r"propiconazole|copper\s+oxychloride|imidacloprid|thiamethoxam|spinosad|"
    r"acephate|profenofos|cypermethrin|lambda[-\s]?cyhalothrin|metalaxyl|"
    r"dimethomorph|captan|thiram|chlorpyrifos|monocrotophos|endosulfan|"
    r"fipronil|emamectin|chemical\s+spray|foliar\s+spray"
    r")\b|రసాయన|శిలీంధ్రనాశని|పురుగుమందు|పిచికారీ)",
    re.IGNORECASE,
)

_PRESCRIPTIVE_DOSE_OR_SPRAY_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:%|ppm|kg|g|gm|ml|l|litre|liter|litres|liters)\s*(?:/\s*(?:ha|l|litre|liter|acre))?)"
    r"|(?:\b\d+(?:\s*[-–]\s*\d+)?\s*(?:sprays?|applications?)\b)"
    r"|(?:\b\d+(?:\s*[-–]\s*\d+)?\s*days?\s+apart\b)",
    re.IGNORECASE,
)

_CULTURAL_PRACTICE_RE = re.compile(
    r"(?:\b(?:"
    r"prun(?:e|ing)|sanit(?:ation|ize)|hygiene|drainage|spacing|airflow|"
    r"inspect(?:ion|ing)?|monitor(?:ing)?|remov(?:e|ing)|destroy|burn|bury|"
    r"crop\s+rotation|rotate|resistant|tolerant|mulch(?:ing)?|weed(?:ing)?|"
    r"root\s+zone|avoid\s+overhead|solarization|sticky\s+trap|pheromone\s+trap|hand[-\s]?pick"
    r")\b|కత్తిరించ|పారిశుధ్యం|నీరు\s+నిల్వ|దూరం|గమనించ|పరిశీలించ|తొలగించ|మార్పిడి)",
    re.IGNORECASE,
)

_HAS_EXPERT_RE = re.compile(
    r"(?:kvk|agricultural\s+officer|extension|వ్యవసాయ\s+అధికారి|నిపుణ)",
    re.IGNORECASE,
)
_HAS_DOSE_SCHEDULE_RE = re.compile(
    r"(?:dose|dosage|schedule|interval|మోతాదు|షెడ్యూల్|వ్యవధి)",
    re.IGNORECASE,
)
_HAS_LABEL_RE = re.compile(
    r"(?:product\s+label|label|లేబుల్)",
    re.IGNORECASE,
)

_CHEMICAL_INPUT_FALLBACK_EN = (
    "Consult your local KVK or Agricultural Officer and check the official product label "
    "before choosing or applying any chemical treatment."
)
_CHEMICAL_INPUT_FALLBACK_TE = (
    "ఏదైనా రసాయన మందును ఎంచుకునే లేదా వాడే ముందు దయచేసి మీ సమీప KVK లేదా "
    "వ్యవసాయ అధికారిని సంప్రదించి ఉత్పత్తి లేబుల్‌ను పరిశీలించండి."
)
_CHEMICAL_INTERVAL_FALLBACK_EN = "Confirm exact dose, spray count, and interval with KVK / Agricultural Officer."
_CHEMICAL_INTERVAL_FALLBACK_TE = "ఖచ్చితమైన మోతాదు, పిచికారీ సంఖ్య మరియు వ్యవధిని KVK / వ్యవసాయ అధికారితో నిర్ధారించుకోండి."

_SPRAY_NOTE_REMINDER_EN = (
    "Confirm chemical choice, dose, and schedule with your local KVK, Agricultural Officer, and product label before spraying."
)
_SPRAY_NOTE_REMINDER_TE = (
    "పిచికారీ చేసే ముందు రసాయన ఎంపిక, మోతాదు మరియు షెడ్యూల్‌ను మీ సమీప KVK, వ్యవసాయ అధికారి మరియు ఉత్పత్తి లేబుల్‌తో నిర్ధారించుకోండి."
)


_PRODUCT_OR_CHEMICAL_ACTION_RE = re.compile(
    r"(?:\b(?:"
    r"wp|ec|sc|sl|wg|wdg|df|sp|dp|gr|"
    r"spray|spraying|drench|drenching|fogging|apply|applying|mix|mixing|dilute|diluting|dose|dosage|"
    r"ultra|gold|super|max|plus|forte|power|extra|guard|shield|kill|blast|cure|booster|tonic|"
    r"trichoderma|neem\s+oil|azadirachtin|biocontrol|bio[-\s]?pesticide|bio[-\s]?fungicide"
    r")\b|\b[A-Za-z]+[-_]?\d+[A-Za-z]*\b)",
    re.IGNORECASE,
)
# Case-sensitive CamelCase check (e.g., ZetaGuard, CropShield) separate from IGNORECASE
_CAMELCASE_PRODUCT_RE = re.compile(r"\b[A-Z][a-z]+[A-Z][A-Za-z0-9]*\b")

_PURPOSE_FALLBACK_EN = "Treatment verification"
_PURPOSE_FALLBACK_TE = "చికిత్స నిర్ధారణ"


def _has_chemical_or_product_signal(text: str) -> bool:
    if not text:
        return False
    return bool(
        _CHEMICAL_TERMS_RE.search(text)
        or _PRESCRIPTIVE_DOSE_OR_SPRAY_RE.search(text)
        or _PRODUCT_OR_CHEMICAL_ACTION_RE.search(text)
        or _CAMELCASE_PRODUCT_RE.search(text)
    )


def _is_recognized_cultural_practice(purpose: str, rec_input: str, interval: str) -> bool:
    combined = f"{purpose} {rec_input} {interval}"
    if _has_chemical_or_product_signal(combined):
        return False
    primary_action = rec_input.strip() or purpose.strip()
    if not primary_action:
        return False
    return bool(_CULTURAL_PRACTICE_RE.search(primary_action))


def _has_complete_spray_reminders(note: str) -> bool:
    return bool(
        _HAS_EXPERT_RE.search(note)
        and _HAS_DOSE_SCHEDULE_RE.search(note)
        and _HAS_LABEL_RE.search(note)
    )


def _parse_treatment_schedule(
    value: Any,
    *,
    default_note: str,
    language: str = "en",
) -> TreatmentSchedule:
    if not isinstance(value, dict):
        return TreatmentSchedule(
            spray_effective=False,
            spray_note=default_note,
            options=[],
        )

    is_te = normalize_language(language) == "te"
    raw_options = value.get("options")
    cultural_options: list[TreatmentScheduleOption] = []
    referred_options: list[TreatmentScheduleOption] = []
    saw_chemical = False

    if isinstance(raw_options, list):
        for item in raw_options:
            if not isinstance(item, dict):
                continue

            purpose = _strip_parenthetical_scientific_names(
                str(item.get("purpose") or "").strip()
            )
            rec_input = _strip_parenthetical_scientific_names(
                str(item.get("recommended_input") or "").strip()
            )
            interval = _strip_parenthetical_scientific_names(
                str(item.get("duration_and_interval") or "").strip()
            )

            if not (purpose or rec_input or interval):
                continue

            if not _is_recognized_cultural_practice(purpose, rec_input, interval):
                saw_chemical = True
                safe_purpose = _PURPOSE_FALLBACK_TE if is_te else _PURPOSE_FALLBACK_EN
                referred_options.append(
                    TreatmentScheduleOption(
                        purpose=safe_purpose,
                        recommended_input=(
                            _CHEMICAL_INPUT_FALLBACK_TE if is_te else _CHEMICAL_INPUT_FALLBACK_EN
                        ),
                        duration_and_interval=(
                            _CHEMICAL_INTERVAL_FALLBACK_TE if is_te else _CHEMICAL_INTERVAL_FALLBACK_EN
                        ),
                    )
                )
            else:
                cultural_options.append(
                    TreatmentScheduleOption(
                        purpose=purpose,
                        recommended_input=rec_input,
                        duration_and_interval=interval,
                    )
                )

    options = (cultural_options + referred_options)[:4]
    spray_effective = _parse_bool(value.get("spray_effective", False))

    spray_note = _strip_parenthetical_scientific_names(
        str(value.get("spray_note") or default_note).strip()
    ) or default_note

    if (spray_effective or saw_chemical) and not _has_complete_spray_reminders(spray_note):
        reminder = _SPRAY_NOTE_REMINDER_TE if is_te else _SPRAY_NOTE_REMINDER_EN
        spray_note = f"{spray_note} {reminder}".strip()

    return TreatmentSchedule(
        spray_effective=spray_effective,
        spray_note=spray_note,
        options=options,
    )


def build_observed_symptoms(
    vision_output: VisionDiagnosisResponse,
    farmer_symptoms_text: str,
) -> ObservedSymptoms:
    """Build observed symptoms deterministically, never using LLM inferences."""
    from_image = [
        s.strip()
        for s in vision_output.visible_symptoms
        if s and s.strip()
    ]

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
    """Combines vision output with farmer context using Groq."""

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

    def analyze(
        self,
        request: MultimodalAnalysisRequest,
    ) -> MultimodalAnalysisResponse:
        """Run multimodal synthesis with strict symptom/inference separation."""
        vision = request.vision_output
        lang = normalize_language(request.preferred_language)
        lang_name = language_display_name(lang)

        crop = (request.crop_type or vision.crop or "Unknown").strip()
        growth_stage = (request.growth_stage or "Unknown").strip()

        observed = build_observed_symptoms(
            vision,
            request.farmer_symptoms,
        )

        default_expert = (
            DEFAULT_EXPERT_NOTE_TE
            if lang == "te"
            else DEFAULT_EXPERT_NOTE_EN
        )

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
                logger.info(
                    "Poor image and no farmer symptoms; returning safe fallback."
                )

                note = (
                    "చిత్రం స్పష్టంగా లేదు మరియు లక్షణాలు ఇవ్వబడలేదు. "
                    "దయచేసి స్పష్టమైన ఫోటోను అప్‌లోడ్ చేయండి లేదా లక్షణాలను వివరించండి."
                    if lang == "te"
                    else
                    "Image quality is poor and no farmer symptoms were provided. "
                    "Please upload a clearer leaf photo or describe the visible symptoms."
                )

                disclaimer = ensure_assessment_disclaimer(
                    note,
                    language=lang,
                )

                condition = (
                    "అవసరమైన సమాచారం లేదు"
                    if lang == "te"
                    else "Insufficient information"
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
                    assessment=disclaimer,
                    expert_consultation_note=default_expert,
                    model_used=None,
                    crop_name=crop,
                    condition_name=condition,
                    confidence_percent=None,
                    confidence_label="Uncertain",
                    severity="Unknown",
                    one_line_summary=note,
                    advisory_summary=note,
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
                "IMPORTANT: Write ALL user-facing JSON values strictly in "
                "natural, farmer-friendly Telugu script (తెలుగు), NOT English. "
                "Translate disease names, condition_name, one_line_summary, "
                "immediate_actions, prevention_steps, treatment_schedule notes "
                "and options, reasoning, growth stage notes, alternative "
                "explanations, assessment, and expert consultation note into "
                "Telugu. Keep JSON keys exact and retain the mandatory English "
                "disclaimer sentence in parentheses inside assessment."
                if lang == "te"
                else f"Output language: {lang_name}."
            )

            messages = [
                {
                    "role": "system",
                    "content": _MULTIMODAL_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": (
                        f"{lang_instruction}\n"
                        "Give concise, evidence-based observations and reasoning. "
                        "Do not invent unsupported treatments or confidence percentages.\n"
                        f"Structured context:\n"
                        f"{json.dumps(context_payload, ensure_ascii=False, indent=2)}"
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

            possible_diseases = _parse_hypotheses(
                parsed.get("possible_diseases")
            )

            raw_inferred = str(
                parsed.get("inferred_disease")
                or parsed.get("condition_name")
                or (
                    possible_diseases[0].name
                    if possible_diseases
                    else vision.possible_disease
                )
                or "Insufficient information"
            ).strip()

            inferred_disease = (
                _strip_parenthetical_scientific_names(raw_inferred)
                or "Insufficient information"
            )

            condition_name = (
                _strip_parenthetical_scientific_names(
                    str(
                        parsed.get("condition_name")
                        or inferred_disease
                    ).strip()
                )
                or inferred_disease
            )

            alt_explanations = [
                _strip_parenthetical_scientific_names(item)
                for item in _clean_str_list(
                    parsed.get("alternative_explanations")
                )
            ]

            alt_explanations = [
                item for item in alt_explanations if item
            ]

            growth_stage_notes = _strip_parenthetical_scientific_names(
                str(parsed.get("growth_stage_notes") or "").strip()
            )

            expert_note = str(
                parsed.get("expert_consultation_note")
                or default_expert
            ).strip()

            assessment_text = _strip_parenthetical_scientific_names(
                str(parsed.get("assessment") or "").strip()
            )

            final_assessment = ensure_assessment_disclaimer(
                assessment_text,
                language=lang,
            )

            # Model-generated confidence percentages are not calibrated.
            # Never expose unsupported numeric confidence estimates.
            confidence_percent = None

            confidence_label = _normalize_confidence_label(parsed.get("confidence_label"))

            severity = _normalize_severity(parsed.get("severity"))

            one_line_summary = _strip_parenthetical_scientific_names(
                str(parsed.get("one_line_summary") or "").strip()
            )

            if not one_line_summary:
                one_line_summary = (
                    f"{crop}: {condition_name} (possible, not confirmed)."
                    if lang == "en"
                    else
                    f"{crop}: {condition_name} (సాధ్యమైన అంచనా మాత్రమే, నిర్ధారణ కాదు)."
                )

            immediate_actions = [
                _strip_parenthetical_scientific_names(item)
                for item in _clean_str_list(
                    parsed.get("immediate_actions")
                )
            ]

            immediate_actions = _filter_doc_refusals([
                item for item in immediate_actions if item
            ])[:4]

            prevention_steps = [
                _strip_parenthetical_scientific_names(item)
                for item in _clean_str_list(
                    parsed.get("prevention_steps")
                )
            ]

            prevention_steps = _filter_doc_refusals([
                item for item in prevention_steps if item
            ])[:4]
            if not prevention_steps:
                prevention_steps = list(
                    _DEFAULT_PREVENTION_STEPS_TE if lang == "te" else _DEFAULT_PREVENTION_STEPS_EN
                )

            treatment_schedule = _parse_treatment_schedule(
                parsed.get("treatment_schedule"),
                default_note=expert_note,
                language=lang,
            )

            response = MultimodalAnalysisResponse(
                crop=crop,
                growth_stage=growth_stage,
                language=lang,
                image_quality=vision.image_quality,

                # Observed symptoms are deterministic and never overwritten.
                visible_symptoms=observed,

                inferred_disease=inferred_disease,
                possible_diseases=possible_diseases,
                alternative_explanations=alt_explanations,
                growth_stage_notes=growth_stage_notes,
                assessment=final_assessment,
                expert_consultation_note=expert_note,
                model_used=self.settings.groq_llm_model,

                # Structured farmer-friendly fields.
                crop_name=crop,
                condition_name=condition_name,
                confidence_percent=confidence_percent,
                confidence_label=confidence_label,
                severity=severity,
                one_line_summary=one_line_summary,
                advisory_summary=one_line_summary,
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
    """Parse possible disease hypotheses while preserving legacy fields."""
    if not isinstance(value, list):
        return []

    hypotheses: list[DiseaseHypothesis] = []

    for item in value:
        if isinstance(item, dict) and item.get("name"):
            cleaned_name = _strip_parenthetical_scientific_names(
                str(item["name"]).strip()
            )

            if not cleaned_name:
                continue

            raw_reason = str(
                item.get("short_reason")
                or item.get("reasoning")
                or ""
            ).strip()

            cleaned_reasoning = _strip_parenthetical_scientific_names(
                raw_reason
            )

            likelihood = "Primary" if len(hypotheses) == 0 else "Secondary"

            hypotheses.append(
                DiseaseHypothesis(
                    name=cleaned_name,
                    reasoning=cleaned_reasoning,
                    likelihood=likelihood,
                    short_reason=cleaned_reasoning,
                    matching_symptoms=_clean_str_list(
                        item.get("matching_symptoms")
                    ),
                    likelihood_note=str(
                        item.get("likelihood_note")
                        or (
                            "Possible, not confirmed. "
                            "Not a calibrated medical-style probability."
                        )
                    ).strip(),
                )
            )

        elif isinstance(item, str) and item.strip():
            cleaned_name = _strip_parenthetical_scientific_names(
                item.strip()
            )

            if cleaned_name:
                hypotheses.append(
                    DiseaseHypothesis(
                        name=cleaned_name,
                        reasoning="",
                        likelihood=(
                            "Primary" if len(hypotheses) == 0 else "Secondary"
                        ),
                        short_reason="",
                        matching_symptoms=[],
                    )
                )

    return hypotheses
