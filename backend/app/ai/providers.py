"""
Provider-agnostic LLM wrapper that returns JSON matching a schema.

Providers are called over plain HTTPS (httpx) so the schema handling is
explicit and there is no SDK lock-in:

- gemini:    generateContent with a JSON response schema
- openai:    chat completions with a strict json_schema response format
- groq:      OpenAI-compatible endpoint, JSON mode + schema in the prompt
- anthropic: messages API with one forced tool whose input is the schema
- fake:      deterministic, offline; used by tests, CI and the E2E suite

Every provider's output is validated again with Pydantic by the caller, so a
provider that ignores the schema still cannot put bad data into a brief.
"""

from __future__ import annotations

import copy
import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.db.config import settings

DEFAULT_MODELS = {
    "gemini": "gemini-flash-latest",
    "openai": "gpt-4.1-mini",
    "groq": "llama-3.3-70b-versatile",
    "anthropic": "claude-haiku-4-5",
    "fake": "fake-heuristic-v1",
}

PROVIDERS = set(DEFAULT_MODELS)

# Overloaded, rate limited or temporarily failing: worth one more try.
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
RETRY_DELAY_SECONDS = 2.0

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """The provider failed or returned something unusable."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


@dataclass
class LLMResult:
    data: dict[str, Any]
    input_tokens: int | None = None
    output_tokens: int | None = None
    raw: dict[str, Any] = field(default_factory=dict)


def strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Inline $refs and make every object closed with all properties required.

    Gemini, OpenAI strict mode and Anthropic tools all accept this shape.
    """
    schema = copy.deepcopy(schema)
    defs = schema.pop("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return walk(copy.deepcopy(defs[node["$ref"].split("/")[-1]]))
            node = {k: walk(v) for k, v in node.items() if k not in ("default", "title")}
            if node.get("type") == "object":
                node["additionalProperties"] = False
                node["required"] = list(node.get("properties", {}))
            return node
        if isinstance(node, list):
            return [walk(x) for x in node]
        return node

    return walk(schema)


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    # Some models wrap JSON in a ```json fence despite instructions.
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.S)
    if fence:
        text = fence.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LLMError(f"model did not return valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise LLMError("model returned JSON that is not an object")
    return data


class Provider:
    name: str

    def __init__(self, model: str | None = None, timeout: float | None = None) -> None:
        self.model = model or DEFAULT_MODELS[self.name]
        self.timeout = timeout or settings.LLM_TIMEOUT_SECONDS

    def generate_json(self, system: str, user: str, schema: dict[str, Any]) -> LLMResult:
        raise NotImplementedError

    def _post(self, url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
        """POST with one retry (after a short pause) on overload, rate limit or timeout."""
        for attempt in range(2):
            try:
                return self._post_once(url, headers, body)
            except LLMError as exc:
                if not exc.retryable or attempt == 1:
                    raise
                logger.info("%s: retrying after %s", self.name, exc)
                time.sleep(RETRY_DELAY_SECONDS)
        raise LLMError(f"{self.name} request failed")  # pragma: no cover - loop always returns or raises

    def _post_once(self, url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
        try:
            resp = httpx.post(url, headers=headers, json=body, timeout=self.timeout)
        except httpx.TimeoutException as exc:
            raise LLMError(f"{self.name} request timed out", retryable=True) from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"{self.name} request failed: {exc.__class__.__name__}", retryable=True) from exc
        if resp.status_code >= 400:
            # Keep the provider's message (one line) but never echo request headers (API keys).
            detail = " ".join(resp.text.split())[:300]
            raise LLMError(
                f"{self.name} returned HTTP {resp.status_code}: {detail}",
                retryable=resp.status_code in RETRYABLE_STATUS,
            )
        return resp.json()


class GeminiProvider(Provider):
    name = "gemini"
    base_url = "https://generativelanguage.googleapis.com/v1beta"

    def generate_json(self, system: str, user: str, schema: dict[str, Any]) -> LLMResult:
        key = settings.GEMINI_API_KEY
        if not key:
            raise LLMError("GEMINI_API_KEY is not set")
        url = f"{self.base_url}/models/{self.model}:generateContent"
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        base = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
        }
        # Current REST shape first; the older field names as a fallback.
        configs = [
            {"responseFormat": {"text": {"mimeType": "APPLICATION_JSON", "schema": schema}}, "temperature": 0.2},
            {"responseMimeType": "application/json", "responseJsonSchema": schema, "temperature": 0.2},
        ]
        last_error: LLMError | None = None
        for config in configs:
            try:
                data = self._post(url, headers, {**base, "generationConfig": config})
                break
            except LLMError as exc:
                last_error = exc
                if "HTTP 400" not in str(exc):
                    raise
        else:
            raise last_error or LLMError("gemini request failed")

        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMError(f"gemini returned no candidates: {json.dumps(data)[:300]}")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        usage = data.get("usageMetadata", {})
        return LLMResult(
            data=_parse_json(text),
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
        )


class OpenAIProvider(Provider):
    name = "openai"
    url = "https://api.openai.com/v1/chat/completions"
    key_setting = "OPENAI_API_KEY"
    strict = True

    def generate_json(self, system: str, user: str, schema: dict[str, Any]) -> LLMResult:
        key = getattr(settings, self.key_setting)
        if not key:
            raise LLMError(f"{self.key_setting} is not set")
        if self.strict:
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": "brief_draft", "schema": schema, "strict": True},
            }
        else:
            response_format = {"type": "json_object"}
            user = f"{user}\n\nJSON schema to follow:\n{json.dumps(schema)}"
        body = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": response_format,
        }
        data = self._post(self.url, {"Authorization": f"Bearer {key}"}, body)
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError) as exc:
            raise LLMError("unexpected response shape") from exc
        usage = data.get("usage", {})
        return LLMResult(
            data=_parse_json(text),
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )


class GroqProvider(OpenAIProvider):
    name = "groq"
    url = "https://api.groq.com/openai/v1/chat/completions"
    key_setting = "GROQ_API_KEY"
    strict = False


class AnthropicProvider(Provider):
    name = "anthropic"
    url = "https://api.anthropic.com/v1/messages"

    def generate_json(self, system: str, user: str, schema: dict[str, Any]) -> LLMResult:
        key = settings.ANTHROPIC_API_KEY
        if not key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        body = {
            "model": self.model,
            "max_tokens": 2048,
            "temperature": 0.2,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "tools": [{"name": "save_brief", "description": "Save the drafted brief", "input_schema": schema}],
            "tool_choice": {"type": "tool", "name": "save_brief"},
        }
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        data = self._post(self.url, headers, body)
        for block in data.get("content", []):
            if block.get("type") == "tool_use":
                usage = data.get("usage", {})
                return LLMResult(
                    data=block.get("input") or {},
                    input_tokens=usage.get("input_tokens"),
                    output_tokens=usage.get("output_tokens"),
                )
        raise LLMError("anthropic response had no tool_use block")


_CHANNELS = [
    "Instagram", "Facebook", "YouTube", "LinkedIn", "Twitter", "X", "TikTok", "Email",
    "Newsletter", "Website", "Print", "Radio", "TV", "Billboard", "Outdoor", "WhatsApp", "Google Ads",
]


class FakeProvider(Provider):
    """Offline keyword heuristics. Deterministic, so tests and E2E runs are stable."""

    name = "fake"

    def generate_json(self, system: str, user: str, schema: dict[str, Any]) -> LLMResult:
        match = re.search(r"<<<CLIENT_MESSAGE\n(.*)\nCLIENT_MESSAGE>>>", user, re.S)
        text = match.group(1) if match else user
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]

        def first(*words: str) -> str:
            patterns = [
                re.compile(rf"\b{re.escape(w.strip())}\b" if w.strip().isalpha() else re.escape(w), re.I)
                for w in words
            ]
            for s in sentences:
                if any(p.search(s) for p in patterns):
                    return s
            return ""

        bullets = [re.sub(r"^[-*•]\s*", "", line).strip() for line in text.splitlines()
                   if re.match(r"^\s*[-*•]\s+", line)]
        channels = [c for c in _CHANNELS if re.search(rf"\b{re.escape(c)}\b", text, re.I)]
        draft = {
            "content": " ".join(sentences[:2]),
            "objectives": first("goal", "objective", "aim", "want to", "increase", "launch"),
            "target_audience": first("audience", "target", "customers", "aged", "millennials", "gen z"),
            "deliverables": bullets,
            "brand_guidelines": first("brand", "colour", "color", "font", "logo"),
            "messaging": first("message", "tone", "tagline"),
            "channels": channels,
            "special_instructions": first("must", "please ensure", "do not", "don't", "approval"),
            "timeline": first("deadline", "by ", "launch on", "weeks", "january", "february", "march",
                              "april", "may", "june", "july", "august", "september", "october",
                              "november", "december"),
            "budget_notes": first("budget", "₹", "rs.", "inr", "lakh", "crore", "$"),
        }
        evidence = [{"field": k, "quote": v} for k, v in draft.items() if isinstance(v, str) and v]
        evidence += [{"field": "deliverables", "quote": b} for b in bullets]
        evidence += [{"field": "channels", "quote": c} for c in channels]
        questions = []
        if not draft["budget_notes"]:
            questions.append("What budget range should we plan for?")
        if not draft["timeline"]:
            questions.append("When do you need the first deliverables?")
        draft["evidence"] = evidence
        draft["questions_for_client"] = questions
        return LLMResult(data=draft, input_tokens=None, output_tokens=None)


_CLASSES: dict[str, type[Provider]] = {
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
    "groq": GroqProvider,
    "anthropic": AnthropicProvider,
    "fake": FakeProvider,
}


def fallback_provider(primary: Provider) -> Provider | None:
    """Same provider with LLM_FALLBACK_MODEL, if one is set and differs from the main model."""
    model = settings.LLM_FALLBACK_MODEL
    if not model or model == primary.model:
        return None
    return type(primary)(model=model)


def configured_provider() -> Provider | None:
    """The provider from settings, or None when AI is switched off or has no key."""
    name = (settings.LLM_PROVIDER or "none").lower()
    if name not in _CLASSES:
        return None
    key_needed = {
        "gemini": settings.GEMINI_API_KEY,
        "openai": settings.OPENAI_API_KEY,
        "groq": settings.GROQ_API_KEY,
        "anthropic": settings.ANTHROPIC_API_KEY,
        "fake": "n/a",
    }[name]
    if not key_needed:
        return None
    return _CLASSES[name](model=settings.LLM_MODEL)
