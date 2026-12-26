"""Build the Phase 1 Agriculture RAG FAISS index from PDFs.

Usage:
    python scripts/build_rag_index.py
    python scripts/build_rag_index.py --kb-dir knowledge_base/agriculture --index-dir indexes/agriculture
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_service.config import get_settings
from ai_service.modules.rag_pipeline import RagIndex


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Build KrishiMitra TF-IDF + FAISS RAG index.")
    parser.add_argument(
        "--kb-dir",
        type=Path,
        default=settings.agriculture_kb_dir,
        help="Directory containing trusted agriculture PDF documents.",
    )
    parser.add_argument(
        "--index-dir",
        type=Path,
        default=settings.agriculture_index_dir,
        help="Output directory for persisted FAISS index and metadata.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=settings.rag_chunk_size,
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=settings.rag_chunk_overlap,
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=None,
        help="Glob pattern of PDF filenames to exclude (defaults to 'sample_*.pdf').",
    )
    args = parser.parse_args()

    exclude_patterns = tuple(args.exclude) if args.exclude is not None else ("sample_*.pdf",)
    rag_index = RagIndex.build_from_directory(
        args.kb_dir,
        knowledge_base="agriculture",
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        exclude_patterns=exclude_patterns,
    )
    saved_to = rag_index.save(args.index_dir)
    print(
        json.dumps(
            {
                "status": "built",
                "saved_to": str(saved_to),
                **rag_index.manifest,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
