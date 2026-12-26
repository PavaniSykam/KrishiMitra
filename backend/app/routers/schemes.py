from fastapi import APIRouter

from app.schemas.phase2 import SchemesChatRequest, SchemesChatResponse
from app.services.schemes_service import ask_government_schemes

router = APIRouter(tags=["Schemes"])


@router.post("/schemes/chat", response_model=SchemesChatResponse)
async def schemes_chat(request: SchemesChatRequest) -> SchemesChatResponse:
    """Answer a government schemes question (currently stubbed pending Member 1 RAG module)."""
    return await ask_government_schemes(request)
