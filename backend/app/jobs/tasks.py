"""Background job implementations.

Each task receives a fresh DB session as its first argument. The `run_job`
wrapper is the single entry point used both by RQ (as a dotted path) and by
the in-process fallback thread.
"""
import json
from datetime import datetime, timezone

from sqlalchemy import select

from ..database import SessionLocal
from ..models import Job, Thread, User


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _sync_task(db, user_id: int) -> dict:
    from ..ai import analyzer  # noqa: F401  (ensures import cycle safety)
    from ..gmail import service
    from .queue import enqueue

    user = db.get(User, user_id)
    if user is None:
        raise RuntimeError(f"User {user_id} not found")

    result = service.sync_user_mailbox(db, user)

    # Analyze threads that have no report yet, or new messages after the last report.
    threads = (
        db.query(Thread).filter(Thread.user_id == user.id).order_by(Thread.last_message_at.desc()).all()
    )
    queued = 0
    for thread in threads:
        if thread.analysis is None or thread.analysis.created_at < thread.last_message_at:
            enqueue(db, "analyze_thread", str(thread.id), "analyze", thread.id)
            queued += 1
    return {**result, "queued_analyses": queued}


def _analyze_task(db, thread_id: int) -> dict:
    from ..ai import analyzer

    thread = db.get(Thread, thread_id)
    if thread is None:
        raise RuntimeError(f"Thread {thread_id} not found")
    user = thread.user
    analysis = analyzer.analyze_thread(db, thread, user.email, user.display_name or user.email)
    return {
        "thread_id": thread_id,
        "priority": analysis.priority,
        "awaiting_response": analysis.awaiting_response,
        "action_items": json.loads(analysis.action_items_json or "[]"),
    }


def _reply_task(db, thread_id: int) -> dict:
    from ..ai import analyzer

    thread = db.get(Thread, thread_id)
    if thread is None:
        raise RuntimeError(f"Thread {thread_id} not found")
    user = thread.user
    response = analyzer.generate_reply(db, thread, user.email, user.display_name or user.email)
    return {"thread_id": thread_id, "response_id": response.id, "subject": response.subject}


TASKS = {
    "sync": _sync_task,
    "analyze": _analyze_task,
    "reply": _reply_task,
}


def run_job(job_id: int, task_name: str, *args) -> None:
    """Entry point for a single job (RQ or in-process)."""
    db = SessionLocal()
    job = db.get(Job, job_id)
    try:
        job.status = "running"
        job.started_at = utcnow()
        db.commit()

        fn = TASKS[task_name]
        result = fn(db, *args)

        job.status = "succeeded"
        job.result = json.dumps(result, default=str)[:4000]
        job.finished_at = utcnow()
        db.commit()
    except Exception as exc:  # noqa: BLE001 - surface any failure in the job row
        db.rollback()
        job = db.get(Job, job_id)
        job.status = "failed"
        job.error = str(exc)[:2000]
        job.finished_at = utcnow()
        db.commit()
    finally:
        db.close()
