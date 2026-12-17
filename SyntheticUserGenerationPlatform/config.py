"""Application settings. Values come from environment variables or a .env file."""
import logging
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
log = logging.getLogger("synthetic_user_platform")


def _load_dotenv() -> None:
    """Load KEY=VALUE pairs from .env (python-dotenv if installed, otherwise a tiny parser)."""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
        return
    except ImportError:
        pass
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _flag(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _clean_key(value: str) -> str:
    value = (value or "").strip()
    return "" if value.lower() in ("", "your_api_key_here", "your-api-key", "changeme") else value


def _persistent_secret() -> str:
    """A random key stored in data/.secret_key so sessions survive restarts (never committed)."""
    path = BASE_DIR / "database" / ".secret_key"
    try:
        if path.exists():
            return path.read_text().strip()
        path.parent.mkdir(exist_ok=True)
        key = secrets.token_hex(32)
        path.write_text(key)
        return key
    except OSError:
        return secrets.token_hex(32)


def _default_db() -> str:
    """database/synthetic_users.db; an existing database/productpulse.db from an earlier version keeps being used."""
    folder = BASE_DIR / "database"
    old = folder / "productpulse.db"
    return str(old if old.exists() and not (folder / "synthetic_users.db").exists() else folder / "synthetic_users.db")


CATEGORIES = [
    "Electronics & Gadgets",
    "Software & Apps",
    "Health & Wellness",
    "Education & Learning",
    "Finance & Fintech",
    "Fashion & Lifestyle",
    "Food & Beverage",
    "Home & Living",
    "Travel & Mobility",
    "Other",
]


class Config:
    APP_NAME = "SYNTHETIC USER GENERATION PLATFORM"
    TAGLINE = "Understand the Market. Predict the Future. Launch with Confidence."

    SECRET_KEY = os.environ.get("SECRET_KEY") or _persistent_secret()
    DATABASE = os.environ.get("DATABASE_PATH", _default_db())

    # Gemini (Google Gen AI SDK). Leave the key empty to run in demo mode.
    GEMINI_API_KEY = _clean_key(os.environ.get("GEMINI_API_KEY", ""))
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash").strip()
    GEMINI_FALLBACK_MODELS = [m.strip() for m in os.environ.get(
        "GEMINI_FALLBACK_MODELS", "gemini-3.6-flash,gemini-3.5-flash-lite").split(",") if m.strip()]
    GEMINI_TIMEOUT_SECONDS = int(os.environ.get("GEMINI_TIMEOUT_SECONDS", "60"))
    DEMO_MODE = _flag("DEMO_MODE", False)
    AUTH_ENABLED = _flag("AUTH_ENABLED", True)
    SESSION_MINUTES = int(os.environ.get("SESSION_MINUTES", "120") or 120)

    # Email for password-reset codes. Leave SMTP_HOST empty to print the code in the terminal instead (fine for a local demo).
    SMTP_HOST = os.environ.get("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587") or 587)
    SMTP_USER = os.environ.get("SMTP_USER", "").strip()
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    SMTP_FROM = os.environ.get("SMTP_FROM", "").strip()
    SMTP_TLS = _flag("SMTP_TLS", True)

    RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "10"))
    MAX_CONTENT_LENGTH = 64 * 1024  # form posts are small; refuse anything bigger
    CATEGORIES = CATEGORIES
    DEBUG = _flag("FLASK_DEBUG", False)
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
