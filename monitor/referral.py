"""Referral programme: every account has a link (/r/CODE). Rewards are admin-tunable (Admin -> Referrals).

Defaults
- The new account (referee) gets +2 websites on Free, or a longer free trial (30 days) on a paid plan.
- The inviter (referrer) gets +2 Free websites once the referee's first website answers a check ("activated"),
  up to +15, and Rp 50.000 account credit when the referee pays a first invoice. Credit pays part of the
  inviter's next invoices automatically.
Guards: no self-referral, one referrer per account, activation needs a website that is not already one of the
inviter's own, credit only follows real money.
"""

import json
import logging
import time
from urllib.parse import urlparse

from . import billing as bl
from . import settings as cfg
from .i18n import t

log = logging.getLogger("referral")

KEY = "cfg_referral"
DEFAULTS = {"enabled": True, "referee_sites": 2, "referee_trial_days": 30, "referrer_sites": 2,
            "referrer_credit": 50000, "cap_sites": 15}
COOKIE = "ref"
COOKIE_DAYS = 60


def conf(store):
    try:
        saved = json.loads(store.get_setting(KEY) or "{}")
    except ValueError:
        saved = {}
    out = dict(DEFAULTS)
    for k, v in saved.items():
        if k in DEFAULTS and isinstance(v, type(DEFAULTS[k])):
            out[k] = v
    return out


def save_conf(store, data):
    store.set_setting(KEY, json.dumps({k: data[k] for k in DEFAULTS if k in data}))


def link(store, user_id):
    return f"{cfg.BASE_URL}/r/{store.ref_code(user_id)}"


def clean_code(code):
    return "".join(ch for ch in (code or "").upper() if ch in "ABCDEFGHJKLMNPQRSTUVWXYZ23456789")[:12]


def referrer_for(store, code, email=None):
    """The account behind a code, or None (unknown, disabled, programme off, or the same person)."""
    c = conf(store)
    if not c["enabled"] or not code:
        return None
    u = store.user_by_ref(clean_code(code))
    if not u or (email and u["email"].lower() == email.lower()):
        return None
    return u


def on_signup(store, referrer, new_user_id, plan, source="link"):
    """Record the referral and give the new account its welcome bonus."""
    c = conf(store)
    store.add_referral(referrer["id"], new_user_id, source)
    if plan == "free":
        if c["referee_sites"]:
            store.add_bonus(new_user_id, sites=c["referee_sites"])
    else:
        sub = store.subscription(new_user_id)
        if sub and sub["on_trial"] and c["referee_trial_days"] > bl.TRIAL_DAYS:
            store.update_subscription(new_user_id, period_end=time.time() + c["referee_trial_days"] * bl.DAY)
    store.add_notification(referrer["id"], None, "referral", t(referrer["lang"], "ref_nt_joined"))


def _host(url):
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def check_activations(store):
    """Referrals whose new account now monitors a website that answers: reward the inviter. Returns rewards given."""
    c = conf(store)
    given = []
    for r in store.pending_activations():
        good = {_host(row["url"]) for row in store.first_good_check(r["referee_id"])}
        if not good:
            continue
        own = {_host(u) for u in store.site_urls(r["referrer_id"])}
        if not (good - own):
            continue  # the inviter's own websites do not count
        sub = store.subscription(r["referrer_id"])
        room = max(min(c["cap_sites"], bl.FREE_BONUS_CAP) - (sub["bonus_sites"] or 0), 0) if sub else 0
        sites = min(c["referrer_sites"], room)
        store.set_referral(r["id"], activated_at=time.time(), sites_awarded=sites)
        if sites:
            store.add_bonus(r["referrer_id"], sites=sites)
        given.append((r, sites))
    return given


def on_paid(store, user_id, now=None):
    """First paid invoice of a referred account: credit the inviter once."""
    r = store.referral_of(user_id)
    if not r or r["paid_at"]:
        return None
    c = conf(store)
    store.set_referral(r["id"], paid_at=now or time.time(), credit_awarded=c["referrer_credit"])
    if c["referrer_credit"]:
        store.add_bonus(r["referrer_id"], credit=c["referrer_credit"])
        ref = store.user(r["referrer_id"])
        if ref:
            store.add_notification(ref["id"], None, "referral",
                                   t(ref["lang"], "ref_nt_paid", credit=bl.rupiah(c["referrer_credit"])))
    return r


def mask_email(email):
    name, _, domain = (email or "").partition("@")
    return (name[:2] + "•••@" + domain) if domain else "•••"


def view(store, user, lang):
    """Everything the referral page shows for one account."""
    c = conf(store)
    sub = store.subscription(user["id"])
    rows = []
    for r in store.referrals_by(user["id"]):
        status = "paid" if r["paid_at"] else "active" if r["activated_at"] else "joined"
        rows.append({"who": (r["referee_name"] or "").split(" ")[0] or "—", "email": mask_email(r["referee_email"]),
                     "status": status, "status_label": t(lang, "ref_st_" + status),
                     "plan": bl.PLAN_NAMES.get(r["referee_plan"], ""),
                     "reward": ", ".join(x for x in (
                         t(lang, "ref_rw_sites", n=r["sites_awarded"]) if r["sites_awarded"] else "",
                         bl.rupiah(r["credit_awarded"]) if r["credit_awarded"] else "") if x) or "—"})
    url = link(store, user["id"])
    return {
        "conf": c, "url": url, "code": store.ref_code(user["id"]), "rows": rows,
        "invited": len(rows), "active": sum(r["status"] != "joined" for r in rows),
        "paid": sum(r["status"] == "paid" for r in rows),
        "bonus_sites": min(sub["bonus_sites"] or 0, c["cap_sites"]) if sub else 0,
        "credit": bl.rupiah(sub["credit"] or 0) if sub else bl.rupiah(0), "credit_raw": (sub["credit"] or 0) if sub else 0,
        "credit_each": bl.rupiah(c["referrer_credit"]), "plan": sub["plan"] if sub else "free",
        "share_text": t(lang, "ref_share_text", url=url),
    }
