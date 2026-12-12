"""Thread analysis engine: transcript building + AI calls + persistence."""
import json
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import ActionItem, Analysis, Message, SuggestedResponse, Task, Thread
from . import prompts
from .client import AIError, chat, extract_json

MAX_MESSAGES_IN_PROMPT = 40
MAX_CHARS_PER_MESSAGE = 1800


def build_transcript(messages: list[Message]) -> str:
    """Render messages as a compact, ordered transcript for the prompt."""
    parts = []
    for i, m in enumerate(messages, 1):
        body = m.body_text.strip()
        if len(body) > MAX_CHARS_PER_MESSAGE:
            body = body[:MAX_CHARS_PER_MESSAGE] + " …[truncated]"
        who = f"{m.from_name} <{m.from_email}>" if m.from_name else m.from_email
        parts.append(
            f"M{i} | {m.sent_at:%a %Y-%m-%d %H:%M} | From: {who}\n"
            f"To: {m.to_emails}\n"
            f"{body}"
        )
    return "\n\n---\n\n".join(parts)


def _messages_for_prompt(db: Session, thread: Thread) -> list[Message]:
    msgs = db.query(Message).filter(Message.thread_id == thread.id).order_by(Message.sent_at).all()
    if len(msgs) > MAX_MESSAGES_IN_PROMPT:
        # Keep the first message and the most recent ones - the tail carries the current state.
        msgs = [msgs[0]] + msgs[-(MAX_MESSAGES_IN_PROMPT - 1) :]
    return msgs


def analyze_thread(db: Session, thread: Thread, user_email: str, user_name: str) -> Analysis:
    """Run AI analysis on a thread and persist the intelligence report."""
    msgs = _messages_for_prompt(db, thread)
    transcript = build_transcript(msgs)
    today = date.today().isoformat()

    user_prompt = prompts.ANALYSIS_USER.format(
        owner_name=user_name,
        owner_email=user_email,
        today=today,
        subject=thread.subject,
        count=len(msgs),
        transcript=transcript,
    )

    raw = chat(
        [
            {"role": "system", "content": prompts.ANALYSIS_SYSTEM.format(owner_name=user_name, owner_email=user_email)},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=12000,
    )
    data = extract_json(raw)

    priority = str(data.get("priority", "medium")).lower()
    if priority not in ("critical", "high", "medium", "low"):
        priority = "medium"

    action_items = []
    for item in data.get("action_items") or []:
        if not isinstance(item, dict) or not str(item.get("text", "")).strip():
            continue
        action_items.append(
            {
                "text": str(item.get("text", "")).strip(),
                "owner": str(item.get("owner", "")).strip(),
                "due_date": str(item.get("due_date", "")).strip(),
                "source": str(item.get("source", "")).strip(),
            }
        )

    awaiting = bool(data.get("awaiting_response", False))

    analysis = (
        db.query(Analysis).filter(Analysis.thread_id == thread.id).first()
        or Analysis(thread_id=thread.id)
    )
    analysis.summary = str(data.get("summary", "")).strip()
    analysis.priority = priority
    analysis.urgency_reason = str(data.get("urgency_reason", "")).strip()
    analysis.awaiting_response = awaiting
    analysis.response_status = str(data.get("response_status", "")).strip() or (
        "Awaiting your response" if awaiting else "No response needed"
    )
    analysis.action_items_json = json.dumps(action_items, ensure_ascii=False)
    analysis.model = get_settings().ai_model
    analysis.raw = json.dumps(data, ensure_ascii=False)[:20000]
    db.add(analysis)

    # Replace stored action items with the fresh set (preserve nothing on re-analysis).
    # Detach any tasks that referenced the old items so they are not orphaned.
    old_ids = [
        a.id
        for a in db.query(ActionItem).filter(ActionItem.thread_id == thread.id).all()
    ]
    if old_ids:
        db.query(Task).filter(Task.action_item_id.in_(old_ids)).update(
            {"action_item_id": None}, synchronize_session=False
        )
        db.query(ActionItem).filter(ActionItem.id.in_(old_ids)).delete(synchronize_session=False)
    for item in action_items:
        db.add(
            ActionItem(
                thread_id=thread.id,
                text=item["text"],
                owner=item["owner"],
                due_date=item["due_date"],
                source=item["source"],
            )
        )

    # Keep thread-level intelligence fields in sync.
    thread.priority = priority
    thread.awaiting_response = awaiting

    db.commit()
    db.refresh(analysis)
    return analysis


def generate_reply(db: Session, thread: Thread, user_email: str, user_name: str) -> SuggestedResponse:
    """Draft a professional reply to the latest message in the thread."""
    msgs = _messages_for_prompt(db, thread)
    transcript = build_transcript(msgs)
    today = date.today().isoformat()

    latest_msg = msgs[-1] if msgs else None
    if latest_msg and latest_msg.from_name:
        first_name = latest_msg.from_name.split()[0]
    elif latest_msg and latest_msg.from_email:
        first_name = latest_msg.from_email.split("@")[0].split(".")[0].capitalize()
    else:
        first_name = "there"
    user_prompt = prompts.REPLY_USER.format(
        owner_name=user_name,
        owner_email=user_email,
        today=today,
        subject=thread.subject,
        count=len(msgs),
        transcript=transcript,
    )

    raw = chat(
        [
            {"role": "system", "content": prompts.REPLY_SYSTEM.format(first_name=first_name)},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=8000,
    )
    data = extract_json(raw)

    subject = str(data.get("subject") or "").strip()
    if not subject and latest_msg:
        subject = latest_msg.subject if latest_msg.subject.startswith("Re:") else f"Re: {latest_msg.subject or thread.subject}"

    response = (
        db.query(SuggestedResponse)
        .filter(SuggestedResponse.thread_id == thread.id)
        .order_by(SuggestedResponse.created_at.desc())
        .first()
    )
    if response is None:
        response = SuggestedResponse(thread_id=thread.id)

    response.subject = subject
    response.body = str(data.get("body", "")).strip()
    response.rationale = str(data.get("rationale", "")).strip()
    response.status = "draft"
    db.add(response)
    db.commit()
    db.refresh(response)
    return response


class AnalysisError(RuntimeError):
    pass


__all__ = ["analyze_thread", "generate_reply", "AIError", "AnalysisError", "build_transcript"]
