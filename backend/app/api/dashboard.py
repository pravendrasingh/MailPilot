"""Daily action dashboard, tasks, jobs, and sync trigger."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..jobs.queue import enqueue
from ..models import ActionItem, Job, Thread, Task, User
from ..schemas import (
    ActionItemOut,
    DashboardOut,
    JobOut,
    TaskOut,
    TaskUpdateIn,
    thread_out,
)
from .auth import get_current_user

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.post("/sync")
def trigger_sync(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = enqueue(db, "sync", str(user.id), "sync", user.id)
    return {"job_id": job.id, "status": "queued"}


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Job).order_by(Job.created_at.desc()).limit(30).all()


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    thread_ids = db.query(Thread.id).filter(Thread.user_id == user.id)
    query = db.query(Task).filter(Task.thread_id.in_(thread_ids))
    if status:
        query = query.filter(Task.status == status)
    return query.order_by(Task.created_at.desc()).all()


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdateIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.thread_id:
        thread = db.get(Thread, task.thread_id)
        if thread is None or thread.user_id != user.id:
            raise HTTPException(status_code=404, detail="Task not found")
    if payload.status not in ("open", "completed", "dismissed"):
        raise HTTPException(status_code=400, detail="Invalid status")
    task.status = payload.status
    task.completed_at = datetime.now(timezone.utc) if payload.status == "completed" else None
    db.commit()
    db.refresh(task)
    return task


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    threads = db.query(Thread).filter(Thread.user_id == user.id).all()
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    day_ago = now - timedelta(days=1)

    def _aware(v):
        if v is None:
            return None
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v

    counts = {
        "total_threads": len(threads),
        "awaiting_response": sum(1 for t in threads if t.awaiting_response),
        "critical": sum(1 for t in threads if t.priority == "critical"),
        "high": sum(1 for t in threads if t.priority == "high"),
        "medium": sum(1 for t in threads if t.priority == "medium"),
        "low": sum(1 for t in threads if t.priority == "low"),
        "unanalyzed": sum(1 for t in threads if t.priority == "unanalyzed"),
        "open_tasks": db.query(Task).filter(Task.thread_id.in_([t.id for t in threads]), Task.status == "open").count(),
        "pending_actions": db.query(ActionItem)
        .filter(ActionItem.thread_id.in_([t.id for t in threads]), ActionItem.status == "pending")
        .count(),
        "messages_last_24h": sum(
            1 for t in threads for m in t.messages if _aware(m.sent_at) is not None and _aware(m.sent_at) >= day_ago
        ),
    }

    # Action items due today or overdue (not dismissed).
    due_now = (
        db.query(ActionItem)
        .filter(ActionItem.thread_id.in_([t.id for t in threads]))
        .filter(ActionItem.status.in_(["pending", "approved"]))
        .filter(ActionItem.due_date != "")
        .all()
    )
    due_now = [a for a in due_now if a.due_date <= today]
    due_now.sort(key=lambda a: a.due_date)

    awaiting = [t for t in threads if t.awaiting_response]
    awaiting.sort(key=lambda t: t.last_message_at, reverse=True)

    high_priority = [t for t in threads if t.priority in ("critical", "high")]
    high_priority.sort(key=lambda t: (t.priority != "critical", -t.last_message_at.timestamp() if t.last_message_at else 0))

    open_tasks = (
        db.query(Task)
        .filter(Task.thread_id.in_([t.id for t in threads]), Task.status == "open")
        .order_by(Task.created_at.desc())
        .all()
    )

    recent_jobs = db.query(Job).order_by(Job.created_at.desc()).limit(8).all()

    return DashboardOut(
        generated_at=now,
        counts=counts,
        due_now=[ActionItemOut.model_validate(a) for a in due_now],
        awaiting_response_threads=[thread_out(t) for t in awaiting[:10]],
        high_priority_threads=[thread_out(t) for t in high_priority[:10]],
        open_tasks=open_tasks,
        recent_jobs=recent_jobs,
    )
