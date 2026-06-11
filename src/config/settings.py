"""
Loads and validates runtime configuration from environment variables / .env
(Phase 1.3, 8.1 — credentials NEVER hardcoded).
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


def _bool_env(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


class Settings(BaseModel):
    # GrantWatch credentials
    grantwatch_email: str = os.getenv("GRANTWATCH_EMAIL", "")
    grantwatch_password: str = os.getenv("GRANTWATCH_PASSWORD", "")
    grantwatch_base_url: str = os.getenv("GRANTWATCH_BASE_URL", "https://www.grantwatch.com")

    # SMTP / email
    smtp_host: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_use_tls: bool = _bool_env("SMTP_USE_TLS", True)

    email_from: str = os.getenv("EMAIL_FROM", "")
    email_to: list[str] = [
        addr.strip() for addr in os.getenv("EMAIL_TO", "").split(",") if addr.strip()
    ]
    email_subject_prefix: str = os.getenv("EMAIL_SUBJECT_PREFIX", "[Cues for Cancer] Daily Grant Digest")

    # Operational toggles
    dry_run: bool = _bool_env("DRY_RUN", True)
    playwright_headless: bool = _bool_env("PLAYWRIGHT_HEADLESS", True)
    relevance_threshold: int = int(os.getenv("RELEVANCE_THRESHOLD", "60"))

    database_path: str = os.getenv("DATABASE_PATH", "data/grants.db")
    session_state_path: str = os.getenv("SESSION_STATE_PATH", "data/session_state.json")

    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_dir: str = os.getenv("LOG_DIR", "logs")

    data_retention_months: int = int(os.getenv("DATA_RETENTION_MONTHS", "18"))
    health_check_max_empty_runs: int = int(os.getenv("HEALTH_CHECK_MAX_EMPTY_RUNS", "3"))


settings = Settings()
