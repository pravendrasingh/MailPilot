"""Pydantic schemas for API requests/responses."""
import json
from datetime import datetime

from pydantic import BaseModel, Field


class MessageOut(BaseModel):
    id: int
    from_name: str
    from_email: str
    to_emails: str
    subject: str
    body_text: str
    sent_at: datetime
    is_from_me: bool

    class Config:
        from_attributes = True


class ActionItemOut(BaseModel):
    id: int
    thread_id: int
    text: str
    owner: str = ""
    due_date: str = ""
    status: str = "pending"
    source: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class TaskOut(BaseModel):
    id: int
    thread_id: int | None
    action_item_id: int | None
    title: str
    description: str = ""
    due_date: str = ""
    priority: str = "medium"
    status: str = "open"
    created_at: datetime
    completed_at: datetime | None

    class Config:
        from_attributes = True


class SuggestedResponseOut(BaseModel):
    id: int
    thread_id: int
    subject: str
    body: str
    rationale: str = ""
    status: str = "draft"
    created_at: datetime
    sent_at: datetime | None

    class Config:
        from_attributes = True


class AnalysisOut(BaseModel):
    id: int
    thread_id: int
    summary: str
    priority: str
    urgency_reason: str
    awaiting_response: bool
    response_status: str
    action_items: list[dict] = Field(default_factory=list)
    model: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class ThreadOut(BaseModel):
    id: int
    gmail_thread_id: str
    subject: str
    snippet: str
    participants: list[str] = Field(default_factory=list)
    message_count: int
    unread_count: int
    is_read: bool
    last_message_at: datetime
    priority: str
    awaiting_response: bool
    labels: list[str] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ThreadDetail(ThreadOut):
    messages: list[MessageOut] = Field(default_factory=list)
    analysis: AnalysisOut | None = None
    responses: list[SuggestedResponseOut] = Field(default_factory=list)
    action_items: list[ActionItemOut] = Field(default_factory=list)


class JobOut(BaseModel):
    id: int
    name: str
    ref_id: str
    status: str
    error: str = ""
    created_at: datetime
    finished_at: datetime | None

    class Config:
        from_attributes = True


class DashboardOut(BaseModel):
    generated_at: datetime
    counts: dict
    due_now: list[ActionItemOut] = Field(default_factory=list)
    awaiting_response_threads: list[ThreadOut] = Field(default_factory=list)
    high_priority_threads: list[ThreadOut] = Field(default_factory=list)
    open_tasks: list[TaskOut] = Field(default_factory=list)
    recent_jobs: list[JobOut] = Field(default_factory=list)


class AuthStatusOut(BaseModel):
    connected: bool
    mode: str  # "mock" | "real"
    email: str = ""
    display_name: str = ""
    authorize_url: str = ""


class ReplyEditIn(BaseModel):
    subject: str
    body: str


class TaskUpdateIn(BaseModel):
    status: str  # open|completed|dismissed


# ---------------------------------------------------------------------------
# Serializers (ORM -> API)
# ---------------------------------------------------------------------------

def _split(value: str) -> list[str]:
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def thread_out(t) -> ThreadOut:
    return ThreadOut(
        id=t.id,
        gmail_thread_id=t.gmail_thread_id,
        subject=t.subject,
        snippet=t.snippet,
        participants=_split(t.participants),
        message_count=t.message_count,
        unread_count=t.unread_count,
        is_read=t.is_read,
        last_message_at=t.last_message_at,
        priority=t.priority,
        awaiting_response=t.awaiting_response,
        labels=_split(t.labels),
    )


def thread_detail_out(t) -> ThreadDetail:
    base = thread_out(t).model_dump()
    detail = ThreadDetail(
        **base,
        messages=[MessageOut.model_validate(m) for m in t.messages],
        responses=[SuggestedResponseOut.model_validate(r) for r in t.responses],
        action_items=[ActionItemOut.model_validate(a) for a in t.action_items],
    )
    if t.analysis:
        analysis = AnalysisOut.model_validate(t.analysis)
        analysis.action_items = json.loads(t.analysis.action_items_json or "[]")
        detail.analysis = analysis
    return detail
