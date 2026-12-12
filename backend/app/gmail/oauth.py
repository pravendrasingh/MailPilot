"""Gmail OAuth helpers (real mode).

Requires a Google Cloud project with the Gmail API enabled and an OAuth
client (desktop or web) whose redirect URI matches GMAIL_REDIRECT_URI.
"""
import base64
import hashlib
import secrets
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from ..config import get_settings

settings = get_settings()

# In-memory store of in-flight OAuth states: state -> (created_at, user_hint)
_PENDING_STATES: dict[str, tuple[float, str]] = {}
STATE_TTL = 600  # 10 minutes


def _client_config() -> dict:
    if not settings.gmail_client_id or not settings.gmail_client_secret:
        raise RuntimeError(
            "Gmail OAuth is not configured. Set GMAIL_CLIENT_ID and GMAIL_CLIENT_SECRET in .env"
            " (or use GMAIL_MOCK=true for the demo mailbox)."
        )
    return {
        "installed": {
            "client_id": settings.gmail_client_id,
            "client_secret": settings.gmail_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.gmail_redirect_uri],
        }
    }


def make_authorize_url(user_hint: str = "") -> tuple[str, str]:
    """Return (authorize_url, state)."""
    state = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode()
    _PENDING_STATES[state] = (time.time(), user_hint)
    flow = InstalledAppFlow.from_client_config(_client_config(), scopes=settings.gmail_scopes.split())
    url, _ = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        state=state,
        include_granted_scopes="false",
    )
    return url, state


def consume_state(state: str) -> None:
    entry = _PENDING_STATES.pop(state, None)
    if entry is None or time.time() - entry[0] > STATE_TTL:
        raise RuntimeError("Invalid or expired OAuth state. Please start the connection again.")


def exchange_code(code: str, state: str) -> Credentials:
    consume_state(state)
    flow = InstalledAppFlow.from_client_config(_client_config(), scopes=settings.gmail_scopes.split())
    flow.construction_url = settings.gmail_redirect_uri
    flow.fetch_token(code=code)
    creds = flow.credentials
    assert creds is not None
    return creds


def refresh_access_token(creds: Credentials) -> Credentials:
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    return creds


def credentials_from_stored(access_token: str, refresh_token: str) -> Credentials:
    creds = Credentials(
        access_token,
        refresh_token=refresh_token or None,
        token_uri="https://oauth2.googleapis.com/token",
    )
    return refresh_access_token(creds)


def fingerprint(email: str) -> str:
    return hashlib.sha256(email.encode()).hexdigest()[:16]
