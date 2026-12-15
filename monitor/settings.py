"""All configuration comes from environment variables (see .env.example)."""

import os
from zoneinfo import ZoneInfo


def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _list(name):
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


# Branding: change freely, nothing else depends on it.
APP_NAME = os.getenv("APP_NAME", "diPantau.com")
COMPANY_NAME = os.getenv("COMPANY_NAME", "PT Krona Indonesia")
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "")
CONTACT_WHATSAPP = os.getenv("CONTACT_WHATSAPP", "")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8080").rstrip("/")

DB_PATH = os.getenv("DB_PATH", "data/monitor.db")
PORT = int(os.getenv("PORT", "8080"))
TZ = ZoneInfo(os.getenv("TZ_NAME", "Asia/Jakarta"))
DEFAULT_LANG = os.getenv("DEFAULT_LANG", "en")

# Accounts
ALLOW_SIGNUP = _bool("ALLOW_SIGNUP", True)
SECURE_COOKIES = _bool("SECURE_COOKIES", BASE_URL.startswith("https://"))
SESSION_DAYS = int(os.getenv("SESSION_DAYS", "30"))
MAX_SITES_PER_USER = int(os.getenv("MAX_SITES_PER_USER", "25"))
TRUST_PROXY = _bool("TRUST_PROXY", False)  # True behind Traefik/nginx, to read X-Forwarded-For
ADMIN_EMAILS = [e.lower() for e in _list("ADMIN_EMAILS")]

# Checks
DEFAULT_INTERVAL = int(os.getenv("DEFAULT_INTERVAL", "60"))
MIN_INTERVAL = int(os.getenv("MIN_INTERVAL", "60"))
CHECK_TIMEOUT = int(os.getenv("CHECK_TIMEOUT", "10"))
RETRIES = int(os.getenv("RETRIES", "1"))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", "10"))
MAX_CONCURRENT_CHECKS = int(os.getenv("MAX_CONCURRENT_CHECKS", "50"))
SSL_WARN_DAYS = int(os.getenv("SSL_WARN_DAYS", "14"))
KEEP_DAYS = int(os.getenv("KEEP_DAYS", "90"))
ALLOW_PRIVATE_TARGETS = _bool("ALLOW_PRIVATE_TARGETS", False)  # True only for local testing

# Alert channels (shared sender accounts; recipients are set per user in the dashboard)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)

USER_AGENT = os.getenv("USER_AGENT", "diPantauBot/1.0 (+https://dipantau.com)")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
