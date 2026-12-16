"""Plans, subscription state, invoices and the billing loop.

Payment today is a manual bank transfer: the customer transfers the invoice total (which carries a unique
3-digit code so the transfer can be matched), uploads proof, and an admin approves it. The invoice row has
`method` and `gateway_ref` columns so a gateway (Midtrans) can mark invoices paid from a webhook later,
by calling `apply_payment` exactly as the admin approval does.
"""

import asyncio
import calendar
import datetime as dt
import logging
import time

from . import settings as cfg
from .i18n import t

log = logging.getLogger("billing")

TRIAL_DAYS = cfg.TRIAL_DAYS
GRACE_DAYS = cfg.GRACE_DAYS
RENEW_DAYS_BEFORE = 7          # renewal invoice is issued this many days before the period ends
DAY = 86400

# Limits per plan. Trial runs with Business features so people can try WhatsApp alerts.
PLANS = {
    "trial":    {"price": 0,      "sites": 25,   "interval": 60,  "whatsapp": True,  "keyword": True},
    "basic":    {"price": cfg.PRICE_BASIC,    "sites": 5,    "interval": 300, "whatsapp": False, "keyword": False},
    "business": {"price": cfg.PRICE_BUSINESS, "sites": 25,   "interval": 60,  "whatsapp": True,  "keyword": True},
    "managed":  {"price": 0,      "sites": 1000, "interval": 60,  "whatsapp": True,  "keyword": True},
}
PAID = ("basic", "business")
PLAN_NAMES = {"trial": "Trial", "basic": "Basic", "business": "Business", "managed": "Managed"}


def rupiah(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")


def add_months(ts, months=1):
    """Same day next month in Jakarta time, clamped to the month's last day (31 Jan -> 28/29 Feb)."""
    d = dt.datetime.fromtimestamp(ts, cfg.TZ)
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return d.replace(year=y, month=m, day=day).timestamp()


def limits(sub):
    return PLANS.get(sub["plan"] if sub else "trial", PLANS["trial"])


def plan_price(sub, plan):
    if plan == "managed":
        return int(sub["custom_price"] or 0)
    return PLANS[plan]["price"]


def state(sub, now=None):
    """trialing | active | past_due (in grace) | paused | none."""
    if not sub:
        return "none"
    now = now or time.time()
    if sub["period_end"] is None:
        return "active"
    if now <= sub["period_end"]:
        return "trialing" if sub["plan"] == "trial" else "active"
    if now <= sub["period_end"] + GRACE_DAYS * DAY:
        return "past_due"
    return "paused"


def days_left(sub, now=None):
    if not sub or sub["period_end"] is None:
        return None
    return max(0, int((sub["period_end"] - (now or time.time()) + DAY - 1) // DAY))


def upgrade_credit(sub, now=None):
    """Unused days of the current paid plan, credited when moving up to a pricier plan mid-period."""
    now = now or time.time()
    if sub["plan"] not in PAID or not sub["period_end"] or sub["period_end"] <= now:
        return 0
    start = add_months(sub["period_end"], -1)
    length = max(sub["period_end"] - start, DAY)
    return int(PLANS[sub["plan"]]["price"] * (sub["period_end"] - now) / length)


def quote(sub, plan, now=None):
    """What choosing `plan` now costs: (kind, amount, discount) or None if the choice is not an invoice.
    - From trial / paused / past due / same plan: a 'new' month at list price.
    - Basic -> Business while active: an 'upgrade' starting now, minus credit for unused Basic days.
    - Business -> Basic while active: not an invoice; it is scheduled for the next renewal.
    """
    now = now or time.time()
    st = state(sub, now)
    if plan not in PAID:
        return None
    if st == "active" and sub["plan"] in PAID and plan != sub["plan"]:
        if PLANS[plan]["price"] > PLANS[sub["plan"]]["price"]:
            return "upgrade", PLANS[plan]["price"], upgrade_credit(sub, now)
        return None
    return "new", PLANS[plan]["price"], 0


def apply_payment(store, invoice, now=None, reviewer=None):
    """Mark an invoice paid and extend the subscription. Used by admin approval (and later a gateway webhook)."""
    now = now or time.time()
    sub = store.subscription(invoice["user_id"])
    if invoice["kind"] == "upgrade":
        start = now
    else:
        # Renewals continue from the current end; paying during a trial keeps the remaining trial days;
        # an account that lapsed starts fresh from today.
        if sub["period_end"] is not None and state(sub, now) in ("active", "trialing", "past_due"):
            start = max(now, sub["period_end"])
        else:
            start = now
    end = add_months(start, invoice["months"])
    store.set_invoice(invoice["id"], status="paid", paid_at=now, period_start=start, period_end=end,
                      reviewed_by=reviewer)
    nxt = sub["next_plan"] if sub["next_plan"] and invoice["kind"] != "renewal" else None
    store.update_subscription(invoice["user_id"], plan=invoice["plan"], period_end=end, next_plan=nxt)
    log.info("Invoice %s paid: %s until %s", invoice["number"], invoice["plan"], fmt_date(end, "en"))
    return end


def fmt_date(ts, lang):
    from .engine import fmt_date as _fmt
    return _fmt(ts, lang)


class Billing:
    """Hourly loop: issue renewal invoices, send reminders, announce pauses. Each notice is sent once."""

    def __init__(self, store, notifier):
        self.store, self.notifier = store, notifier

    async def loop(self):
        await asyncio.sleep(20)
        while True:
            try:
                await self.run_once()
            except Exception:
                log.exception("Billing loop error")
            await asyncio.sleep(3600)

    async def run_once(self, now=None):
        now = now or time.time()
        for sub in self.store.all_subscriptions():
            if sub["period_end"] is None or sub["is_admin"]:
                continue
            uid, end, lang = sub["user_id"], sub["period_end"], sub["lang"]
            st = state(sub, now)
            open_inv = self.store.unpaid_invoice(uid)
            # 1. Renewal invoice for paid plans, 7 days before the period ends.
            if sub["plan"] in PAID + ("managed",) and not open_inv and now >= end - RENEW_DAYS_BEFORE * DAY \
                    and st in ("active", "past_due"):
                plan = sub["next_plan"] or sub["plan"]
                price = plan_price(sub, plan)
                if price > 0:
                    inv_id = self.store.create_invoice(uid, plan, "renewal", price, 0, end)
                    inv = self.store.invoice(inv_id)
                    await self.notify(sub, f"inv:{inv_id}", "bn_renewal_s", "bn_renewal_t", inv=inv)
            # 2. Trial ending in 3 days.
            if sub["plan"] == "trial" and st == "trialing" and end - now <= 3 * DAY:
                await self.notify(sub, f"trial3:{int(end)}", "bn_trial_s", "bn_trial_t")
            # 3. Period over, grace running.
            if st == "past_due":
                await self.notify(sub, f"due:{int(end)}", "bn_due_s", "bn_due_t")
            # 4. Monitoring paused.
            if st == "paused" and now - (end + GRACE_DAYS * DAY) < 7 * DAY:
                await self.notify(sub, f"paused:{int(end)}", "bn_paused_s", "bn_paused_t")

    async def notify(self, sub, key, subject_key, text_key, inv=None):
        if self.store.notice_sent(sub["user_id"], key):
            return
        lang = sub["lang"]
        inv = inv or self.store.unpaid_invoice(sub["user_id"])
        kw = {
            "name": sub["name"], "app": cfg.APP_NAME, "date": fmt_date(sub["period_end"], lang),
            "grace": GRACE_DAYS, "link": f"{cfg.BASE_URL}/app/billing",
            "number": inv["number"] if inv else "", "total": rupiah(inv["total"]) if inv else "",
        }
        await self.email(sub["email"], t(lang, subject_key, **kw), t(lang, text_key, **kw))

    async def email(self, to, subject, text):
        if not self.notifier.enabled("email"):
            log.info("Billing notice (no SMTP, logged only) to %s: %s", to, subject)
            return
        try:
            await asyncio.to_thread(self.notifier.email, to, subject, text)
        except Exception as e:
            log.error("Billing e-mail to %s failed: %s", to, e)

    async def tell_admins(self, subject, text):
        """New proof uploaded: e-mail the admins and, if set, the admin Telegram chat."""
        for addr in cfg.ADMIN_EMAILS:
            await self.email(addr, subject, text)
        if cfg.ADMIN_TELEGRAM_CHAT_ID and self.notifier.enabled("telegram"):
            try:
                await self.notifier.telegram(cfg.ADMIN_TELEGRAM_CHAT_ID, f"{subject}\n\n{text}")
            except Exception as e:
                log.error("Admin Telegram notice failed: %s", e)


# Settings an admin can change on /app/admin/settings, stored in the database and applied live.
SETTING_KEYS = {
    "price_basic": int, "price_business": int, "trial_days": int, "grace_days": int,
    "allow_signup": lambda v: v == "1", "contact_email": str, "contact_whatsapp": str,
}


def current_settings():
    return {
        "price_basic": PLANS["basic"]["price"], "price_business": PLANS["business"]["price"],
        "trial_days": TRIAL_DAYS, "grace_days": GRACE_DAYS, "allow_signup": cfg.ALLOW_SIGNUP,
        "contact_email": cfg.CONTACT_EMAIL, "contact_whatsapp": cfg.CONTACT_WHATSAPP,
    }


def apply_settings(store):
    """Overlay saved admin settings on the environment defaults."""
    global TRIAL_DAYS, GRACE_DAYS
    for key, conv in SETTING_KEYS.items():
        raw = store.get_setting("cfg_" + key)
        if raw is None:
            continue
        try:
            val = conv(raw)
        except ValueError:
            continue
        if key == "price_basic":
            PLANS["basic"]["price"] = val
        elif key == "price_business":
            PLANS["business"]["price"] = val
        elif key == "trial_days":
            TRIAL_DAYS = val
        elif key == "grace_days":
            GRACE_DAYS = val
        elif key == "allow_signup":
            cfg.ALLOW_SIGNUP = val
        elif key == "contact_email":
            cfg.CONTACT_EMAIL = val
        elif key == "contact_whatsapp":
            cfg.CONTACT_WHATSAPP = val
