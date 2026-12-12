"""Unified Gmail access: real API (google-api-python-client) or mock mailbox.

The rest of the app only talks to this module, so switching between demo
mode and a real Gmail account is a config change (GMAIL_MOCK).
"""
import base64
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime

from googleapiclient.discovery import build

from ..config import get_settings
from ..models import GmailCredential, Message, Thread, User
from . import mock, oauth

settings = get_settings()


# ---------------------------------------------------------------------------
# Real Gmail
# ---------------------------------------------------------------------------

def _real_service(db) -> "object":
    user = db.query(User).order_by(User.id).first()
    if user is None:
        raise RuntimeError("No user account found")
    cred = db.query(GmailCredential).filter(GmailCredential.user_id == user.id).first()
    if cred is None:
        raise RuntimeError("Gmail is not connected for this user")
    creds = oauth.credentials_from_stored(cred.access_token, cred.refresh_token)
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)

    # Persist refreshed token back to the DB.
    if creds.token_uri and cred.access_token != creds.token:
        cred.access_token = creds.token
        if creds.expiry:
            cred.token_expiry = creds.expiry
        db.commit()
    return service


def _decode_mime(message: dict) -> dict:
    """Decode a Gmail API message into plain fields."""
    headers = {h["name"].lower(): h["value"] for h in message.get("payload", {}).get("headers", [])}
    body = ""
    payload = message.get("payload", {})

    def walk(p: dict) -> str:
        if p.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(p["body"]["data"].encode()).decode("utf-8", "replace")
        parts = []
        for part in p.get("parts", []):
            if part.get("mimeType", "").startswith("text/plain"):
                parts.append(walk(part))
        return "\n".join(x for x in parts if x)

    body = walk(payload)
    if not body:
        # Fall back to a full MIME parse of the raw message.
        raw = message.get("raw", "")
        if raw:
            mime = BytesParser(policy=policy.default).parsebytes(
                base64.urlsafe_b64decode(raw.encode())
            )
            body = str(mime.get_content() or "")

    sender = headers.get("from", "")
    name, _, email_addr = sender.partition(" <")
    email_addr = email_addr.rstrip(">")
    if not email_addr:
        email_addr = sender

    return {
        "from_name": name.strip('" ').strip(),
        "from_email": email_addr.strip(),
        "to_emails": headers.get("to", "") + ("," + headers.get("cc", "") if headers.get("cc") else ""),
        "subject": headers.get("subject", ""),
        "body": body,
        "sent_at": parsedate_to_datetime(headers["date"]) if headers.get("date") else None,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def is_mock() -> bool:
    return settings.gmail_mock


def get_or_create_demo_user(db) -> User:
    user = db.query(User).filter(User.email == mock.MOCK_USER_EMAIL).first()
    if user is None:
        user = User(email=mock.MOCK_USER_EMAIL, display_name=mock.MOCK_USER_NAME, is_demo=True)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def upsert_thread_from_mock(db, user: User, data: dict) -> Thread:
    """Insert or update a mock thread and its messages."""
    thread = (
        db.query(Thread)
        .filter(Thread.user_id == user.id, Thread.gmail_thread_id == data["gmail_thread_id"])
        .first()
    )
    if thread is None:
        thread = Thread(user_id=user.id, gmail_thread_id=data["gmail_thread_id"])
        db.add(thread)

    thread.subject = data["subject"]
    thread.labels = ",".join(data.get("labels", []))
    # Materialize thread.id before building child messages.
    db.flush()

    from datetime import datetime, timezone

    for m in data["messages"]:
        sent_at = m["sent_at"] or datetime.now(timezone.utc)
        exists = (
            db.query(Message)
            .filter(
                Message.thread_id == thread.id,
                Message.from_email == m["from_email"],
                Message.sent_at == sent_at,
                Message.body_text == m["body"],
            )
            .first()
            is not None
        )
        if exists:
            continue
        msg = Message(
            thread_id=thread.id,
            gmail_message_id=f"{thread.gmail_thread_id}-{sent_at:%Y%m%d%H%M%S}-{m['from_email'][:40]}",
            from_name=m["from_name"],
            from_email=m["from_email"],
            to_emails=m["to_emails"],
            subject=m["subject"],
            body_text=m["body"],
            sent_at=sent_at,
            is_from_me=m.get("is_from_me", m["from_email"] == user.email),
        )
        db.add(msg)

    db.flush()
    msgs = (
        db.query(Message)
        .filter(Message.thread_id == thread.id)
        .order_by(Message.sent_at)
        .all()
    )
    if msgs:
        thread.message_count = len(msgs)
        thread.last_message_at = msgs[-1].sent_at
        thread.participants = ",".join(sorted({m.from_email for m in msgs}))
        latest_from_me = msgs[-1].is_from_me
        thread.awaiting_response = not latest_from_me
        snippet = msgs[-1].body_text.strip().replace("\n", " ")
        thread.snippet = snippet[:280]

    db.commit()
    return thread


def sync_user_mailbox(db, user: User) -> dict:
    """Pull recent threads for the user from the (real or mock) mailbox.

    Returns {"threads": n, "new": n} and leaves analysis to the caller.
    """
    if settings.gmail_mock:
        threads = mock.mock_threads()
    else:
        service = _real_service(db)
        resp = service.threads().list(
            q="newer_than:%dd" % settings.sync_window_days,
            maxResults=100,
        ).execute()
        threads = []
        for t in resp.get("threads", []):
            detail = service.threads().get(id=t["id"], format="full").execute()
            msgs = []
            for m in detail.get("messages", []):
                full = service.users().messages().get(userId="me", id=m["id"]).execute()
                decoded = _decode_mime(full)
                msgs.append({**decoded, "gmail_message_id": m["id"]})
            threads.append(
                {
                    "gmail_thread_id": t["id"],
                    "messages": msgs,
                    "subject": next((m.get("subject", "") for m in msgs if m.get("subject")), ""),
                }
            )

    new_count = 0
    for data in threads:
        before = (
            db.query(Thread)
            .filter(Thread.user_id == user.id, Thread.gmail_thread_id == data["gmail_thread_id"])
            .count()
        )
        thread = upsert_thread_from_mock(db, user, data)
        if before == 0:
            new_count += 1
    return {"threads": len(threads), "new": new_count}


def send_reply(db, user: User, thread: Thread, subject: str, body: str) -> str:
    """Send a reply on the thread. Returns a message id."""
    if settings.gmail_mock:
        # Record the sent reply as a message in the mock thread.
        from datetime import datetime, timezone

        msg = Message(
            thread_id=thread.id,
            gmail_message_id=f"mock-sent-{int(datetime.now(timezone.utc).timestamp())}",
            from_name=user.display_name or user.email,
            from_email=user.email,
            to_emails=thread.participants,
            subject=subject,
            body_text=body,
            sent_at=datetime.now(timezone.utc),
            is_from_me=True,
        )
        db.add(msg)
        thread.message_count = (thread.message_count or 0) + 1
        thread.last_message_at = msg.sent_at
        thread.awaiting_response = False
        db.commit()
        return msg.gmail_message_id

    service = _real_service(db)
    from email.mime.text import MIMEText

    mime = MIMEText(body, "plain", "utf-8")
    mime["Subject"] = subject
    first_external = ""
    if thread.participants:
        first_external = thread.participants.split(",")[0].strip()
    latest = (
        db.query(Message).filter(Message.thread_id == thread.id).order_by(Message.sent_at.desc()).first()
    )
    to = latest.from_email if latest and not latest.is_from_me else first_external
    mime["To"] = to
    raw = base64.urlsafe_b64encode(mime.as_bytes()).decode()
    resp = (
        service.users()
        .messages()
        .send(userId="me", body={"raw": raw})
        .execute()
    )
    return resp.get("id", "")
