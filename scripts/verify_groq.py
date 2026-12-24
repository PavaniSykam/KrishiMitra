"""Verify Groq API connectivity and availability of Phase 1 models.

Usage:
    python scripts/verify_groq.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_service.groq_client import GroqClientWrapper


def main() -> int:
    wrapper = GroqClientWrapper()
    report = wrapper.verify_access()
    payload = {
        "api_accessible": report.api_accessible,
        "vision_model": report.vision_model,
        "vision_model_available": report.vision_model_available,
        "llm_model": report.llm_model,
        "llm_model_available": report.llm_model_available,
        "whisper_model": report.whisper_model,
        "whisper_model_available": report.whisper_model_available,
        "available_vision_candidates": report.available_vision_candidates,
        "error": report.error,
    }
    print(json.dumps(payload, indent=2))
    if not report.api_accessible:
        return 1
    if not (
        report.vision_model_available
        and report.llm_model_available
        and report.whisper_model_available
    ):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
