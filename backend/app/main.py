"""MailPilot API entrypoint."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import actions, auth, dashboard, responses, threads
from .config import get_settings
from .database import SessionLocal, init_db
from .jobs.queue import enqueue

settings = get_settings()


def _seed_demo() -> None:
    """On startup (mock mode), ensure the demo user + mailbox exist and analyses run."""
    if not settings.gmail_mock:
        return
    from .gmail import mock, service
    from .models import Thread, User

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == mock.MOCK_USER_EMAIL).first()
        if user is None:
            service.get_or_create_demo_user(db)
            user = db.query(User).filter(User.email == mock.MOCK_USER_EMAIL).first()
            # Seed mock threads immediately so the first sync has data to analyze.
            service.sync_user_mailbox(db, user)
            job = enqueue(db, "sync", str(user.id), "sync", user.id)
            print(f"[mailpilot] demo mailbox seeded; sync job {job.id} queued")
        else:
            existing = db.query(Thread).filter(Thread.user_id == user.id).count()
            if existing == 0:
                service.sync_user_mailbox(db, user)
                job = enqueue(db, "sync", str(user.id), "sync", user.id)
                print(f"[mailpilot] demo mailbox restored; sync job {job.id} queued")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _seed_demo()
    yield


app = FastAPI(title="MailPilot API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(threads.router)
app.include_router(actions.router)
app.include_router(responses.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name, "mock": settings.gmail_mock}


# ---------------------------------------------------------------------------
# Serve the built React app (frontend/dist) from the API when available,
# so `python run.py` alone serves the whole product on one port.
# ---------------------------------------------------------------------------
_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _DIST.is_dir() and (_DIST / "index.html").exists():
    if (_DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        return FileResponse(_DIST / "index.html")
