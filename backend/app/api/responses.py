"""Suggested reply endpoints: generate, edit, approve & send."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..gmail import service
from ..jobs.queue import enqueue
from ..models import SuggestedResponse, Thread, User
from ..schemas import ReplyEditIn, SuggestedResponseOut
from .auth import get_current_user

router = APIRouter(prefix="/api", tags=["responses"])


def _latest_response(db: Session, thread: Thread) -> SuggestedResponse | None:
    return (
        db.query(SuggestedResponse)
        .filter(SuggestedResponse.thread_id == thread.id)
        .order_by(SuggestedResponse.created_at.desc())
        .first()
    )


@router.get("/threads/{thread_id}/reply", response_model=SuggestedResponseOut)
def get_reply(thread_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    thread = db.get(Thread, thread_id)
    if thread is None or thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Thread not found")
    response = _latest_response(db, thread)
    if response is None:
        raise HTTPException(status_code=404, detail="No suggested reply yet - generate one first")
    return response


@router.post("/threads/{thread_id}/reply/generate")
def generate_reply(thread_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    thread = db.get(Thread, thread_id)
    if thread is None or thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Thread not found")
    job = enqueue(db, "generate_reply", str(thread.id), "reply", thread.id)
    return {"job_id": job.id, "status": "queued"}


@router.put("/responses/{response_id}", response_model=SuggestedResponseOut)
def edit_reply(response_id: int, payload: ReplyEditIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response = db.get(SuggestedResponse, response_id)
    if response is None or response.thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Response not found")
    if response.status == "sent":
        raise HTTPException(status_code=400, detail="A sent response cannot be edited")
    response.subject = payload.subject
    response.body = payload.body
    db.commit()
    db.refresh(response)
    return response


@router.post("/responses/{response_id}/approve")
def approve_and_send(response_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Approve the draft: sends it via Gmail (or the mock mailbox)."""
    response = db.get(SuggestedResponse, response_id)
    if response is None or response.thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Response not found")
    if response.status == "sent":
        return {"ok": True, "already": True, "gmail_message_id": response.gmail_message_id}

    thread = response.thread
    message_id = service.send_reply(db, user, thread, response.subject, response.body)
    response.status = "sent"
    response.sent_at = datetime.now(timezone.utc)
    response.gmail_message_id = message_id or ""
    db.commit()
    return {"ok": True, "gmail_message_id": message_id or ""}
