"""Optional FastAPI APIRouter contract for easy integration by Member 3 (Backend).

Mount inside the backend app with:
    from ai_service.api_contract import create_router
    app.include_router(create_router())
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from .groq_client import GroqClientWrapper, GroqConfigurationError
from .modules import (
    AudioValidationError,
    CropHealthMonitorService,
    MultimodalAnalysisService,
    RAGAdvisorService,
    ReportService,
    VisionDiagnosisService,
    VoiceService,
    WeatherAdvisoryService,
    WeatherLocationError,
    WeatherServiceError,
)
from .modules.voice_transcribe import VoiceServiceError
from .schemas import (
    CropHealthAnalysisRequest,
    CropHealthAnalysisResponse,
    DiagnosisReport,
    MultimodalAnalysisRequest,
    MultimodalAnalysisResponse,
    RAGAdvisoryResponse,
    VisionDiagnosisResponse,
    VoiceAdvisoryResponse,
    VoiceTranscriptionResponse,
    WeatherAdvisoryRequest,
    WeatherAdvisoryResponse,
)


logger = logging.getLogger(__name__)

_KB_UNAVAILABLE_DETAIL = (
    "Knowledge base index is not available. Please contact the administrator."
)


def _map_groq_http_error(exc: Exception, service_label: str) -> HTTPException | None:
    """Map upstream Groq/network errors into safe HTTPException responses.

    Logs only the service label and exception class name — never raw provider
    error text, request payloads, or API keys.
    """
    if isinstance(exc, GroqConfigurationError):
        logger.warning("%s failed (error_type=%s)", service_label, type(exc).__name__)
        return HTTPException(
            status_code=503,
            detail=f"{service_label} service is currently unavailable.",
        )
    if isinstance(exc, (TimeoutError, ConnectionError)):
        logger.warning("%s failed (error_type=%s)", service_label, type(exc).__name__)
        return HTTPException(
            status_code=503,
            detail=f"{service_label} service is temporarily unavailable. Please try again later.",
        )

    try:
        from groq import (  # type: ignore[import-not-found]
            APIConnectionError,
            APIStatusError,
            APITimeoutError,
            AuthenticationError,
            BadRequestError,
            PermissionDeniedError,
            RateLimitError,
        )
    except ImportError:  # pragma: no cover
        return None

    if isinstance(exc, (AuthenticationError, PermissionDeniedError)):
        logger.warning("%s failed (error_type=%s)", service_label, type(exc).__name__)
        return HTTPException(
            status_code=503,
            detail=f"{service_label} service is currently unavailable.",
        )
    if isinstance(exc, (RateLimitError, APITimeoutError, APIConnectionError)):
        logger.warning("%s failed (error_type=%s)", service_label, type(exc).__name__)
        return HTTPException(
            status_code=503,
            detail=f"{service_label} service is temporarily unavailable. Please try again later.",
        )
    if isinstance(exc, BadRequestError):
        logger.warning("%s failed (error_type=%s)", service_label, type(exc).__name__)
        return HTTPException(
            status_code=502,
            detail=f"{service_label} request could not be processed.",
        )
    if isinstance(exc, APIStatusError):
        logger.warning("%s failed (error_type=%s)", service_label, type(exc).__name__)
        return HTTPException(
            status_code=502,
            detail=f"{service_label} service encountered an error. Please try again later.",
        )
    return None


class RAGQueryRequest(BaseModel):
    """JSON body for text-based RAG advisory queries."""

    query: str = Field(..., min_length=1)
    preferred_language: Optional[str] = Field(
        default=None,
        description="'en', 'te', 'English', 'Telugu', or omit/auto for auto-detect.",
    )
    top_k: Optional[int] = Field(default=None, ge=1, le=10)
    context_hint: Optional[str] = None


class ReportBuildRequest(BaseModel):
    """JSON body for assembling a Module 8 structured diagnosis report."""

    vision_output: Optional[VisionDiagnosisResponse] = None
    multimodal_output: Optional[MultimodalAnalysisResponse] = None
    rag_advisory: Optional[RAGAdvisoryResponse] = None
    farmer_symptoms: str = ""
    growth_stage: Optional[str] = None
    preferred_language: Optional[str] = None


def create_router(
    *,
    prefix: str = "/api/v1/ai",
    vision_service: VisionDiagnosisService | None = None,
    multimodal_service: MultimodalAnalysisService | None = None,
    rag_advisor: RAGAdvisorService | None = None,
    voice_service: VoiceService | None = None,
    report_service: ReportService | None = None,
    weather_service: WeatherAdvisoryService | None = None,
    health_monitor_service: CropHealthMonitorService | None = None,
):
    """Create a FastAPI APIRouter wired to KrishiMitra Phase 1 AI & RAG services."""
    groq = GroqClientWrapper()
    vision = vision_service or VisionDiagnosisService(groq_client=groq)
    multimodal = multimodal_service or MultimodalAnalysisService(groq_client=groq)
    rag = rag_advisor or RAGAdvisorService(groq_client=groq)
    voice = voice_service or VoiceService(groq_client=groq, rag_advisor=rag)
    reports = report_service or ReportService()
    weather = weather_service or WeatherAdvisoryService(groq_client=groq, rag_advisor=rag)
    health_monitor = health_monitor_service or CropHealthMonitorService(groq_client=groq)

    router = APIRouter(prefix=prefix, tags=["KrishiMitra AI & RAG (Phase 1)"])

    @router.get("/health")
    def health_check() -> dict:
        report = groq.verify_access()
        return {
            "status": "ok" if report.api_accessible else "degraded",
            "groq_api_accessible": report.api_accessible,
            "vision_model": report.vision_model,
            "vision_model_available": report.vision_model_available,
            "llm_model": report.llm_model,
            "llm_model_available": report.llm_model_available,
            "whisper_model": report.whisper_model,
            "whisper_model_available": report.whisper_model_available,
            "error": None if report.api_accessible else "Groq API is currently unavailable.",
        }

    @router.post("/vision/diagnose", response_model=VisionDiagnosisResponse)
    async def diagnose_image(
        file: UploadFile = File(...),
        preferred_language: str = Form("en"),
        crop_hint: Optional[str] = Form(None),
    ) -> VisionDiagnosisResponse:
        content = await file.read()
        try:
            return vision.diagnose(
                content,
                preferred_language=preferred_language,
                crop_hint=crop_hint,
            )
        except (ValueError, json.JSONDecodeError) as exc:
            logger.warning("Vision diagnosis returned invalid JSON (error_type=%s)", type(exc).__name__)
            raise HTTPException(
                status_code=502,
                detail="Vision diagnosis returned an invalid response. Please try again.",
            ) from None
        except Exception as exc:
            mapped = _map_groq_http_error(exc, "Vision diagnosis")
            if mapped is not None:
                raise mapped from None
            raise

    @router.post("/multimodal/analyze", response_model=MultimodalAnalysisResponse)
    def analyze_multimodal(payload: MultimodalAnalysisRequest) -> MultimodalAnalysisResponse:
        try:
            return multimodal.analyze(payload)
        except (ValueError, json.JSONDecodeError) as exc:
            logger.warning(
                "Multimodal analysis returned invalid JSON (error_type=%s)", type(exc).__name__
            )
            raise HTTPException(
                status_code=502,
                detail="Multimodal analysis returned an invalid response. Please try again.",
            ) from None
        except Exception as exc:
            mapped = _map_groq_http_error(exc, "Multimodal analysis")
            if mapped is not None:
                raise mapped from None
            raise

    @router.post("/rag/advise", response_model=RAGAdvisoryResponse)
    def rag_advise(payload: RAGQueryRequest) -> RAGAdvisoryResponse:
        try:
            return rag.advise(
                payload.query,
                preferred_language=payload.preferred_language,
                top_k=payload.top_k,
                context_hint=payload.context_hint,
            )
        except FileNotFoundError as exc:
            logger.warning("RAG index unavailable (error_type=%s)", type(exc).__name__)
            raise HTTPException(status_code=503, detail=_KB_UNAVAILABLE_DETAIL) from None
        except Exception as exc:
            mapped = _map_groq_http_error(exc, "RAG advisory")
            if mapped is not None:
                raise mapped from None
            raise

    @router.post("/voice/transcribe", response_model=VoiceTranscriptionResponse)
    async def transcribe_voice(
        file: UploadFile = File(...),
        language_hint: Optional[str] = Form(None),
    ) -> VoiceTranscriptionResponse:
        content = await file.read()
        try:
            return voice.transcribe(
                content,
                file_name=file.filename or "audio.wav",
                language_hint=language_hint,
            )
        except AudioValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except VoiceServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    @router.post("/voice/advise", response_model=VoiceAdvisoryResponse)
    async def voice_advise(
        file: UploadFile = File(...),
        preferred_language: Optional[str] = Form(None),
        context_hint: Optional[str] = Form(None),
        top_k: Optional[int] = Form(None),
    ) -> VoiceAdvisoryResponse:
        content = await file.read()
        try:
            return voice.transcribe_and_advise(
                content,
                file_name=file.filename or "audio.wav",
                preferred_language=preferred_language,
                context_hint=context_hint,
                top_k=top_k,
            )
        except AudioValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except VoiceServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            logger.warning("RAG index unavailable (error_type=%s)", type(exc).__name__)
            raise HTTPException(status_code=503, detail=_KB_UNAVAILABLE_DETAIL) from None
        except Exception as exc:
            mapped = _map_groq_http_error(exc, "RAG advisory")
            if mapped is not None:
                raise mapped from None
            raise

    @router.post("/report/build", response_model=DiagnosisReport)
    def build_report(payload: ReportBuildRequest) -> DiagnosisReport:
        try:
            return reports.build_report(
                vision_output=payload.vision_output,
                multimodal_output=payload.multimodal_output,
                rag_advisory=payload.rag_advisory,
                farmer_symptoms=payload.farmer_symptoms,
                growth_stage=payload.growth_stage,
                preferred_language=payload.preferred_language,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


    @router.post("/weather/advise", response_model=WeatherAdvisoryResponse)
    def weather_advise(payload: WeatherAdvisoryRequest) -> WeatherAdvisoryResponse:
        try:
            return weather.advise(payload)
        except WeatherLocationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except WeatherServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
        except (ValueError, json.JSONDecodeError) as exc:
            logger.warning("Weather advisory returned invalid JSON (error_type=%s)", type(exc).__name__)
            raise HTTPException(
                status_code=502,
                detail="Weather advisory returned an invalid response. Please try again.",
            ) from None
        except Exception as exc:
            mapped = _map_groq_http_error(exc, "Weather advisory")
            if mapped is not None:
                raise mapped from None
            raise


    @router.post("/health-monitor/analyze", response_model=CropHealthAnalysisResponse)
    def health_monitor_analyze(payload: CropHealthAnalysisRequest) -> CropHealthAnalysisResponse:
        try:
            return health_monitor.analyze(payload)
        except (ValueError, json.JSONDecodeError) as exc:
            logger.warning(
                "Crop health monitor returned invalid JSON (error_type=%s)", type(exc).__name__
            )
            raise HTTPException(
                status_code=502,
                detail="Crop health monitor returned an invalid response. Please try again.",
            ) from None
        except Exception as exc:
            mapped = _map_groq_http_error(exc, "Crop health monitor")
            if mapped is not None:
                raise mapped from None
            raise

    return router
