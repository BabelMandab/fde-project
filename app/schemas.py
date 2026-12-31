from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DemoEventRequest(BaseModel):
    event_type: str = Field(min_length=3, max_length=160)
    payload: dict[str, Any]
    external_event_id: str | None = Field(default=None, max_length=200)


class IntegrationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    provider: str = Field(min_length=2, max_length=80)


class TriageDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str = Field(min_length=2, max_length=80)
    priority: str = Field(pattern="^(low|medium|high|critical)$")
    summary: str = Field(min_length=3, max_length=500)
    rationale: str = Field(min_length=3, max_length=1000)
    recommended_action: str = Field(pattern="^(create_support_task|notify_billing_team|queue_for_manual_review)$")
    confidence: float = Field(ge=0.0, le=1.0)


class ApprovalRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)
