"""All configuration comes from environment variables (see .env.example)."""

import os
from zoneinfo import ZoneInfo


def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _list(name):
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


# Branding: change freely, nothing else depends on it.
APP_NAME = os.getenv("APP_NAME", "diPantau.com")
COMPANY_NAME = os.getenv("COMPANY_NAME", "PT Krona Digital Jaya Inti")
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
SMTP_STARTTLS = _bool("SMTP_STARTTLS", True)  # ports other than 465; false only for a local test server

# WhatsApp via Api.co.id (official WhatsApp Business API)
APICOID_API_KEY = os.getenv("APICOID_API_KEY", "")
APICOID_WEBHOOK_SECRET = os.getenv("APICOID_WEBHOOK_SECRET", "")
APICOID_BASE_URL = os.getenv("APICOID_BASE_URL", "https://chat.api.co.id/api/v1/public").rstrip("/")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")  # optional; auto-selected if empty
WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "")  # shown to users, e.g. +62 853-1387-8834
WA_TEMPLATE_DOWN = os.getenv("WA_TEMPLATE_DOWN", "dipantau_site_down")
WA_TEMPLATE_UP = os.getenv("WA_TEMPLATE_UP", "dipantau_site_up")
WA_TEMPLATE_SSL = os.getenv("WA_TEMPLATE_SSL", "")  # not approved yet: SSL warnings go by e-mail/Telegram until set
WA_LANG_ID = os.getenv("WA_LANG_ID", "id")
WA_LANG_EN = os.getenv("WA_LANG_EN", "en")  # Meta language "English" (code en)
# Languages the approved templates exist in. Only Indonesian is approved today, so English users get the
# Indonesian template (with Indonesian values) instead of Meta answering "template not found".
WA_TEMPLATE_LANGS = [x.strip() for x in os.getenv("WA_TEMPLATE_LANGS", "id").split(",") if x.strip()]

USER_AGENT = os.getenv("USER_AGENT", "diPantauBot/1.0 (+https://dipantau.com)")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Billing -------------------------------------------------------------------
TRIAL_DAYS = int(os.getenv("TRIAL_DAYS", "14"))
GRACE_DAYS = int(os.getenv("GRACE_DAYS", "3"))
PRICE_BASIC = int(os.getenv("PRICE_BASIC", "50000"))
PRICE_BUSINESS = int(os.getenv("PRICE_BUSINESS", "200000"))
FREE_SITES = int(os.getenv("FREE_SITES", "1"))
# Onboarding / lifecycle e-mails (sent through the same SMTP account, e.g. Amazon SES)
LIFECYCLE_FROM = os.getenv("LIFECYCLE_FROM", "")   # empty = SMTP_FROM
LIFECYCLE_REPLY_TO = os.getenv("LIFECYCLE_REPLY_TO", "")
# Bank accounts shown on invoices, separated by ";", each "Bank|Account number|Account holder",
# e.g. "BCA|1234567890|PT Krona Digital Jaya Inti"
BANK_ACCOUNTS = [
    dict(zip(("bank", "number", "holder"), [p.strip() for p in item.split("|")]))
    for item in os.getenv("BANK_ACCOUNTS", "").split(";") if item.count("|") == 2
]
ADMIN_TELEGRAM_CHAT_ID = os.getenv("ADMIN_TELEGRAM_CHAT_ID", "")
PROOF_MAX_BYTES = 5 * 1024 * 1024
DEPLOY_REV = os.getenv("DEPLOY_REV", "")
