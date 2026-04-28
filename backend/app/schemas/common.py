from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app: str
    env: str


class ConversationResponse(BaseModel):
    id: UUID
    user_id: UUID
    status: str
    started_at: datetime
    completed_at: datetime | None


class TurnCreate(BaseModel):
    text: str


class TurnResponse(BaseModel):
    id: UUID
    role: str
    text: str
    audio_url: str | None
    latency_ms: dict
    created_at: datetime


class PlanResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    version: int
    content: dict
    created_at: datetime
