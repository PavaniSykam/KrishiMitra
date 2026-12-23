from fastapi import APIRouter

from app.schemas.phase1 import ChatRequest, ChatResponse

router = APIRouter(tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat_advisory(request: ChatRequest) -> ChatResponse:
    """Answer a farmer's advisory question using a Phase 1 stub response."""
    context_parts = []
    if request.crop:
        context_parts.append(f"crop: {request.crop}")
    if request.disease_context:
        context_parts.append(f"disease context: {request.disease_context}")
    context_suffix = f" ({', '.join(context_parts)})" if context_parts else ""

    # TODO: Replace stub response with Kusuma's FAISS + openai/gpt-oss-20b RAG service.
    return ChatResponse(
        answer=(
            f"Placeholder advisory response for your question: '{request.question}'"
            f"{context_suffix}. Grounded RAG answers will be available once the "
            "FAISS + openai/gpt-oss-20b service is integrated."
        ),
        language=request.language,
        sources=["KrishiMitra Phase 1 Stub"],
    )
