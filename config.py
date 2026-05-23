"""GroomIt360 Flask configuration."""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-change-me-in-production')
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')
    DEBUG = FLASK_ENV == 'development'
    TESTING = False

    # SQLite database path
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DATABASE_PATH = os.getenv(
        'DATABASE_PATH',
        os.path.join(BASE_DIR, 'data', 'groomit360.db'),
    )

    # Session & security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'false').lower() == 'true'
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    REMEMBER_COOKIE_DURATION = timedelta(days=30)
    INACTIVITY_TIMEOUT_MINUTES = int(os.getenv('INACTIVITY_TIMEOUT_MINUTES', '30'))
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None

    # Auth rate limiting
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_MINUTES = 15

    # App branding
    APP_NAME = 'GroomIt360'
    WHATSAPP_DEMO_URL = os.getenv(
        'WHATSAPP_DEMO_URL',
        'https://wa.me/919876543210?text=Hi%20GroomIt360',
    )

    # Email simulation (no SMTP required)
    MAIL_SIMULATE = os.getenv('MAIL_SIMULATE', 'true').lower() == 'true'
    RESET_TOKEN_HOURS = 24


config = Config
