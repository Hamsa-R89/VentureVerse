"""Official Google Gen AI (Gemini) provider with structured Pydantic validation and bounded retries."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Generic, Protocol, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.exceptions import (
    AIProviderRateLimitError,
    AIProviderResponseError,
    AIProviderUnavailableError,
)

logger = logging.getLogger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

_PLACEHOLDER_MARKERS = ("placeholder", "your-gemini-api-key", "change_me", "changeme")


def resolve_gemini_wire_model(response_schema: type[BaseModel]) -> type[BaseModel]:
    """Return the Gemini-compatible wire Pydantic model for a domain output schema."""
    wire_cls = getattr(response_schema, "__gemini_wire_schema__", None)
    if wire_cls is not None and isinstance(wire_cls, type) and issubclass(wire_cls, BaseModel):
        return wire_cls
    return response_schema


def _strip_unsupported_gemini_schema_keys(node: Any, *, path: str = "$") -> Any:
    """Recursively remove `additionalProperties: false` and reject dynamic `additionalProperties`."""
    if isinstance(node, dict):
        cleaned: dict[str, Any] = {}
        for key, value in node.items():
            if key in ("additionalProperties", "additional_properties"):
                if value is False:
                    # Pydantic emits `additionalProperties: false` for ConfigDict(extra="forbid").
                    # Gemini Developer API does not support `additionalProperties` in responseSchema;
                    # strict extra-field rejection is still enforced locally by Pydantic validation.
                    continue
                raise ValueError(
                    f"Unsupported Gemini structured-output schema construct '{key}' at {path}. "
                    "Use an explicit list of structured key/value models instead of a dynamic dict."
                )
            cleaned[key] = _strip_unsupported_gemini_schema_keys(value, path=f"{path}.{key}")
        return cleaned
    if isinstance(node, list):
        return [_strip_unsupported_gemini_schema_keys(item, path=f"{path}[{idx}]") for idx, item in enumerate(node)]
    return node


def build_gemini_json_schema(response_schema: type[BaseModel]) -> dict[str, Any]:
    """Build a Gemini Developer API-compatible JSON Schema dict for a Pydantic response model."""
    wire_model = resolve_gemini_wire_model(response_schema)
    raw_schema = wire_model.model_json_schema()
    cleaned = _strip_unsupported_gemini_schema_keys(raw_schema)
    assert isinstance(cleaned, dict)
    return cleaned


def is_gemini_configured(settings: Settings) -> bool:
    """Return True only when a non-placeholder GEMINI_API_KEY is configured."""
    if settings.gemini_api_key is None:
        return False
    raw = settings.gemini_api_key.get_secret_value().strip()
    if len(raw) < 20:
        return False
    lowered = raw.lower()
    return not any(marker in lowered for marker in _PLACEHOLDER_MARKERS)


@dataclass(frozen=True)
class AIProviderResult(Generic[TModel]):
    """Validated structured output and execution telemetry from an AI provider call."""

    parsed: TModel
    raw_text: str
    model_name: str
    tokens_used: int | None
    latency_ms: int


class AIProvider(Protocol):
    """Protocol implemented by GeminiProvider (and clean test doubles in unit tests)."""

    def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[TModel],
    ) -> AIProviderResult[TModel]:
        """Generate and validate a structured Pydantic response."""
        ...


class GeminiProvider:
    """Production Gemini provider using the official google-genai Python SDK."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model_name = settings.gemini_model
        self._timeout_seconds = settings.gemini_timeout_seconds
        self._max_retries = settings.gemini_max_retries

    def _get_client(self) -> genai.Client:
        if not is_gemini_configured(self._settings):
            raise AIProviderUnavailableError(
                "Gemini AI provider is not configured. Set a valid GEMINI_API_KEY in backend/.env."
            )
        assert self._settings.gemini_api_key is not None
        timeout_ms = int(self._timeout_seconds * 1000)
        return genai.Client(
            api_key=self._settings.gemini_api_key.get_secret_value().strip(),
            http_options=genai_types.HttpOptions(timeout=timeout_ms),
        )

    def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[TModel],
    ) -> AIProviderResult[TModel]:
        """Call Gemini with structured JSON schema output, bounded retries, and Pydantic validation."""
        client = self._get_client()
        wire_model = resolve_gemini_wire_model(response_schema)
        gemini_schema = build_gemini_json_schema(response_schema)
        config = genai_types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=gemini_schema,
            temperature=0.2,
        )

        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            start = time.monotonic()
            try:
                response = client.models.generate_content(
                    model=self._model_name,
                    contents=user_prompt,
                    config=config,
                )
                latency_ms = int((time.monotonic() - start) * 1000)
                raw_text = (response.text or "").strip()
                if not raw_text:
                    raise AIProviderResponseError("Gemini returned an empty response body.")

                try:
                    wire_parsed = wire_model.model_validate_json(raw_text)
                    if wire_model is not response_schema:
                        to_domain = getattr(wire_parsed, "to_domain", None)
                        if not callable(to_domain):
                            raise AIProviderResponseError(
                                f"Wire schema '{wire_model.__name__}' is missing to_domain()."
                            )
                        domain_obj = to_domain()
                        parsed = (
                            domain_obj
                            if isinstance(domain_obj, response_schema)
                            else response_schema.model_validate(domain_obj)
                        )
                    else:
                        parsed = (
                            wire_parsed
                            if isinstance(wire_parsed, response_schema)
                            else response_schema.model_validate(wire_parsed)
                        )
                except ValidationError as exc:
                    logger.warning(
                        "Gemini structured output failed schema validation (model=%s, schema=%s)",
                        self._model_name,
                        response_schema.__name__,
                    )
                    raise AIProviderResponseError(
                        "Gemini returned a response that did not match the expected schema."
                    ) from exc

                usage = getattr(response, "usage_metadata", None)
                total_tokens = getattr(usage, "total_token_count", None) if usage is not None else None
                logger.info(
                    "Gemini call succeeded model=%s latency_ms=%s tokens=%s",
                    self._model_name,
                    latency_ms,
                    total_tokens,
                )
                return AIProviderResult(
                    parsed=parsed,
                    raw_text=raw_text,
                    model_name=self._model_name,
                    tokens_used=int(total_tokens) if isinstance(total_tokens, int) else None,
                    latency_ms=latency_ms,
                )
            except AIProviderResponseError:
                raise
            except genai_errors.APIError as exc:
                last_exc = exc
                code = getattr(exc, "code", None)
                is_rate_limit = code == 429
                is_transient = code in (429, 500, 502, 503, 504)
                logger.warning(
                    "Gemini APIError code=%s attempt=%d/%d",
                    code,
                    attempt + 1,
                    self._max_retries + 1,
                )
                if is_transient and attempt < self._max_retries:
                    time.sleep(min(2.0, 0.5 * (2**attempt)))
                    continue
                if is_rate_limit:
                    raise AIProviderRateLimitError() from exc
                raise AIProviderUnavailableError(
                    f"Gemini provider request failed (status={code})."
                ) from exc
            except (TimeoutError, ConnectionError) as exc:
                last_exc = exc
                logger.warning(
                    "Gemini transient network/timeout error (%s) attempt=%d/%d",
                    exc.__class__.__name__,
                    attempt + 1,
                    self._max_retries + 1,
                )
                if attempt < self._max_retries:
                    time.sleep(min(2.0, 0.5 * (2**attempt)))
                    continue
                raise AIProviderUnavailableError(
                    "Gemini provider request timed out or could not be reached."
                ) from exc
            except Exception as exc:
                logger.error("Unexpected Gemini provider error: %s", exc.__class__.__name__)
                raise AIProviderUnavailableError(
                    f"Gemini provider error ({exc.__class__.__name__})."
                ) from exc

        raise AIProviderUnavailableError("Gemini provider failed after retries.") from last_exc
