"""Minimal local FastAPI entry point for testing KrishiMitra Phase 1 AI & RAG services.

This wrapper mounts the existing `ai_service.api_contract.create_router()` without
duplicating any AI module or API route. For production integration, Member 3 (Backend)
can mount `create_router()` directly inside the main backend FastAPI app.
"""

from __future__ import annotations

from fastapi import FastAPI

from ai_service.api_contract import create_router

app = FastAPI(
    title="KrishiMitra AI & RAG Service (Phase 1)",
    description="Minimal local FastAPI host for testing Phase 1 Modules 1, 2, 3, 4, and 8.",
    version="0.1.0",
)

app.include_router(create_router())


@app.get("/", tags=["Root"])
def read_root() -> dict[str, str]:
    """Return basic service status and interactive docs pointer."""
    return {
        "service": "KrishiMitra AI & RAG Service (Phase 1)",
        "status": "running",
        "docs": "/docs",
    }
