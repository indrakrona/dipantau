"""Protection against bots and costly abuse.

* Form stamps: sign-up and contact forms carry a signed timestamp; posts faster than a person can type, or
  with a stale/forged stamp, are dropped. A hidden "website" field catches bots that fill in everything.
* Rate limits: sign-ups per IP per hour, verification e-mail resends per account per hour.
* E-mail verification: until the owner clicks the link we sent, an account cannot send WhatsApp messages,
  e-mail alerts or test messages (Telegram and the dashboard still work, they cost nothing).
* Daily caps per account (Jakarta day): WhatsApp messages (alerts + tests) and test messages on any channel.
* Cloudflare Turnstile: invisible human check on sign-up, contact and login (after a failed attempt), when
  the admin has saved a site key and secret.
"""

import datetime as dt
import hashlib
import hmac
import json
import logging
import time
from collections import defaultdict

import aiohttp

from . import settings as cfg

log = logging.getLogger("abuse")

SIGNUPS_PER_IP_HOUR = 5
RESENDS_PER_HOUR = 3
VERIFY_DAYS = 7
DEFAULT_WA_CAP = 5
DEFAULT_TEST_CAP = 5
TURNSTILE_VERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
TURNSTILE_JS = "https://challenges.cloudflare.com/turnstile/v0/api.js"


def _secret(store):
    from .lifecycle import secret
    return secret(store).encode()


# ---------------------------------------------------------------- form stamps
def stamp(store, now=None):
    ts = str(int(now or time.time()))
    sig = hmac.new(_secret(store), f"form:{ts}".encode(), hashlib.sha256).hexdigest()[:20]
    return f"{ts}.{sig}"


def stamp_ok(store, value, min_s=3, max_s=86400, now=None):
    try:
        ts, sig = (value or "").split(".", 1)
        age = (now or time.time()) - int(ts)
    except ValueError:
        return False
    good = hmac.new(_secret(store), f"form:{ts}".encode(), hashlib.sha256).hexdigest()[:20]
    return hmac.compare_digest(good, sig) and min_s <= age <= max_s


def looks_like_bot(store, data):
    """Hidden field filled, or the form came back too fast / with a bad stamp."""
    return bool(data.get("website")) or not stamp_ok(store, data.get("fs", ""))


# ---------------------------------------------------------------- rate limits (in memory)
class Window:
    def __init__(self, limit, seconds):
        self.limit, self.seconds, self.hits = limit, seconds, defaultdict(list)

    def full(self, key, now=None):
        now = now or time.time()
        self.hits[key] = [x for x in self.hits[key] if now - x < self.seconds]
        return len(self.hits[key]) >= self.limit

    def add(self, key, now=None):
        self.hits[key].append(now or time.time())


signups = Window(SIGNUPS_PER_IP_HOUR, 3600)
resends = Window(RESENDS_PER_HOUR, 3600)
forgot_ip = Window(10, 3600)        # reset requests per IP per hour
forgot_email = Window(3, 3600)      # reset e-mails per address per hour
RESET_MINUTES = 60


# ---------------------------------------------------------------- password reset
def reset_token(store, user, exp):
    """Signed with the current password hash, so the link stops working once it has been used."""
    msg = f"reset:{user['id']}:{user['email'].lower()}:{user['password_hash']}:{exp}".encode()
    return hmac.new(_secret(store), msg, hashlib.sha256).hexdigest()[:48]


def reset_url(store, user):
    exp = int(time.time()) + RESET_MINUTES * 60
    return f"{cfg.BASE_URL}/reset-password?u={user['id']}&e={exp}&t={reset_token(store, user, exp)}"


def check_reset(store, user_id, exp, token):
    """The user row when the reset link is valid, unexpired, unused and the account is enabled; else None."""
    try:
        user_id, exp = int(user_id), int(exp)
    except (TypeError, ValueError):
        return None
    if exp < time.time() or exp > time.time() + RESET_MINUTES * 60 + 60:
        return None
    u = store.user(user_id)
    if not u or u["disabled"]:
        return None
    return u if hmac.compare_digest(reset_token(store, u, exp), token or "") else None


# ---------------------------------------------------------------- e-mail verification
def verify_token(store, user_id, email, exp):
    msg = f"verify:{user_id}:{email.lower()}:{exp}".encode()
    return hmac.new(_secret(store), msg, hashlib.sha256).hexdigest()[:40]


def verify_url(store, user):
    exp = int(time.time()) + VERIFY_DAYS * 86400
    return f"{cfg.BASE_URL}/verify-email?u={user['id']}&e={exp}&t={verify_token(store, user['id'], user['email'], exp)}"


def check_verify(store, user_id, exp, token):
    """Returns the user row when the link is valid and not expired, else None."""
    try:
        user_id, exp = int(user_id), int(exp)
    except (TypeError, ValueError):
        return None
    if exp < time.time():
        return None
    u = store.user(user_id)
    if not u:
        return None
    return u if hmac.compare_digest(verify_token(store, user_id, u["email"], exp), token or "") else None


def is_verified(user):
    if not user:
        return False
    try:
        return bool(user["email_verified_at"])
    except (KeyError, IndexError):
        return True  # older row shape: treat as verified (accounts before this check were grandfathered)


def mark_verified(store, user_id):
    store.db.execute("UPDATE users SET email_verified_at=COALESCE(email_verified_at, ?) WHERE id=?", (time.time(), user_id))
    store.db.commit()


# ---------------------------------------------------------------- daily caps
def caps(store):
    def num(key, default):
        try:
            v = int(store.get_setting(key) or default)
        except ValueError:
            v = default
        return max(0, v)
    return {"wa": num("cfg_wa_daily_cap", DEFAULT_WA_CAP), "test": num("cfg_test_daily_cap", DEFAULT_TEST_CAP)}


def today():
    return dt.datetime.now(cfg.TZ).strftime("%Y-%m-%d")


def used(store, user_id, kind, day=None):
    row = store._one("SELECT n FROM send_counts WHERE user_id=? AND day=? AND kind=?", (user_id, day or today(), kind))
    return row[0] if row else 0


def take(store, user_id, kind, cap, n=1):
    """Use n of today's allowance; False (and nothing used) when it would go over the cap."""
    day = today()
    if used(store, user_id, kind, day) + n > cap:
        return False
    with store.db:
        store.db.execute("INSERT INTO send_counts (user_id, day, kind, n) VALUES (?,?,?,?) "
                         "ON CONFLICT(user_id, day, kind) DO UPDATE SET n = n + excluded.n", (user_id, day, kind, n))
    return True


def first_hit_today(store, user_id, kind):
    """True once per account, kind and day: used to tell the user and the admins only the first time."""
    day = today()
    with store.db:
        cur = store.db.execute("INSERT OR IGNORE INTO send_counts (user_id, day, kind, n) VALUES (?,?,?,1)",
                               (user_id, day, f"hit:{kind}"))
    return cur.rowcount == 1


# ---------------------------------------------------------------- Cloudflare Turnstile
def turnstile(store):
    try:
        c = json.loads(store.get_setting("cfg_turnstile") or "{}")
    except ValueError:
        c = {}
    on = bool(c.get("site") and c.get("secret"))
    return {"site": c.get("site", ""), "has_secret": bool(c.get("secret")), "on": on, "secret": c.get("secret", "")}


def save_turnstile(store, site=None, secret=None, clear=False):
    c = {} if clear else {k: v for k, v in turnstile(store).items() if k in ("site", "secret")}
    if site is not None:
        c["site"] = site.strip()[:100]
    if secret:
        c["secret"] = secret.strip()[:200]
    store.set_setting("cfg_turnstile", json.dumps(c))


async def turnstile_ok(session, store, token, ip):
    """Server-side check of the widget token. Off (no keys) counts as passed; a Cloudflare outage fails open
    so real customers are not locked out (the other protections still apply)."""
    t = turnstile(store)
    if not t["on"]:
        return True
    if not token:
        return False
    try:
        async with session.post(TURNSTILE_VERIFY, data={"secret": t["secret"], "response": token, "remoteip": ip},
                                timeout=aiohttp.ClientTimeout(total=8)) as r:
            body = await r.json(content_type=None)
            return bool(body.get("success"))
    except Exception as e:
        log.warning("Turnstile check unavailable, letting the request through: %s", e)
        return True


def allow_test(store, user, channel):
    """Before a test message: None if it may go out (allowance used), else an i18n key saying why not."""
    if channel in ("whatsapp", "email") and not is_verified(user):
        return "ev_needed_test"
    c = caps(store)
    if used(store, user["id"], "test") >= c["test"]:
        return "cap_test_reached"
    if channel == "whatsapp" and used(store, user["id"], "wa") >= c["wa"]:
        return "cap_wa_reached"
    take(store, user["id"], "test", c["test"])
    if channel == "whatsapp":
        take(store, user["id"], "wa", c["wa"])
    return None
