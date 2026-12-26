"""KrishiMitra Phase 1 AI & RAG services public facade."""

from .config import Settings, get_settings
from .groq_client import GroqAvailabilityReport, GroqClientWrapper, GroqConfigurationError
from .modules import (
    AudioValidationError,
    MultimodalAnalysisService,
    RAGAdvisorService,
    RagIndex,
    ReportService,
    VisionDiagnosisService,
    VoiceService,
)
from .observability import ObservabilityClient, observe_operation
from .schemas import (
    Citation,
    DiagnosisReport,
    DiseaseHypothesis,
    DocumentChunk,
    ImageQualityReport,
    MultimodalAnalysisRequest,
    MultimodalAnalysisResponse,
    ObservedSymptoms,
    RAGAdvisoryResponse,
    RetrievedChunk,
    VisionDiagnosisResponse,
    VoiceAdvisoryResponse,
    VoiceTranscriptionResponse,
)

__all__ = [
    "AudioValidationError",
    "Citation",
    "DiagnosisReport",
    "DiseaseHypothesis",
    "DocumentChunk",
    "GroqAvailabilityReport",
    "GroqClientWrapper",
    "GroqConfigurationError",
    "ImageQualityReport",
    "MultimodalAnalysisRequest",
    "MultimodalAnalysisResponse",
    "ObservabilityClient",
    "ObservedSymptoms",
    "RAGAdvisoryResponse",
    "RAGAdvisorService",
    "RagIndex",
    "ReportService",
    "RetrievedChunk",
    "Settings",
    "VisionDiagnosisResponse",
    "VisionDiagnosisService",
    "VoiceAdvisoryResponse",
    "VoiceService",
    "VoiceTranscriptionResponse",
    "get_settings",
    "observe_operation",
]
