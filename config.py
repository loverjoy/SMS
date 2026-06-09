import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _normalize_database_url(url: str) -> str:
    """Heroku and some hosts use postgres:// which SQLAlchemy 1.4+ rejects."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "ghana-sms-dev-key-change-in-production")
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(
        os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'ghana_school.db'}")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SCHOOL_NAME = os.environ.get("SCHOOL_NAME", "Accra Model Basic School")
    SCHOOL_MOTTO = os.environ.get("SCHOOL_MOTTO", "Excellence Through Discipline")
    SCHOOL_ADDRESS = os.environ.get("SCHOOL_ADDRESS", "Accra, Greater Accra Region, Ghana")
    SCHOOL_PHONE = os.environ.get("SCHOOL_PHONE", "0302-123456")
    CURRENCY = "GHS"

    # PostgreSQL connection pooling (ignored for SQLite)
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "pool_size": int(os.environ.get("DB_POOL_SIZE", "5")),
        "max_overflow": int(os.environ.get("DB_MAX_OVERFLOW", "10")),
    }

    # Session security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # Redis (optional — falls back to in-memory rate limiting)
    REDIS_URL = os.environ.get("REDIS_URL", "")

    # Demo data seeding (disabled in production by default)
    SEED_DEMO_DATA = os.environ.get("SEED_DEMO_DATA", "true").lower() == "true"
    SHOW_DEMO_CREDENTIALS = os.environ.get("SHOW_DEMO_CREDENTIALS", "true").lower() == "true"
    AUTO_MIGRATE = os.environ.get("AUTO_MIGRATE", "false").lower() == "true"

    WTF_CSRF_TIME_LIMIT = None

    @staticmethod
    def is_postgres() -> bool:
        return Config.SQLALCHEMY_DATABASE_URI.startswith("postgresql")


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    SEED_DEMO_DATA = os.environ.get("SEED_DEMO_DATA", "false").lower() == "true"
    SHOW_DEMO_CREDENTIALS = False
    AUTO_MIGRATE = os.environ.get("AUTO_MIGRATE", "true").lower() == "true"

    @staticmethod
    def validate():
        if not os.environ.get("SECRET_KEY"):
            raise RuntimeError("SECRET_KEY environment variable must be set in production.")
        if Config.SECRET_KEY == "ghana-sms-dev-key-change-in-production":
            raise RuntimeError("Replace the default SECRET_KEY before running in production.")
        if not os.environ.get("DATABASE_URL"):
            raise RuntimeError(
                "DATABASE_URL is required in production. "
                "Use PostgreSQL (e.g. Neon, Supabase, or Cloudflare Hyperdrive)."
            )


class CloudflareConfig(ProductionConfig):
    """Production config tuned for Cloudflare Containers (HTTPS proxy)."""

    BEHIND_PROXY = True
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret-key"
    WTF_CSRF_ENABLED = False
    SEED_DEMO_DATA = False
    SHOW_DEMO_CREDENTIALS = False
    AUTO_MIGRATE = False
    REDIS_URL = ""
    SQLALCHEMY_ENGINE_OPTIONS = {}
