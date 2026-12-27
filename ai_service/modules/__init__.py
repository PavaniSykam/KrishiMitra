"""KrishiMitra Phase 1 AI & RAG Service Modules (Modules 1, 2, 3, 4, and 8)."""

from .crop_health_monitor import (
    CropHealthMonitorService,
    compare_symptoms,
    infer_baseline_trend,
)
from .multimodal_analysis import MultimodalAnalysisService, build_observed_symptoms, parse_farmer_symptoms
from .rag_pipeline import (
    ExtractedPage,
    RAGAdvisorService,
    RagIndex,
    chunk_pages,
    chunk_text,
    extract_pages_from_directory,
    extract_pages_from_pdf,
    verify_citations,
)
from .report_payload import ReportService
from .vision_diagnosis import VisionDiagnosisService
from .voice_transcribe import AudioValidationError, VoiceService
from .weather_advisory import (
    OpenMeteoClient,
    WeatherAdvisoryService,
    WeatherLocationError,
    WeatherServiceError,
    detect_weather_risks,
)

__all__ = [
    "AudioValidationError",
    "CropHealthMonitorService",
    "compare_symptoms",
    "infer_baseline_trend",
    "ExtractedPage",
    "MultimodalAnalysisService",
    "RAGAdvisorService",
    "RagIndex",
    "ReportService",
    "VisionDiagnosisService",
    "OpenMeteoClient",
    "VoiceService",
    "WeatherAdvisoryService",
    "WeatherLocationError",
    "WeatherServiceError",
    "detect_weather_risks",
    "build_observed_symptoms",
    "chunk_pages",
    "chunk_text",
    "extract_pages_from_directory",
    "extract_pages_from_pdf",
    "parse_farmer_symptoms",
    "verify_citations",
]
