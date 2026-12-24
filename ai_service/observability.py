"""Safe Langfuse observability wrapper for KrishiMitra AI services.

Gracefully acts as a no-op when Langfuse is not installed or keys are not set,
ensuring observability never blocks or crashes farmer-facing requests.
"""

from __future__ import annotations

import functools
import logging
import time
from contextlib import contextmanager
from typing import Any, Callable, Iterator, TypeVar

from .config import Settings, get_settings

logger = logging.getLogger(__name__)
F = TypeVar("F", bound=Callable[..., Any])


class ObservabilityClient:
    """Thin adapter over Langfuse SDK with zero-cost no-op fallback."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client: Any = None
        self.enabled: bool = False
        self._init_client()

    def _init_client(self) -> None:
        if not (self._settings.langfuse_public_key and self._settings.langfuse_secret_key):
            return
        try:
            from langfuse import Langfuse  # type: ignore[import-not-found]

            self._client = Langfuse(
                public_key=self._settings.langfuse_public_key,
                secret_key=self._settings.langfuse_secret_key,
                host=self._settings.langfuse_host,
            )
            self.enabled = True
            logger.info("Langfuse observability enabled (host=%s)", self._settings.langfuse_host)
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Langfuse unavailable; continuing without tracing: %s", exc)
            self._client = None
            self.enabled = False

    @contextmanager
    def trace(
        self,
        name: str,
        *,
        input_data: Any = None,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Context manager recording a trace/span when Langfuse is enabled.

        Callers may mutate the yielded dict with keys like ``output``, ``model``,
        or ``metadata`` to attach final results before exit.
        """
        payload: dict[str, Any] = {
            "output": None,
            "model": None,
            "metadata": dict(metadata or {}),
        }
        start = time.perf_counter()
        trace_obj: Any = None
        if self.enabled and self._client is not None:
            try:
                if hasattr(self._client, "trace"):
                    trace_obj = self._client.trace(
                        name=name,
                        input=input_data,
                        metadata=payload["metadata"],
                        tags=tags or ["krishimitra", "phase1"],
                    )
            except Exception as exc:
                logger.debug("Langfuse trace start failed: %s", exc)

        error_msg: str | None = None
        try:
            yield payload
        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            meta = dict(payload.get("metadata") or {})
            meta["latency_ms"] = latency_ms
            if payload.get("model"):
                meta["model"] = payload["model"]
            if error_msg:
                meta["error"] = error_msg
            if trace_obj is not None:
                try:
                    trace_obj.update(output=payload.get("output"), metadata=meta)
                except Exception as exc:
                    logger.debug("Langfuse trace update failed: %s", exc)

    def flush(self) -> None:
        """Flush buffered events if Langfuse is active."""
        if self.enabled and self._client is not None:
            try:
                self._client.flush()
            except Exception as exc:
                logger.debug("Langfuse flush failed: %s", exc)


_DEFAULT_OBS: ObservabilityClient | None = None


def get_observability_client() -> ObservabilityClient:
    """Return a shared ObservabilityClient (safe no-op when unconfigured)."""
    global _DEFAULT_OBS
    if _DEFAULT_OBS is None:
        _DEFAULT_OBS = ObservabilityClient()
    return _DEFAULT_OBS


def observe_operation(
    name: str,
    *,
    tags: list[str] | None = None,
) -> Callable[[F], F]:
    """Decorator that records a Langfuse trace when configured, or no-ops safely."""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            obs = get_observability_client()
            if not obs.enabled:
                return func(*args, **kwargs)
            with obs.trace(name, tags=tags or ["krishimitra", "phase1"]) as ctx:
                result = func(*args, **kwargs)
                ctx["output"] = (
                    result.model_dump(mode="json")
                    if hasattr(result, "model_dump")
                    else repr(result)[:500]
                )
                return result

        return wrapper  # type: ignore[return-value]

    return decorator
