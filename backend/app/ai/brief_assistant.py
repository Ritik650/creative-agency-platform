"""
Brief assistant: client email -> structured brief draft.

Flow:
1. Call the configured LLM with the brief schema (structured output).
2. Validate with Pydantic; on failure retry once, telling the model what was wrong.
3. Check every evidence quote against the original text. Quotes that do not
   appear are dropped; filled fields without a verified quote are returned as
   `unverified_fields` so the UI can ask the user to check them.
4. Log the call (no message text) to llm_calls for cost and failure tracking.

The draft only pre-fills the form. Nothing is saved until the user submits it.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any

from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.prompts import PROMPT_VERSION, SYSTEM_PROMPT, user_prompt
from app.ai.providers import LLMError, Provider, fallback_provider, strict_schema
from app.ai.schemas import BRIEF_FIELDS, LIST_FIELDS, BriefDraft, BriefDraftResponse

logger = logging.getLogger(__name__)

SCHEMA = strict_schema(BriefDraft.model_json_schema())


def _normalise(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def check_evidence(draft: BriefDraft, source: str) -> tuple[BriefDraft, list[str], int]:
    """Keep only quotes found in the source; list filled fields that lack one."""
    haystack = _normalise(source)
    kept, dropped = [], 0
    for ev in draft.evidence:
        quote = _normalise(ev.quote)
        if quote and ev.field in BRIEF_FIELDS and quote in haystack:
            kept.append(ev)
        else:
            dropped += 1
    supported = {ev.field for ev in kept}
    unverified = []
    for name in BRIEF_FIELDS:
        value = getattr(draft, name)
        filled = bool(value) if name in LIST_FIELDS else bool(value.strip())
        # "content" is the model's own summary, so it is not expected to be a quote.
        if filled and name != "content" and name not in supported:
            unverified.append(name)
    return draft.model_copy(update={"evidence": kept}), unverified, dropped


def missing_fields(draft: BriefDraft) -> list[str]:
    out = []
    for name in BRIEF_FIELDS:
        value = getattr(draft, name)
        if (name in LIST_FIELDS and not value) or (name not in LIST_FIELDS and not value.strip()):
            out.append(name)
    return out


def _log_call(
    db: Session,
    *,
    user_id: str,
    provider: Provider,
    latency_ms: int,
    input_chars: int,
    success: bool,
    error: str | None,
    input_tokens: int | None,
    output_tokens: int | None,
) -> None:
    db.execute(
        text(
            """
            INSERT INTO llm_calls (user_id, purpose, provider, model, prompt_version, input_chars,
                                   latency_ms, input_tokens, output_tokens, success, error)
            VALUES (:user_id, 'brief_draft', :provider, :model, :prompt_version, :input_chars,
                    :latency_ms, :input_tokens, :output_tokens, :success, :error)
            """
        ),
        {
            "user_id": user_id,
            "provider": provider.name,
            "model": provider.model,
            "prompt_version": PROMPT_VERSION,
            "input_chars": input_chars,
            "latency_ms": latency_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "success": success,
            "error": (error or "")[:1000] or None,
        },
    )
    db.commit()


def calls_today(db: Session, user_id: str) -> int:
    return db.execute(
        text(
            """
            SELECT COUNT(*) FROM llm_calls
             WHERE user_id = :user_id AND created_at >= date_trunc('day', NOW())
            """
        ),
        {"user_id": user_id},
    ).scalar_one()


def draft_brief(db: Session, provider: Provider, source_text: str, user_id: str) -> BriefDraftResponse:
    start = time.monotonic()
    user_msg = user_prompt(source_text)
    tokens_in = tokens_out = None
    draft: BriefDraft | None = None
    error: str | None = None
    for attempt in range(2):
        try:
            result = provider.generate_json(SYSTEM_PROMPT, user_msg, SCHEMA)
            tokens_in, tokens_out = result.input_tokens, result.output_tokens
            draft = BriefDraft.model_validate(result.data)
            break
        except ValidationError as exc:
            error = f"schema validation failed: {exc.error_count()} errors"
            # One retry, telling the model exactly what was wrong.
            user_msg = (
                f"{user_prompt(source_text)}\n\nYour previous answer did not match the schema "
                f"({exc.errors()[:3]}). Return every field, using \"\" or [] when not stated."
            )
        except LLMError as exc:
            error = str(exc)
            backup = fallback_provider(provider) if exc.retryable else None
            if backup is None:
                break
            # Main model still overloaded or slow after its retry: switch model once.
            logger.warning("brief draft: %s failed (%s); trying %s", provider.model, exc, backup.model)
            provider = backup

    latency_ms = int((time.monotonic() - start) * 1000)
    _log_call(
        db,
        user_id=user_id,
        provider=provider,
        latency_ms=latency_ms,
        input_chars=len(source_text),
        success=draft is not None,
        error=None if draft is not None else error,
        input_tokens=tokens_in,
        output_tokens=tokens_out,
    )
    if draft is None:
        logger.warning("brief draft failed (%s): %s", provider.name, error)
        raise LLMError(error or "the model did not return a usable draft")

    draft, unverified, dropped = check_evidence(draft, source_text)
    return BriefDraftResponse(
        draft=draft,
        missing_fields=missing_fields(draft),
        unverified_fields=unverified,
        dropped_quotes=dropped,
        provider=provider.name,
        model=provider.model,
        prompt_version=PROMPT_VERSION,
        latency_ms=latency_ms,
    )


def schema_for_docs() -> dict[str, Any]:
    return SCHEMA
