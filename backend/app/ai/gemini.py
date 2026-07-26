"""Google Gemini provider (``google-genai``).

Structured calls use Gemini's native JSON mode: a ``response_schema`` plus
``response_mime_type=application/json`` makes the model emit parseable JSON instead of
prose we would have to scrape. Thinking is disabled by default — the judge and replay
prompts are short and classification-shaped, and thinking tokens are billed.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

from app.ai import usage
from app.ai.base import LLMResponse
from app.ai.errors import LLMCallError, LLMNotConfigured
from app.ai.retry import call_with_retry, classify_provider_error
from app.config import Settings

logger = logging.getLogger("agentguard.ai")


def _build_client(settings: Settings) -> Any:
    api_key = settings.google_api_key.strip()
    if not api_key:
        raise LLMNotConfigured("GOOGLE_API_KEY is not set; LLM features are disabled.")
    try:
        from google import genai
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise LLMNotConfigured(
            "google-genai is not installed. Add it to backend/requirements.txt."
        ) from exc

    timeout_ms = max(1, settings.llm_request_timeout_s) * 1000
    try:
        from google.genai.types import HttpOptions

        return genai.Client(api_key=api_key, http_options=HttpOptions(timeout=timeout_ms))
    except Exception:  # noqa: BLE001 - older SDKs lack HttpOptions
        return genai.Client(api_key=api_key)


class GeminiProvider:
    """Async wrapper around the Gemini SDK's ``client.aio`` surface."""

    name = "gemini"

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client if client is not None else _build_client(settings)
        self.model = settings.gemini_model

    def supports_model(self, model: str) -> bool:
        return (model or "").strip().lower().startswith("gemini")

    async def generate_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict[str, Any],
        temperature: float | None = None,
        model: str | None = None,
    ) -> LLMResponse:
        config = self._config(system=system, temperature=temperature)
        config["response_mime_type"] = "application/json"
        config["response_schema"] = schema
        response = await self._generate(user=user, config=config, model=model)
        response.data = _parse_json(response.text)
        return response

    async def generate_text(
        self,
        *,
        system: str,
        user: str,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        model: str | None = None,
    ) -> LLMResponse:
        config = self._config(system=system, temperature=temperature)
        if max_output_tokens:
            config["max_output_tokens"] = max_output_tokens
        return await self._generate(user=user, config=config, model=model)

    def _config(self, *, system: str, temperature: float | None) -> dict[str, Any]:
        return {
            "system_instruction": system,
            "temperature": (
                self._settings.llm_temperature if temperature is None else temperature
            ),
            "thinking_config": {"thinking_budget": 0},
        }

    async def _generate(
        self, *, user: str, config: dict[str, Any], model: str | None = None
    ) -> LLMResponse:
        target = (model or self.model).strip() or self.model
        if not self.supports_model(target):
            raise LLMCallError(
                f"Model {target!r} is not served by the Gemini provider. "
                f"Use a gemini-* model or change AGENTGUARD_LLM_PROVIDER.",
                status_code=400,
            )
        contents = [{"role": "user", "parts": [{"text": user}]}]
        started = time.perf_counter()

        async def _call() -> Any:
            return await self._client.aio.models.generate_content(
                model=target, contents=contents, config=config
            )

        try:
            raw = await call_with_retry(_call, max_retries=self._settings.llm_max_retries)
        except Exception as exc:  # noqa: BLE001 - normalized for callers
            if _is_thinking_unsupported(exc) and "thinking_config" in config:
                # Some models reject an explicit thinking budget; retry without it.
                config.pop("thinking_config")
                raw = await call_with_retry(_call, max_retries=0)
            else:
                usage.record_error()
                status, message, _ = classify_provider_error(exc)
                logger.warning("Gemini call failed (%s): %s", status, exc)
                raise LLMCallError(message, status_code=status) from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        prompt_tokens, completion_tokens = _token_counts(raw)
        response = LLMResponse(
            text=_response_text(raw),
            model=target,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
        )
        usage.record_call(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=response.cost_usd,
        )
        return response


def _is_thinking_unsupported(exc: BaseException) -> bool:
    message = str(exc).lower()
    return "thinking" in message and ("not supported" in message or "invalid" in message)


def _response_text(raw: Any) -> str:
    text = getattr(raw, "text", None)
    if text:
        return text
    # An empty body usually means a safety block or a truncated candidate; the finish
    # reason is the only actionable detail, so surface it instead of a blank string.
    candidates = getattr(raw, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    feedback = getattr(raw, "prompt_feedback", None)
    raise LLMCallError(
        f"AI provider returned no content (finish_reason={reason}, feedback={feedback})."
    )


def _token_counts(raw: Any) -> tuple[int, int]:
    meta = getattr(raw, "usage_metadata", None)
    if meta is None:
        return 0, 0
    prompt = getattr(meta, "prompt_token_count", 0) or 0
    completion = getattr(meta, "candidates_token_count", 0) or 0
    thoughts = getattr(meta, "thoughts_token_count", 0) or 0
    return int(prompt), int(completion) + int(thoughts)


def _parse_json(text: str) -> dict[str, Any]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LLMCallError("AI provider returned malformed JSON.") from exc
    if not isinstance(data, dict):
        raise LLMCallError("AI provider returned JSON that is not an object.")
    return data
