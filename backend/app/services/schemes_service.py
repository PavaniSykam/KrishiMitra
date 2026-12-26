from app.schemas.phase2 import SchemesChatRequest, SchemesChatResponse


async def ask_government_schemes(request: SchemesChatRequest) -> SchemesChatResponse:
    """Handle government schemes advisory questions.

    TODO (Member 1 - Kusuma): Wire the real government schemes RAG service here once added
    to `ai_service/` (currently only the Phase 1 agriculture RAG pipeline exists in
    `ai_service/modules/rag_pipeline.py`).

    Needed from Member 1 before integration:
    - Exact module path and class/function name
    - Whether the callable is synchronous (`run_in_threadpool`) or asynchronous (`await`)
    - Exact input parameters and return schema (answer, language, sources)
    - Schemes knowledge base / FAISS index location
    """
    lang = "te" if request.language.strip().lower() == "te" else "en"
    answer = (
        "ప్రభుత్వ పథకాల RAG సేవ ఇంకా ఇంటిగ్రేట్ చేయబడలేదు. ఖచ్చితమైన అర్హత లేదా సబ్సిడీ వివరాలను "
        "తప్పుగా చెప్పకుండా ఉండేందుకు ఈ ప్రతిస్పందన తాత్కాలిక స్టబ్ మాత్రమే."
        if lang == "te"
        else (
            "The government schemes RAG service has not been integrated yet. "
            "No eligibility rules, subsidy amounts, or benefits are generated in this stub response."
        )
    )
    return SchemesChatResponse(
        answer=answer,
        language=lang,
        sources=[],
        status="stub",
    )
