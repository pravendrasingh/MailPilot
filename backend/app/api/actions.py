"""Action item approval endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ActionItem, Task, Thread, User
from ..schemas import ActionItemOut
from .auth import get_current_user

router = APIRouter(prefix="/api/actions", tags=["actions"])


@router.get("", response_model=list[ActionItemOut])
def list_actions(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    thread_ids = db.query(Thread.id).filter(Thread.user_id == user.id)
    query = db.query(ActionItem).filter(ActionItem.thread_id.in_(thread_ids))
    if status:
        query = query.filter(ActionItem.status == status)
    return query.order_by(ActionItem.created_at.desc()).all()


@router.post("/{action_id}/approve")
def approve_action(action_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Approve an action item: it becomes a tracked task."""
    item = db.get(ActionItem, action_id)
    if item is None or item.thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Action item not found")
    if item.status == "approved" and item.task:
        return {"ok": True, "task_id": item.task.id, "already": True}

    task = (
        db.query(Task).filter(Task.action_item_id == item.id).first()
        or Task(thread_id=item.thread_id)
    )
    task.title = item.text
    task.description = item.source
    task.due_date = item.due_date
    task.priority = item.thread.priority or "medium"
    task.status = "open"
    task.action_item_id = item.id
    item.status = "approved"
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"ok": True, "task_id": task.id}


@router.post("/{action_id}/dismiss")
def dismiss_action(action_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.get(ActionItem, action_id)
    if item is None or item.thread.user_id != user.id:
        raise HTTPException(status_code=404, detail="Action item not found")
    item.status = "dismissed"
    db.commit()
    return {"ok": True}
