"""Auth / Gmail connection endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..gmail import mock, oauth, service
from ..models import GmailCredential, User
from ..schemas import AuthStatusOut

settings = get_settings()
router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_current_user(db: Session = Depends(get_db)) -> User:
    user = db.query(User).order_by(User.id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="No user account. Connect Gmail or create the demo account.")
    return user


@router.get("/status", response_model=AuthStatusOut)
def auth_status(db: Session = Depends(get_db)):
    if settings.gmail_mock:
        return AuthStatusOut(
            connected=True,
            mode="mock",
            email=mock.MOCK_USER_EMAIL,
            display_name=mock.MOCK_USER_NAME,
        )
    user = db.query(User).order_by(User.id).first()
    cred = None
    if user:
        cred = db.query(GmailCredential).filter(GmailCredential.user_id == user.id).first()
    if user and cred:
        return AuthStatusOut(connected=True, mode="real", email=user.email, display_name=user.display_name)
    try:
        url, _ = oauth.make_authorize_url()
    except RuntimeError as exc:
        url = str(exc)
    return AuthStatusOut(connected=False, mode="real", authorize_url=url)


@router.get("/demo/reset")
def demo_reset(db: Session = Depends(get_db)):
    """Reset the demo mailbox (mock mode only)."""
    if not settings.gmail_mock:
        raise HTTPException(status_code=400, detail="Demo reset is only available in mock mode")
    user = service.get_or_create_demo_user(db)
    from ..jobs.queue import enqueue

    from ..models import ActionItem, Analysis, SuggestedResponse, Task

    db.query(SuggestedResponse).filter(SuggestedResponse.thread_id.in_([t.id for t in user.threads])).delete()
    db.query(ActionItem).filter(ActionItem.thread_id.in_([t.id for t in user.threads])).delete()
    db.query(Task).delete()
    db.query(Analysis).filter(Analysis.thread_id.in_([t.id for t in user.threads])).delete()
    for t in list(user.threads):
        db.delete(t)
    db.commit()
    job = enqueue(db, "sync", str(user.id), "sync", user.id)
    return {"ok": True, "job_id": job.id}


@router.get("/gmail/authorize")
def gmail_authorize(db: Session = Depends(get_db)):
    """Start the real Gmail OAuth flow (redirect to Google)."""
    if settings.gmail_mock:
        raise HTTPException(status_code=400, detail="Gmail OAuth disabled while GMAIL_MOCK=true")
    try:
        url, state = oauth.make_authorize_url()
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse(url, status_code=302)


@router.get("/gmail/callback")
def gmail_callback(
    code: str = Query(default=""),
    state: str = Query(default=""),
    error: str = Query(default=""),
    db: Session = Depends(get_db),
):
    if error:
        raise HTTPException(status_code=400, detail=f"OAuth error: {error}")
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")

    creds = oauth.exchange_code(code, state)

    # Fetch the Google account email.
    from googleapiclient.discovery import build

    gservice = build("oauth2", "v2", credentials=creds, cache_discovery=False)
    info = gservice.userinfo().get().execute()
    email = info.get("email", "")
    name = info.get("name", "")

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        user = User(email=email, display_name=name, is_demo=False)
        db.add(user)
        db.commit()
        db.refresh(user)

    cred = db.query(GmailCredential).filter(GmailCredential.user_id == user.id).first()
    if cred is None:
        cred = GmailCredential(user_id=user.id)
    cred.access_token = creds.token
    cred.refresh_token = creds.refresh_token or ""
    if creds.expiry:
        cred.token_expiry = creds.expiry
    db.add(cred)
    db.commit()

    from ..jobs.queue import enqueue

    enqueue(db, "sync", str(user.id), "sync", user.id)
    return RedirectResponse("/", status_code=302)


@router.get("/account")
def account(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "display_name": user.display_name, "is_demo": user.is_demo}
