"""Referral programme: every account has a link (/r/CODE). Settings are admin-tunable (Admin -> Referrals).

Revenue share (cash)
- The inviter earns share_pct % (default 10%) of every invoice a referred account pays: the amount actually paid,
  without PPN and the unique transfer code. For life by default (share_months = 0), or for the first N months.
- Each earning is on hold for hold_days (default 30) in case a payment is reversed, then it becomes available.
- Once the available balance reaches min_payout (default Rp 100.000) the inviter requests a payout to their bank
  account; finance transfers it and marks it paid in Admin -> Referrals. Optional tax withholding (tax_pct).
Non-cash rewards (extra websites, account credit, longer trials) are switched off.
Guards: no self-referral, one referrer per account, earnings only follow real, approved payments.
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
DEFAULTS = {"enabled": True, "share_pct": 10.0, "share_months": 0, "hold_days": 30, "min_payout": 100000, "tax_pct": 0.0}
# Non-cash rewards from the first version of the programme: kept at zero (eliminated), read by older code paths.
NONCASH = {"referee_sites": 0, "referee_trial_days": 0, "referrer_sites": 0, "referrer_credit": 0, "cap_sites": 0}
COOKIE = "ref"
COOKIE_DAYS = 60


def conf(store):
    try:
        saved = json.loads(store.get_setting(KEY) or "{}")
    except ValueError:
        saved = {}
    out = dict(DEFAULTS)
    for k, v in saved.items():
        if k in DEFAULTS and isinstance(v, (int, float)) and not isinstance(v, bool) or (k == "enabled" and isinstance(v, bool)):
            out[k] = v
    out.update(NONCASH)
    return out


def save_conf(store, data):
    store.set_setting(KEY, json.dumps({k: data[k] for k in DEFAULTS if k in data}))


def terms_version(store):
    from . import legal
    return int(legal.get(store)["referral"].get("version") or 1)


def partner_state(store, user_id):
    """None (not registered), or {"status": active|suspended, "needs_accept": bool, "row": ...}."""
    p = store.partner(user_id)
    if not p:
        return None
    return {"status": p["status"], "active": p["status"] == "active",
            "needs_accept": p["terms_version"] < terms_version(store), "row": p}


def is_active_partner(store, user_id):
    p = store.partner(user_id)
    return bool(p and p["status"] == "active")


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
    if not is_active_partner(store, u["id"]):  # only registered partners who accepted the terms can refer
        return None
    return u


def on_signup(store, referrer, new_user_id, plan, source="link"):
    """Record the referral. (Welcome bonuses for the new account are switched off.)"""
    store.add_referral(referrer["id"], new_user_id, source)
    store.add_notification(referrer["id"], None, "referral", t(referrer["lang"], "ref_nt_joined2"))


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
    """First paid invoice of a referred account: mark the referral as paying (no credit any more)."""
    r = store.referral_of(user_id)
    if not r or r["paid_at"]:
        return None
    store.set_referral(r["id"], paid_at=now or time.time())
    return r


def on_payment(store, invoice, now=None):
    """Revenue share for one approved invoice of a referred account. Returns the amount earned (0 if none)."""
    now = now or time.time()
    r = store.referral_of(invoice["user_id"])
    c = conf(store)
    if not r or not c["enabled"] or c["share_pct"] <= 0 or r["referrer_id"] == invoice["user_id"]:
        return 0
    if not is_active_partner(store, r["referrer_id"]):  # suspended or never registered: no commission
        return 0
    if c["share_months"] and now > r["created"] + c["share_months"] * 30 * bl.DAY:
        return 0
    keys = invoice.keys()
    vat = invoice["vat_amount"] if "vat_amount" in keys else 0
    base = int(invoice["total"] or 0) - int(vat or 0) - int(invoice["unique_code"] or 0)
    if base <= 0:
        return 0
    amount = round(base * c["share_pct"] / 100)
    if amount <= 0 or not store.add_earning(r["referrer_id"], invoice["user_id"], invoice["id"], base, c["share_pct"],
                                            amount, now + c["hold_days"] * bl.DAY):
        return 0
    ref = store.user(r["referrer_id"])
    if ref:
        store.add_notification(ref["id"], None, "referral",
                               t(ref["lang"], "ref_nt_earned", amount=bl.rupiah(amount), days=c["hold_days"]))
    log.info("Referral share %s for user %s from invoice %s", amount, r["referrer_id"], invoice["id"])
    return amount


BANKS = ("BCA", "Mandiri", "BRI", "BNI", "BSI", "CIMB Niaga", "Permata", "Danamon", "BTN", "OCBC", "Maybank",
         "Panin", "Bank Jago", "SeaBank", "Blu by BCA Digital", "Jenius (SMBC Indonesia)", "Bank Jatim", "Bank DKI", "BJB")


def payout_details(user):
    try:
        d = json.loads(user["payout"] or "{}") if "payout" in user.keys() else {}
    except ValueError:
        d = {}
    return {k: d.get(k, "") for k in ("bank", "holder", "account")}


def mask_account(acc):
    acc = acc or ""
    return ("•••• " + acc[-4:]) if len(acc) > 4 else acc


def mask_email(email):
    name, _, domain = (email or "").partition("@")
    return (name[:2] + "•••@" + domain) if domain else "•••"


def view(store, user, lang):
    """Everything the referral page shows for one account."""
    c = conf(store)
    now = time.time()
    earned = store.earned_from(user["id"])
    rows = []
    for r in store.referrals_by(user["id"]):
        status = "paid" if r["paid_at"] else "active" if r["activated_at"] else "joined"
        rows.append({"who": (r["referee_name"] or "").split(" ")[0] or "—", "email": mask_email(r["referee_email"]),
                     "status": status, "status_label": t(lang, "ref_st_" + status),
                     "plan": bl.PLAN_NAMES.get(r["referee_plan"], ""),
                     "reward": bl.rupiah(earned[r["referee_id"]]) if earned.get(r["referee_id"]) else "—"})
    tot = store.earning_totals(user["id"], now)
    earnings = []
    for e in store.earnings_for(user["id"], 100):
        st = e["status"]
        if st == "pending":
            st = "hold" if e["available_at"] > now else "available"
        earnings.append({"when": e["created"], "who": (e["referee_name"] or "").split(" ")[0] or "—",
                         "email": mask_email(e["referee_email"]), "plan": bl.PLAN_NAMES.get(e["invoice_plan"], ""),
                         "base": bl.rupiah(e["base"]), "pct": f"{e['pct']:g}%", "amount": bl.rupiah(e["amount"]),
                         "status": st, "available_at": e["available_at"]})
    payouts = [{**dict(p), "gross_fmt": bl.rupiah(p["gross"]), "tax_fmt": bl.rupiah(p["tax"]), "net_fmt": bl.rupiah(p["net"]),
                "account_masked": mask_account(p["account"])} for p in store.payouts_for(user["id"])]
    details = payout_details(store.user(user["id"]))
    url = link(store, user["id"])
    return {
        "conf": c, "url": url, "code": store.ref_code(user["id"]), "rows": rows,
        "invited": len(rows), "active": sum(r["status"] != "joined" for r in rows),
        "paid": sum(r["status"] == "paid" for r in rows),
        "tot": {k: bl.rupiah(v) for k, v in tot.items()}, "tot_raw": tot,
        "pct": f"{c['share_pct']:g}%", "min_payout": bl.rupiah(c["min_payout"]), "hold_days": c["hold_days"],
        "lifetime": not c["share_months"], "months": c["share_months"], "tax_pct": f"{c['tax_pct']:g}%",
        "can_request": tot["available"] >= c["min_payout"] and all(details.values()),
        "short": max(c["min_payout"] - tot["available"], 0), "short_fmt": bl.rupiah(max(c["min_payout"] - tot["available"], 0)),
        "earnings": earnings, "payouts": payouts, "details": details, "account_masked": mask_account(details["account"]),
        "banks": BANKS, "share_text": t(lang, "ref_share_text", url=url),
        # example: what one Business customer earns a referrer in a year
        "example_month": bl.rupiah(round(bl.PLANS["business"]["monthly"] * c["share_pct"] / 100)),
        "example_year": bl.rupiah(round(bl.PLANS["business"]["monthly"] * 12 * c["share_pct"] / 100)),
    }
