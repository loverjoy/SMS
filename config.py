import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "ghana-sms-dev-key-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'ghana_school.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SCHOOL_NAME = os.environ.get("SCHOOL_NAME", "Accra Model Basic School")
    SCHOOL_MOTTO = os.environ.get("SCHOOL_MOTTO", "Excellence Through Discipline")
    SCHOOL_ADDRESS = os.environ.get("SCHOOL_ADDRESS", "Accra, Greater Accra Region, Ghana")
    SCHOOL_PHONE = os.environ.get("SCHOOL_PHONE", "0302-123456")
    CURRENCY = "GHS"


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret-key"
