# Agriculture Knowledge Base (Phase 1)

Place **trusted agriculture PDF documents** in this folder before building the Phase 1 RAG index:
- ICAR (Indian Council of Agricultural Research) crop disease bulletins
- State Agricultural University (e.g., ANGRAU, PJTSAU, TNAU, UAS) extension guides
- Government of India / Ministry of Agriculture & Farmers Welfare crop protection guidelines

> **Strict Phase Gate:** Phase 2 (Government Schemes / Module 7) must NOT be added until Phase 1 is complete, tested, and merged into `main`.

## Building the Index

```powershell
# Optional: generate clearly marked sample Tomato, Chilli & Cotton PDFs for local testing
python scripts/generate_sample_pdfs.py

# Ingest all PDFs in this directory and save artifacts to ai_service/index_store/
python scripts/build_rag_index.py
```
