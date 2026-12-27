"""Module 6: Crop Health Monitoring and History (Symptom Comparison + Groq LLM Trend Analysis)."""

from __future__ import annotations

import logging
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
    CropHealthAnalysisRequest,
    CropHealthAnalysisResponse,
    DiagnosisHistoryEntry,
    HealthTrend,
    SymptomComparison,
    ensure_assessment_disclaimer,
)

logger = logging.getLogger(__name__)

_VALID_TRENDS: set[str] = {"improving", "stable", "worsening", "insufficient_history"}

_HEALTH_MONITOR_SYSTEM_PROMPT = """You are KrishiMitra's longitudinal crop health monitoring assistant.
You receive deterministic comparisons between a farmer's previous and current crop diagnosis records (observed symptoms, possible diseases, confidence, and timeline).

STRICT SAFETY & ACCURACY RULES:
1. NEVER invent symptoms, dates, or disease names not present in the provided records.
2. Clearly distinguish observed symptom changes (`new_symptoms`, `persistent_symptoms`, `resolved_symptoms`) from preliminary AI disease hypotheses.
3. NEVER claim a disease is confirmed or cured from images/history alone.
4. NEVER invent unsupported chemical dosages or pesticide schedules.
5. Set `trend` to one of: "improving", "stable", "worsening", or "insufficient_history".
6. Output ONLY a valid JSON object matching this exact schema:
{
  "trend": "improving" | "stable" | "worsening" | "insufficient_history",
  "ai_explanation": "2-3 concise sentences explaining how the crop's visible symptoms and condition have changed over time.",
  "recommended_actions": ["Practical monitoring or preventive step 1", "Step 2"],
  "expert_consultation_note": "Brief guidance on when to consult KVK or local Agricultural Officer"
}
7. Write all user-facing text in the requested output language (English or Telugu) while keeping JSON keys and `trend` value exact.
"""


def _dedupe_clean(items: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in items:
        text = str(raw or "").strip()
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    return cleaned


def compare_symptoms(
    previous: DiagnosisHistoryEntry,
    current: DiagnosisHistoryEntry,
) -> SymptomComparison:
    """Deterministically compare previous and current visible_symptoms and diseases."""
    prev_sym = _dedupe_clean(previous.visible_symptoms)
    curr_sym = _dedupe_clean(current.visible_symptoms)

    prev_keys = {s.lower(): s for s in prev_sym}
    curr_keys = {s.lower(): s for s in curr_sym}

    new_symptoms = [s for k, s in curr_keys.items() if k not in prev_keys]
    persistent_symptoms = [s for k, s in curr_keys.items() if k in prev_keys]
    resolved_symptoms = [s for k, s in prev_keys.items() if k not in curr_keys]

    prev_dis = _dedupe_clean(previous.possible_diseases)
    curr_dis = _dedupe_clean(current.possible_diseases)
    disease_changed = {d.lower() for d in prev_dis} != {d.lower() for d in curr_dis}

    conf_delta: float | None = None
    if previous.confidence is not None and current.confidence is not None:
        conf_delta = round(float(current.confidence) - float(previous.confidence), 4)

    return SymptomComparison(
        previous_recorded_at=previous.recorded_at,
        current_recorded_at=current.recorded_at,
        previous_symptoms=prev_sym,
        current_symptoms=curr_sym,
        new_symptoms=new_symptoms,
        persistent_symptoms=persistent_symptoms,
        resolved_symptoms=resolved_symptoms,
        previous_diseases=prev_dis,
        current_diseases=curr_dis,
        disease_changed=disease_changed,
        confidence_delta=conf_delta,
    )


def infer_baseline_trend(
    records: list[DiagnosisHistoryEntry],
    comparison: SymptomComparison | None,
) -> HealthTrend:
    """Compute deterministic baseline crop health trend from longitudinal records."""
    if len(records) < 2 or comparison is None:
        return "insufficient_history"

    new_cnt = len(comparison.new_symptoms)
    resolved_cnt = len(comparison.resolved_symptoms)
    curr_healthy = (
        len(comparison.current_symptoms) == 0
        or any(d.lower() == "healthy" for d in comparison.current_diseases)
    )

    if curr_healthy and (comparison.previous_symptoms or resolved_cnt > 0):
        return "improving"
    if resolved_cnt > new_cnt:
        return "improving"
    if new_cnt > resolved_cnt:
        return "worsening"
    if not comparison.previous_diseases and comparison.current_diseases:
        return "worsening"
    return "stable"


class CropHealthMonitorService:
    """Module 6 service for crop diagnosis timeline, symptom diffing, and AI trend analysis."""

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

    def analyze(self, request: CropHealthAnalysisRequest) -> CropHealthAnalysisResponse:
        """Compare previous vs current diagnosis records and generate AI trend analysis."""
        lang = normalize_language(request.preferred_language)
        lang_name = language_display_name(lang)
        default_expert = DEFAULT_EXPERT_NOTE_TE if lang == "te" else DEFAULT_EXPERT_NOTE_EN
        disclaimer = ensure_assessment_disclaimer(None, language=lang)

        sorted_records = sorted(request.records, key=lambda r: r.recorded_at)

        with self.obs.trace(
            "module6_crop_health_monitor",
            input_data={
                "crop": request.crop,
                "record_count": len(sorted_records),
                "language": lang,
            },
            tags=["krishimitra", "phase2", "module6", "health-monitor"],
        ) as trace_ctx:
            if len(sorted_records) < 2:
                msg = (
                    "నిపుణుల స్థాయి పోలికకు కనీసం రెండు పంట నిర్ధారణ రికార్డులు అవసరం. "
                    "కొన్ని రోజుల తర్వాత మళ్లీ ఫోటోను అప్‌లోడ్ చేసి మార్పులను ట్రాక్ చేయండి."
                    if lang == "te"
                    else "At least two diagnosis records are needed to compare symptoms and determine a crop health trend. Upload another checkup after a few days to track progression."
                )
                actions = (
                    [
                        "ప్రభావిత ఆకులను ప్రతి 3-5 రోజులకు ఒకసారి పరిశీలించండి.",
                        "మార్పులను పోల్చడానికి తదుపరి ఫోటోను స్పష్టమైన వెలుతురులో అప్‌లోడ్ చేయండి.",
                    ]
                    if lang == "te"
                    else [
                        "Inspect affected leaves every 3-5 days for new or spreading spots.",
                        "Upload a follow-up leaf photo in bright daylight to compare symptom progression.",
                    ]
                )
                response = CropHealthAnalysisResponse(
                    crop=request.crop.strip(),
                    language=lang,
                    trend="insufficient_history",
                    records_analyzed=len(sorted_records),
                    symptom_comparison=None,
                    timeline=sorted_records,
                    ai_explanation=msg,
                    recommended_actions=actions,
                    expert_consultation_note=default_expert,
                    disclaimer=disclaimer,
                    model_used=None,
                )
                trace_ctx["output"] = response.model_dump()
                return response

            previous = sorted_records[-2]
            current = sorted_records[-1]
            comparison = compare_symptoms(previous, current)
            baseline_trend = infer_baseline_trend(sorted_records, comparison)

            timeline_lines = "\n".join(
                f"- {r.recorded_at} | stage={r.growth_stage} | symptoms={r.visible_symptoms} | possible={r.possible_diseases}"
                for r in sorted_records[-5:]
            )
            user_prompt = (
                f"Output language: {lang_name} ({lang})\n"
                f"Crop: {request.crop}\n"
                f"Total records analyzed: {len(sorted_records)}\n"
                f"Deterministic baseline trend: {baseline_trend}\n\n"
                f"PREVIOUS vs CURRENT SYMPTOM COMPARISON:\n"
                f"- Previous ({comparison.previous_recorded_at}): {comparison.previous_symptoms}\n"
                f"- Current ({comparison.current_recorded_at}): {comparison.current_symptoms}\n"
                f"- New symptoms: {comparison.new_symptoms}\n"
                f"- Persistent symptoms: {comparison.persistent_symptoms}\n"
                f"- Resolved symptoms: {comparison.resolved_symptoms}\n"
                f"- Previous possible diseases: {comparison.previous_diseases}\n"
                f"- Current possible diseases: {comparison.current_diseases}\n"
                f"- Confidence delta: {comparison.confidence_delta}\n\n"
                f"RECENT TIMELINE:\n{timeline_lines}\n\n"
                "Generate the crop health trend analysis JSON."
            )

            raw_response = self.groq.chat_completion(
                model=self.settings.groq_llm_model,
                messages=[
                    {"role": "system", "content": _HEALTH_MONITOR_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=1024,
                json_mode=True,
            )
            parsed = extract_json_object(raw_response)

            raw_trend = str(parsed.get("trend") or "").strip().lower()
            final_trend: HealthTrend = (
                raw_trend if raw_trend in _VALID_TRENDS and raw_trend != "insufficient_history" else baseline_trend  # type: ignore[assignment]
            )

            actions = [
                str(x).strip()
                for x in (parsed.get("recommended_actions") or [])
                if str(x).strip()
            ]

            response = CropHealthAnalysisResponse(
                crop=request.crop.strip(),
                language=lang,
                trend=final_trend,
                records_analyzed=len(sorted_records),
                symptom_comparison=comparison,
                timeline=sorted_records,
                ai_explanation=str(parsed.get("ai_explanation") or "").strip(),
                recommended_actions=actions,
                expert_consultation_note=str(
                    parsed.get("expert_consultation_note") or default_expert
                ).strip(),
                disclaimer=disclaimer,
                model_used=self.settings.groq_llm_model,
            )
            trace_ctx["output"] = response.model_dump()
            trace_ctx["metadata"]["trend"] = final_trend
            return response
