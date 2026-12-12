"""Application settings loaded from environment / .env file."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _find_env_file() -> str:
    """Locate .env: current dir, backend/, or the project root."""
    here = Path(__file__).resolve().parent  # .../backend/app
    candidates = [
        Path.cwd() / ".env",
        here.parent / ".env",
        here.parent.parent / ".env",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_find_env_file(), env_file_encoding="utf-8", extra="ignore"
    )

    # App
    app_name: str = "MailPilot"
    environment: str = "development"
    debug: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database (PostgreSQL in production; SQLite fallback for local dev)
    database_url: str = "sqlite:///./mailpilot.db"

    # Redis / background jobs (empty => in-process fallback worker)
    redis_url: str = ""

    # AI provider (OpenAI-compatible; defaults to the corporate LiteLLM gateway)
    ai_api_base: str = "https://litellm.ai.netcracker.cloud/v1"
    ai_api_key: str = ""
    ai_model: str = "corp-chat-max"
    ai_timeout_seconds: int = 180
    ai_max_tokens_analysis: int = 12000
    ai_max_tokens_reply: int = 8000
    # TLS verification for the AI endpoint. Set false on corporate networks
    # where the gateway presents an internal CA certificate; or point
    # ai_ca_bundle at a PEM bundle containing the corporate CA.
    ai_ssl_verify: bool = True
    ai_ca_bundle: str = ""

    # Gmail
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_redirect_uri: str = "http://localhost:8000/api/auth/gmail/callback"
    gmail_scopes: str = (
        "https://www.googleapis.com/auth/gmail.modify "
        "https://www.googleapis.com/auth/gmail.send"
    )
    # When true, a bundled demo mailbox is seeded and the Gmail API is not called.
    gmail_mock: bool = True
    # How many days of mail to consider during a sync.
    sync_window_days: int = 30

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
