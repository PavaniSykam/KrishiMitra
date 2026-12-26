import json
import logging
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.concurrency import run_in_threadpool

from app.schemas.phase1 import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chat"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _ensure_project_root_on_path() -> None:
    """Allow importing root `ai_service` when Uvicorn runs from inside `backend/`."""
    root_str = str(PROJECT_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _normalize_crop_name(crop: str | None) -> str | None:
    if not crop or not crop.strip():
        return None
    cleaned = crop.strip().lower()
    return "chilli" if cleaned == "chili" else cleaned


def _run_rag_advisory(request: ChatRequest) -> ChatResponse:
    """Execute Module 3 RAG advisory from root `ai_service/`."""
    _ensure_project_root_on_path()

    # Lazy imports avoid loading FAISS/Groq dependencies during app startup.
    from ai_service.groq_client import GroqClientWrapper, GroqConfigurationError
    from ai_service.modules.rag_pipeline import RAGAdvisorService

    lang = "te" if request.language.strip().lower() == "te" else "en"
    normalized_crop = _normalize_crop_name(request.crop)

    try:
        groq_client = GroqClientWrapper()
        advisor = RAGAdvisorService(groq_client=groq_client)
        advisory = advisor.advise(
            request.question,
            preferred_language=lang,
            context_hint=request.disease_context,
            crop=normalized_crop,
        )
    except GroqConfigurationError as exc:
        logger.error("RAG advisory unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="RAG advisory service is not configured (missing GROQ_API_KEY).",
        ) from exc
    except FileNotFoundError as exc:
        logger.warning("RAG index unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Knowledge base index is not available. Please contact the administrator.",
        ) from exc

    sections: list[str] = []
    if advisory.explanation.strip():
        sections.append(advisory.explanation.strip())
    if advisory.preventive_advice:
        heading = "నివారణ సూచనలు:" if advisory.language == "te" else "Preventive advice:"
        bullets = "\n".join(f"- {item}" for item in advisory.preventive_advice)
        sections.append(f"{heading}\n{bullets}")
    if advisory.management_advice:
        heading = "నిర్వహణ సూచనలు:" if advisory.language == "te" else "Management advice:"
        bullets = "\n".join(f"- {item}" for item in advisory.management_advice)
        sections.append(f"{heading}\n{bullets}")

    answer = "\n\n".join(sections).strip() or (
        "ప్రస్తుత పత్రాలలో తగిన సమాచారం లభించలేదు."
        if advisory.language == "te"
        else "Insufficient grounded information was found in the current knowledge base."
    )

    sources = [
        f"{c.source_title} (p. {c.page_number})" if c.page_number else c.source_title
        for c in advisory.citations
    ]

    return ChatResponse(
        answer=answer,
        language=advisory.language,
        sources=sources,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_advisory(request: ChatRequest) -> ChatResponse:
    """Answer a farmer's advisory question using the grounded `ai_service` RAG pipeline."""
    try:
        return await run_in_threadpool(_run_rag_advisory, request)
    except HTTPException:
        raise
    except (ValueError, json.JSONDecodeError) as exc:
        detail = str(exc)
        if "GROQ_API_KEY" in detail:
            logger.error("RAG advisory unavailable: GROQ_API_KEY is not configured.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="RAG advisory service is not configured (missing GROQ_API_KEY).",
            ) from exc
        logger.warning("RAG advisory returned invalid output: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI advisory service returned an invalid response. Please try again.",
        ) from exc
    except Exception as exc:
        logger.exception("RAG advisory failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI advisory service failed. Please try again later.",
        ) from exc
