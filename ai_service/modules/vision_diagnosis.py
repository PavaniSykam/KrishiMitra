"""Module 1: Crop Image Upload & Disease Identification Service (Groq Vision)."""

from __future__ import annotations

import logging
from typing import Any

from ..config import (
    DEFAULT_ASSESSMENT_DISCLAIMER_EN,
    Settings,
    get_settings,
)
from ..groq_client import GroqClientWrapper, extract_json_object
from ..image_utils import (
    ImageInput,
    encode_image_to_data_url,
    get_retake_prompt,
    validate_image_quality,
)
from ..language import language_display_name, normalize_language
from ..observability import ObservabilityClient
from ..schemas import VisionDiagnosisResponse, ensure_assessment_disclaimer

logger = logging.getLogger(__name__)

_VISION_SYSTEM_PROMPT = """You are an expert agricultural plant pathology assistant for KrishiMitra.
Inspect the uploaded crop/leaf image carefully and return ONLY a valid JSON object matching this exact schema:
{
  "crop": "Crop species name (e.g., Tomato, Chilli, Cotton, or Unknown)",
  "image_quality": "Acceptable" or "Poor",
  "visible_symptoms": ["Concise observed symptom 1", "Concise observed symptom 2"],
  "possible_disease": "Most plausible disease name, 'Healthy', or 'Unable to assess'",
  "alternative_diseases": ["Other plausible disease or abiotic stress"],
  "assessment": "Short cautious note explaining why this is only a visual possibility. MUST include the phrase: Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed.",
  "retake_prompt": null or "Helpful request for a clearer photo if image_quality is Poor"
}

Rules:
1. Report ONLY visually observable symptoms in `visible_symptoms` (colors, spots, rings, curling, wilting, lesions, powdery coating, holes). Do NOT put disease names inside `visible_symptoms`.
2. If the image is blurry, too dark, overexposed, far away, obstructed, or does not clearly show a plant leaf, set `image_quality` to "Poor", `possible_disease` to "Unable to assess", and provide a clear `retake_prompt`.
3. Never claim a confirmed diagnosis or invent numeric percentage probabilities.
4. Always include the exact sentence: "Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed." in `assessment`.
5. Use the requested output language for descriptive text while keeping JSON keys exact and `image_quality` strictly "Acceptable" or "Poor".
"""


class VisionDiagnosisService:
    """Identifies crop species, visible symptoms, and possible diseases from a leaf photo."""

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

    def verify_vision_access(self) -> dict[str, Any]:
        """Check Groq API access & configured vision model availability."""
        report = self.groq.verify_access()
        return {
            "api_accessible": report.api_accessible,
            "vision_model": report.vision_model,
            "vision_model_available": report.vision_model_available,
            "available_vision_candidates": report.available_vision_candidates,
            "error": report.error,
        }

    def diagnose(
        self,
        image_input: ImageInput,
        *,
        preferred_language: str = "en",
        crop_hint: str | None = None,
        skip_local_quality_check: bool = False,
    ) -> VisionDiagnosisResponse:
        """Validate a leaf image and run structured Groq Vision diagnosis."""
        lang = normalize_language(preferred_language)
        lang_name = language_display_name(lang)

        with self.obs.trace(
            "module1_vision_diagnosis",
            input_data={"language": lang, "crop_hint": crop_hint},
            tags=["krishimitra", "phase1", "module1", "vision"],
        ) as trace_ctx:
            quality_report, pil_img = validate_image_quality(
                image_input, settings=self.settings, language=lang
            )

            # Short-circuit corrupted/unusable or poor-quality images immediately
            if pil_img is None or (not skip_local_quality_check and not quality_report.is_acceptable):
                logger.info(
                    "Short-circuiting poor-quality image (issues=%s)", quality_report.issues
                )
                response = VisionDiagnosisResponse(
                    crop=crop_hint or "Unknown",
                    visible_symptoms=[],
                    possible_disease="Unable to assess",
                    assessment=ensure_assessment_disclaimer(
                        (
                            "Image quality is too poor for reliable visual assessment. "
                            f"{DEFAULT_ASSESSMENT_DISCLAIMER_EN}"
                        ),
                        language=lang,
                    ),
                    image_quality="Poor",
                    alternative_diseases=[],
                    retake_prompt=quality_report.retake_prompt or get_retake_prompt(lang),
                    quality_issues=quality_report.issues,
                    language=lang,
                    model_used=None,
                )
                trace_ctx["output"] = response.model_dump()
                trace_ctx["metadata"]["short_circuited_quality"] = True
                return response

            data_url = encode_image_to_data_url(pil_img)
            user_text = (
                f"Analyze this crop leaf image. Output language for descriptions: {lang_name}. "
                + (
                    f"Farmer crop hint (verify visually, do not blindly trust): {crop_hint}."
                    if crop_hint
                    else ""
                )
            )

            messages = [
                {"role": "system", "content": _VISION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ]

            raw = self.groq.chat_completion(
                model=self.settings.groq_vision_model,
                messages=messages,
                temperature=0.1,
                max_tokens=900,
                json_mode=True,
            )
            parsed = extract_json_object(raw)

            raw_quality = str(parsed.get("image_quality", "Acceptable")).strip().title()
            image_quality = "Poor" if raw_quality == "Poor" else "Acceptable"

            visible_symptoms = _clean_str_list(parsed.get("visible_symptoms"))
            alternative_diseases = _clean_str_list(parsed.get("alternative_diseases"))
            retake_prompt = parsed.get("retake_prompt")
            if image_quality == "Poor" and not retake_prompt:
                retake_prompt = get_retake_prompt(lang)
            elif image_quality == "Acceptable":
                retake_prompt = None

            crop = str(parsed.get("crop") or crop_hint or "Unknown").strip()
            possible_disease = str(parsed.get("possible_disease") or "Unable to assess").strip()
            if image_quality == "Poor" and possible_disease.lower() in {"", "unknown"}:
                possible_disease = "Unable to assess"

            response = VisionDiagnosisResponse(
                crop=crop,
                visible_symptoms=visible_symptoms,
                possible_disease=possible_disease,
                assessment=ensure_assessment_disclaimer(parsed.get("assessment"), language=lang),
                image_quality=image_quality,
                alternative_diseases=alternative_diseases,
                retake_prompt=str(retake_prompt).strip() if retake_prompt else None,
                quality_issues=quality_report.issues,
                language=lang,
                model_used=self.settings.groq_vision_model,
            )
            trace_ctx["model"] = self.settings.groq_vision_model
            trace_ctx["output"] = response.model_dump()
            return response


def _clean_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in value:
        text = str(item).strip()
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    return cleaned
