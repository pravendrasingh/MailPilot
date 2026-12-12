"""Thread listing and detail endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..jobs.queue import enqueue
from ..models import Thread, User
from ..schemas import ThreadDetail, ThreadOut, thread_detail_out, thread_out
from .auth import get_current_user

router = APIRouter(prefix="/api/threads", tags=["threads"])


def _user_threads(db: Session, user: User):
    return db.query(Thread).filter(Thread.user_id == user.id)


@router.get("", response_model=list[ThreadOut])
def list_threads(
    priority: str | None = Query(default=None),
    awaiting_response: bool | None = Query(default=None),
    q: str | None = Query(default=None, description="Search in subject/snippet"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = _user_threads(db, user)
    if priority:
        query = query.filter(Thread.priority == priority)
    if awaiting_response is not None:
        query = query.filter(Thread.awaiting_response == awaiting_response)
    if q:
        like = f"%{q}%"
        query = query.filter(Thread.subject.ilike(like) | Thread.snippet.ilike(like))
    threads = query.order_by(Thread.last_message_at.desc()).all()
    return [thread_out(t) for t in threads]


@router.get("/{thread_id}", response_model=ThreadDetail)
def get_thread(thread_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    thread = (
        db.query(Thread)
        .options(joinedload(Thread.messages), joinedload(Thread.analysis),
                 joinedload(Thread.responses), joinedload(Thread.action_items))
        .filter(Thread.id == thread_id, Thread.user_id == user.id)
        .first()
    )
    if thread is None:
        raise HTTPException(status_code=404, detail="Thread not found")

    return thread_detail_out(thread)


@router.post("/{thread_id}/analyze")
def analyze_thread(thread_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    thread = db.get(Thread, thread_id)
    if thread is None or thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Thread not found")
    job = enqueue(db, "analyze_thread", str(thread.id), "analyze", thread.id)
    return {"job_id": job.id, "status": "queued"}
