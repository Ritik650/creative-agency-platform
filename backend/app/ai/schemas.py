"""Schemas for the AI brief assistant."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

# Text fields of a brief version, in form order. Keep in sync with brief_versions.
TEXT_FIELDS = [
    "content",
    "objectives",
    "target_audience",
    "brand_guidelines",
    "messaging",
    "special_instructions",
    "timeline",
    "budget_notes",
]
LIST_FIELDS = ["deliverables", "channels"]
BRIEF_FIELDS = TEXT_FIELDS[:3] + ["deliverables"] + TEXT_FIELDS[3:5] + ["channels"] + TEXT_FIELDS[5:]


class Evidence(BaseModel):
    field: str = Field(description="Which brief field this quote supports")
    quote: str = Field(description="Exact words copied from the client's message")


class BriefDraft(BaseModel):
    """What the model must return. Empty string / empty list = not stated."""

    content: str = Field(description="2-4 sentence overview of the project in the agency's words")
    objectives: str = Field(description="Business or campaign goals the client stated")
    target_audience: str = Field(description="Who the work is for, as described by the client")
    deliverables: list[str] = Field(description="Concrete outputs requested, one per item")
    brand_guidelines: str = Field(description="Brand colours, tone, fonts or rules mentioned")
    messaging: str = Field(description="Key messages or tone the client wants")
    channels: list[str] = Field(description="Media or platforms mentioned (e.g. Instagram, YouTube)")
    special_instructions: str = Field(description="Constraints, approvals, do's and don'ts")
    timeline: str = Field(description="Dates or deadlines exactly as the client stated them")
    budget_notes: str = Field(description="Budget figures or limits exactly as stated")
    evidence: list[Evidence] = Field(description="Supporting quotes, at least one per filled field")
    questions_for_client: list[str] = Field(description="Short questions about what is missing or unclear")

    @field_validator("deliverables", "channels", "questions_for_client")
    @classmethod
    def _clean_list(cls, v: list[str]) -> list[str]:
        seen, out = set(), []
        for item in v:
            item = item.strip()
            if item and item.lower() not in seen:
                seen.add(item.lower())
                out.append(item[:300])
        return out[:20]


class BriefDraftRequest(BaseModel):
    text: str = Field(min_length=20, max_length=12000, description="The client's email or notes")
    project_id: str | None = None


class BriefDraftResponse(BaseModel):
    draft: BriefDraft
    missing_fields: list[str]
    unverified_fields: list[str]
    dropped_quotes: int
    provider: str
    model: str
    prompt_version: str
    latency_ms: int


class AIStatusResponse(BaseModel):
    enabled: bool
    provider: str
    model: str | None
    daily_limit: int
    used_today: int | None = None
