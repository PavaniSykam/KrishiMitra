"""Groq API client wrapper, model availability checker, and JSON helpers."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from .config import Settings, get_settings

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


class GroqConfigurationError(RuntimeError):
    """Raised when Groq API credentials or SDK are missing."""


@dataclass
class GroqAvailabilityReport:
    """Result of verifying Groq API access and required Phase 1 models."""

    api_accessible: bool
    vision_model: str
    vision_model_available: bool
    llm_model: str
    llm_model_available: bool
    whisper_model: str
    whisper_model_available: bool
    available_models: list[str] = field(default_factory=list)
    available_vision_candidates: list[str] = field(default_factory=list)
    error: str | None = None


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object from LLM output, tolerating markdown fences or preamble."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Model returned empty text instead of JSON.")
    text = raw_text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    fence_match = _JSON_FENCE_RE.search(text)
    if fence_match:
        parsed = json.loads(fence_match.group(1))
        if isinstance(parsed, dict):
            return parsed

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError(f"Could not extract a JSON object from model output: {text[:240]}")


class GroqClientWrapper:
    """Thin, testable wrapper around the official Groq Python client."""

    def __init__(self, settings: Settings | None = None, client: Any = None) -> None:
        self.settings = settings or get_settings()
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.settings.groq_api_key:
            raise GroqConfigurationError(
                "GROQ_API_KEY is not set. Add it to your .env file or environment variables."
            )
        try:
            from groq import Groq  # type: ignore[import-not-found]
        except ImportError as exc:
            raise GroqConfigurationError(
                "The 'groq' package is not installed. Run: pip install groq"
            ) from exc
        self._client = Groq(
            api_key=self.settings.groq_api_key,
            timeout=self.settings.groq_timeout_seconds,
        )
        return self._client

    def list_models(self) -> list[str]:
        """Return sorted list of model IDs accessible to the configured Groq API key."""
        client = self._get_client()
        response = client.models.list()
        data = getattr(response, "data", []) or []
        return sorted(str(getattr(m, "id", "")) for m in data if getattr(m, "id", None))

    def verify_access(self) -> GroqAvailabilityReport:
        """Verify Groq API connectivity and availability of vision, LLM, and Whisper models."""
        try:
            models = self.list_models()
        except Exception as exc:
            return GroqAvailabilityReport(
                api_accessible=False,
                vision_model=self.settings.groq_vision_model,
                vision_model_available=False,
                llm_model=self.settings.groq_llm_model,
                llm_model_available=False,
                whisper_model=self.settings.groq_whisper_model,
                whisper_model_available=False,
                error=f"{type(exc).__name__}: {exc}",
            )

        vision_candidates = [
            m
            for m in models
            if any(
                token in m.lower()
                for token in (
                    "vision",
                    "qwen3.8-27b",
                    "llama-4-scout",
                    "llama-4-maverick",
                    "llava",
                )
            )
        ]
        return GroqAvailabilityReport(
            api_accessible=True,
            vision_model=self.settings.groq_vision_model,
            vision_model_available=self.settings.groq_vision_model in models,
            llm_model=self.settings.groq_llm_model,
            llm_model_available=self.settings.groq_llm_model in models,
            whisper_model=self.settings.groq_whisper_model,
            whisper_model_available=self.settings.groq_whisper_model in models,
            available_models=models,
            available_vision_candidates=vision_candidates,
        )

    @retry(
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        reraise=True,
    )
    def chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        json_mode: bool = True,
    ) -> str:
        """Execute a Groq chat completion and return the assistant message content."""
        client = self._get_client()
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        completion = client.chat.completions.create(**kwargs)
        content = completion.choices[0].message.content
        return content or ""

    @retry(
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        reraise=True,
    )
    def transcribe_audio(
        self,
        *,
        file_name: str,
        audio_bytes: bytes,
        model: str | None = None,
        language: str | None = None,
        prompt: str | None = None,
    ) -> dict[str, Any]:
        """Transcribe audio using Groq Whisper and return verbose transcription metadata."""
        client = self._get_client()
        kwargs: dict[str, Any] = {
            "file": (file_name, audio_bytes),
            "model": model or self.settings.groq_whisper_model,
            "response_format": "verbose_json",
            "temperature": 0.0,
        }
        if language:
            kwargs["language"] = language
        if prompt:
            kwargs["prompt"] = prompt

        result = client.audio.transcriptions.create(**kwargs)
        if isinstance(result, dict):
            return result
        if hasattr(result, "model_dump"):
            return result.model_dump()
        return {
            "text": getattr(result, "text", ""),
            "language": getattr(result, "language", None),
            "duration": getattr(result, "duration", None),
        }
