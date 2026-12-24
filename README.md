# KrishiMitra

# KrishiMitra - AI & RAG Services (Member 1)

**Branch:** `feature/ai-rag-diagnosis`
**Current Scope:** **Phase 1 â€” Core MVP** (Modules 1, 2, 3, 4, and 8).
> **Strict Phase Gate:** Do **not** create Phase 2 files, routes, or logic (`knowledge_base/schemes/` or Module 7) until Phase 1 is complete, tested, and merged into `main`.

## Folder Structure (Phase 1 Only)

```text
krishimitra/
â”œâ”€â”€ ai_service/
â”‚   â”œâ”€â”€ __init__.py
â”‚   â”œâ”€â”€ config.py                 # Env-driven Settings (GROQ_*, RAG_*, LANGFUSE_*)
â”‚   â”œâ”€â”€ schemas.py                # Pydantic v2 integration contracts (M2/M3)
â”‚   â”œâ”€â”€ observability.py          # Safe Langfuse client + @observe_operation decorator
â”‚   â”œâ”€â”€ groq_client.py            # Groq wrapper, model availability check, JSON parser
â”‚   â”œâ”€â”€ language.py               # Telugu (te) / English (en) detection & query bridge
â”‚   â”œâ”€â”€ image_utils.py            # Image validation, blur/brightness screening, data URL
â”‚   â”œâ”€â”€ api_contract.py           # Optional FastAPI APIRouter for Member 3
â”‚   â”œâ”€â”€ modules/
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â”œâ”€â”€ vision_diagnosis.py   # Module 1: Leaf image diagnosis (Groq Vision)
â”‚   â”‚   â”œâ”€â”€ multimodal_analysis.py# Module 2: Vision + farmer context (gpt-oss-20b)
â”‚   â”‚   â”œâ”€â”€ rag_pipeline.py       # Module 3: PDF ingest, chunk, TF-IDF, FAISS, query
â”‚   â”‚   â”œâ”€â”€ voice_transcribe.py   # Module 4: Groq Whisper (whisper-large-v3, TE/EN)
â”‚   â”‚   â””â”€â”€ report_payload.py     # Module 8: Structured payload builder for PDF report
â”‚   â”œâ”€â”€ knowledge_base/
â”‚   â”‚   â””â”€â”€ agriculture/          # Trusted PDFs (ICAR, agricultural universities, govt)
â”‚   â”œâ”€â”€ index_store/              # Saved FAISS index + TF-IDF vectorizer + metadata (gitignored)
â”‚   â””â”€â”€ tests/
â”‚       â””â”€â”€ test_phase1.py        # Pytest suite covering all Phase 1 checklist items
â”œâ”€â”€ scripts/
â”‚   â”œâ”€â”€ verify_groq.py            # Verify Groq API access & model availability
â”‚   â”œâ”€â”€ generate_sample_pdfs.py   # Generate Tomato/Chilli/Cotton test PDFs
â”‚   â””â”€â”€ build_rag_index.py        # Build FAISS index in ai_service/index_store/
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ pyproject.toml
â””â”€â”€ .env.example
```

## Quick Start

1. **Create virtual environment & install dependencies**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables**
   ```powershell
   Copy-Item .env.example .env
   # Add GROQ_API_KEY (and optional LANGFUSE_* keys)
   ```

3. **Verify Groq API & configured models**
   ```powershell
   python scripts/verify_groq.py
   ```

4. **Generate sample PDFs (or add official ICAR/SAU PDFs) and build `ai_service/index_store/`**
   ```powershell
   python scripts/generate_sample_pdfs.py
   python scripts/build_rag_index.py
   ```

5. **Run Phase 1 test suite**
   ```powershell
   pytest -v
   ```

## Integration Notes

- **Member 3 (Backend):** Import services from `ai_service` or `ai_service.modules`, or mount `ai_service.api_contract.create_router()` in FastAPI.
- **Member 2 (Frontend):** All outputs return typed snake_case JSON with strict separation of `visible_symptoms` (observed facts) vs `inferred_disease` (AI assessment), bilingual support (`"en"` / `"te"`), and non-diagnostic disclaimers.

## Safety & Grounding Guarantees
- Module 1 & Module 2 always include: `"Possible, not confirmed. Not a calibrated medical-style probability; expert consultation may be needed."`
- Module 3 only returns citations verified against actually retrieved chunk IDs and falls back safely to recommending KVK / Agricultural Officer consultation when retrieval similarity is below `RAG_MIN_SCORE`.

