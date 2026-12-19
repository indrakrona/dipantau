"""Plans, subscription state, invoices and the billing loop.

Model
- Customers pick a plan (Basic or Business) and a cycle (monthly or yearly) when they sign up and start a
  free trial on that plan, with that plan's limits. Near the end of the trial an invoice is issued for the
  chosen plan and cycle. Managed plans are set per client by an admin (price and limits).
- Payment is a manual bank transfer or static QRIS: the invoice total carries a unique 3-digit code, the
  customer uploads proof and an admin approves it. Invoices have `method` and `gateway_ref` so a gateway
  (Midtrans) can mark them paid later by calling `apply_payment`, exactly as the admin approval does.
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
TRIAL_INVOICE_DAYS_BEFORE = 3  # first invoice is issued this many days before the trial ends
DAY = 86400

CYCLES = {"monthly": 1, "yearly": 12}
# Limits per plan. WhatsApp alerts cost money per message, so the number of alert contacts is capped.
PLANS = {
    # Free: e-mail and Telegram only, 5-minute checks. No expiry.
    "free":     {"monthly": 0, "yearly": 0,
                 "sites": cfg.FREE_SITES, "contacts": 1, "interval": 300, "whatsapp": False, "keyword": False,
                 "custom_ladder": False, "critical": False, "reminders": False, "routing": False, "call": "none"},
    # Alert escalation: custom_ladder (own minutes per channel), critical (per-site "alert everyone at once"),
    # reminders ("still down" repeats), routing (which person gets which channel), call (AI phone call: coming soon).
    "basic":    {"monthly": cfg.PRICE_BASIC, "yearly": cfg.PRICE_BASIC * 10,
                 "sites": 5, "contacts": 1, "interval": 60, "whatsapp": True, "keyword": False,
                 "custom_ladder": False, "critical": False, "reminders": False, "routing": False, "call": "none"},
    "business": {"monthly": cfg.PRICE_BUSINESS, "yearly": cfg.PRICE_BUSINESS * 10,
                 "sites": 25, "contacts": 3, "interval": 60, "whatsapp": True, "keyword": True,
                 "custom_ladder": True, "critical": True, "reminders": True, "routing": False, "call": "addon"},
    "managed":  {"monthly": 0, "yearly": 0,
                 "sites": 100, "contacts": 10, "interval": 60, "whatsapp": True, "keyword": True,
                 "custom_ladder": True, "critical": True, "reminders": True, "routing": True, "call": "included"},
}
PAID = ("basic", "business")
SIGNUP_PLANS = ("free",) + PAID
PLAN_NAMES = {"free": "Free", "basic": "Basic", "business": "Business", "managed": "Managed"}
FREE_BONUS_CAP = 15  # most extra sites a Free account can earn through referrals (10 + 15 = Business's 25)


def rupiah(n):
    return "Rp " + f"{int(n or 0):,}".replace(",", ".")


def add_months(ts, months=1):
    """Same day N months later in Jakarta time, clamped to the month's last day (31 Jan -> 28/29 Feb)."""
    d = dt.datetime.fromtimestamp(ts, cfg.TZ)
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return d.replace(year=y, month=m, day=day).timestamp()


def cycle_of(sub):
    return sub["cycle"] if sub and sub["cycle"] in CYCLES else "monthly"


def limits(sub):
    """Sites, contacts, check interval and features for this subscription (Managed: per-client overrides)."""
    plan = sub["plan"] if sub and sub["plan"] in PLANS else "business"
    lim = dict(PLANS[plan])
    if plan == "free" and sub and "bonus_sites" in sub.keys():
        lim["sites"] += min(sub["bonus_sites"] or 0, FREE_BONUS_CAP)
    if plan == "managed" and sub:
        if sub["custom_sites"]:
            lim["sites"] = sub["custom_sites"]
        if sub["custom_contacts"]:
            lim["contacts"] = sub["custom_contacts"]
    return lim


def price(plan, cycle, sub=None):
    """List price for one period of `plan` billed `cycle`."""
    if plan == "managed":
        monthly = int((sub["custom_price"] if sub else 0) or 0)
        return monthly * 10 if cycle == "yearly" else monthly
    return PLANS[plan][cycle]


def yearly_saving_pct(plan):
    m, y = PLANS[plan]["monthly"], PLANS[plan]["yearly"]
    return max(0, round(100 - y * 100 / (m * 12))) if m else 0


def state(sub, now=None):
    """trialing | active | past_due (in grace) | paused | none."""
    if not sub:
        return "none"
    now = now or time.time()
    if sub["period_end"] is None:
        return "active"
    if now <= sub["period_end"]:
        return "trialing" if sub["on_trial"] else "active"
    if now <= sub["period_end"] + GRACE_DAYS * DAY:
        return "past_due"
    return "paused"


def days_left(sub, now=None):
    if not sub or sub["period_end"] is None:
        return None
    return max(0, int((sub["period_end"] - (now or time.time()) + DAY - 1) // DAY))


def upgrade_credit(sub, now=None):
    """Unused part of the current paid period, credited when moving up to a pricier plan mid-period."""
    now = now or time.time()
    if sub["on_trial"] or sub["plan"] not in PAID or not sub["period_end"] or sub["period_end"] <= now:
        return 0
    cyc = cycle_of(sub)
    start = sub["period_start"] or add_months(sub["period_end"], -CYCLES[cyc])
    length = max(sub["period_end"] - start, DAY)
    unused = min(sub["period_end"] - now, length)  # a period paid during the trial may not have started yet
    return int(price(sub["plan"], cyc) * unused / length)


def quote(sub, plan, cycle, now=None):
    """What choosing `plan`/`cycle` now costs: (kind, amount, discount), or None when it is scheduled instead.
    - Trial, overdue, paused, or the same plan and cycle: a 'new' period at list price (paying during a trial
      keeps the remaining trial days; an early renewal continues from the current end).
    - Active, moving to a pricier plan: an 'upgrade' starting now, minus credit for the unused period.
    - Active, moving to a cheaper plan or switching cycle: scheduled for the next renewal (no invoice).
    """
    now = now or time.time()
    if plan not in PAID or cycle not in CYCLES:
        return None
    st = state(sub, now)
    if st == "active" and sub["plan"] in PAID and not sub["on_trial"]:
        same = plan == sub["plan"] and cycle == cycle_of(sub)
        if not same:
            if PLANS[plan]["monthly"] > PLANS[sub["plan"]]["monthly"]:
                return "upgrade", price(plan, cycle), upgrade_credit(sub, now)
            return None
    return "new", price(plan, cycle), 0


def apply_payment(store, invoice, now=None, reviewer=None):
    """Mark an invoice paid and extend the subscription. Used by admin approval (and later a gateway webhook)."""
    now = now or time.time()
    sub = store.subscription(invoice["user_id"])
    if invoice["kind"] == "upgrade":
        start = now
    elif sub["period_end"] is not None and state(sub, now) in ("active", "trialing", "past_due"):
        start = max(now, sub["period_end"])   # renewal or paying during the trial: continue from the end
    else:
        start = now                           # lapsed account: a fresh period from today
    end = add_months(start, invoice["months"])
    store.set_invoice(invoice["id"], status="paid", paid_at=now, period_start=start, period_end=end,
                      reviewed_by=reviewer)
    cycle = "yearly" if invoice["months"] >= 12 else "monthly"
    keep_next = invoice["kind"] != "renewal"
    store.update_subscription(
        invoice["user_id"], plan=invoice["plan"], cycle=cycle, on_trial=0, period_start=start, period_end=end,
        next_plan=sub["next_plan"] if keep_next and sub["next_plan"] != invoice["plan"] else None,
        next_cycle=sub["next_cycle"] if keep_next and sub["next_cycle"] != cycle else None)
    log.info("Invoice %s paid: %s %s until %s", invoice["number"], invoice["plan"], cycle, fmt_date(end, "en"))
    speed_up_sites(store, invoice["user_id"])
    try:
        from . import ga, metapixel
        net = invoice["amount"] - invoice["discount"] - invoice["promo_amount"] - invoice["credit_amount"]
        metapixel.track(store, invoice["user_id"], "Subscribe", value=max(int(net), 0))
        ga.track(store, invoice["user_id"], "purchase", currency="IDR", value=max(int(net), 0), transaction_id=invoice["number"])  # net of VAT and unique code
    except Exception:
        log.exception("Meta conversion event after payment failed")
    try:
        from . import referral
        referral.on_paid(store, invoice["user_id"], now)
        referral.on_payment(store, store.invoice(invoice["id"]) or invoice, now)
    except Exception:
        log.exception("Referral reward after payment failed")
    return end


def speed_up_sites(store, user_id):
    """After moving up from Free: sites still on the Free 5-minute interval follow the new plan's interval."""
    lim = limits(store.subscription(user_id))
    store.db.execute("UPDATE sites SET interval=? WHERE user_id=? AND interval=? AND interval>?",
                     (lim["interval"], user_id, PLANS["free"]["interval"], lim["interval"]))
    store.db.commit()


def start_trial(store, user_id, plan, cycle, now=None):
    """Free account starts its one free trial of a paid plan. False if the trial was already used."""
    sub = store.subscription(user_id)
    if not sub or sub["plan"] != "free" or sub["trial_used"] or plan not in PAID or cycle not in CYCLES:
        return False
    now = now or time.time()
    store.update_subscription(user_id, plan=plan, cycle=cycle, on_trial=1, period_start=None,
                              period_end=now + TRIAL_DAYS * DAY, trial_used=1, next_plan=None, next_cycle=None)
    speed_up_sites(store, user_id)
    from . import ga, metapixel
    metapixel.track(store, user_id, "StartTrial", value=PLANS[plan]["monthly"])
    ga.track(store, user_id, "start_trial", currency="IDR", value=PLANS[plan]["monthly"], plan=plan)
    return True


def downgrade_to_free(store, user_id):
    """A paid period or trial that ran out (grace included) falls back to Free instead of stopping monitoring:
    checks slow to 5 minutes and sites over the Free limit are paused (newest first)."""
    store.update_subscription(user_id, plan="free", cycle="monthly", on_trial=0, period_start=None, period_end=None,
                              next_plan=None, next_cycle=None)
    lim = limits(store.subscription(user_id))
    store.fit_sites_to_plan(user_id, lim["sites"], lim["interval"])


def fmt_date(ts, lang):
    from .engine import fmt_date as _fmt
    return _fmt(ts, lang)


class Billing:
    """Hourly loop: issue first and renewal invoices, send reminders, announce pauses. Each notice is sent once."""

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
            if sub["period_end"] is None or sub["is_admin"] or sub["disabled"]:
                continue
            uid, end = sub["user_id"], sub["period_end"]
            st = state(sub, now)
            open_inv = self.store.unpaid_invoice(uid)
            plan = sub["next_plan"] or sub["plan"]
            cycle = sub["next_cycle"] or cycle_of(sub)
            # 1. Trial: the first invoice for the chosen plan and cycle, 3 days before the trial ends.
            if sub["on_trial"] and st == "trialing" and not open_inv and now >= end - TRIAL_INVOICE_DAYS_BEFORE * DAY:
                amount = price(plan, cycle, sub)
                if amount > 0:
                    from . import pricing
                    promo = pricing.for_new_invoice(self.store, uid, plan, cycle, amount, sub["lang"] if "lang" in sub.keys() else "id", now)
                    inv_id = self.store.create_invoice(uid, plan, "new", amount, 0, end, months=CYCLES[cycle], promo=promo)
                    await self.notify(sub, f"inv:{inv_id}", "bn_trial_s", "bn_trial_t", inv=self.store.invoice(inv_id))
            # 2. Renewal for paid periods, 7 days before the period ends.
            elif not sub["on_trial"] and not open_inv and st in ("active", "past_due") \
                    and now >= end - RENEW_DAYS_BEFORE * DAY:
                amount = price(plan, cycle, sub)
                if amount > 0:
                    from . import pricing
                    promo = pricing.for_new_invoice(self.store, uid, plan, cycle, amount, sub["lang"] if "lang" in sub.keys() else "id", now)
                    inv_id = self.store.create_invoice(uid, plan, "renewal", amount, 0, end, months=CYCLES[cycle], promo=promo)
                    await self.notify(sub, f"inv:{inv_id}", "bn_renewal_s", "bn_renewal_t", inv=self.store.invoice(inv_id))
            # 3. Period over, grace running.
            if st == "past_due":
                await self.notify(sub, f"due:{int(end)}", "bn_due_s", "bn_due_t")
            # 4. Period and grace over: move to Free (monitoring continues with Free limits).
            if st == "paused" and sub["plan"] != "managed":
                was = PLAN_NAMES.get(sub["plan"], sub["plan"])
                downgrade_to_free(self.store, uid)
                lim = limits(self.store.subscription(uid))
                await self.notify(sub, f"free:{int(end)}", "bn_free_s", "bn_free_t", plan=was, sites=lim["sites"])
            elif st == "paused" and now - (end + GRACE_DAYS * DAY) < 7 * DAY:
                await self.notify(sub, f"paused:{int(end)}", "bn_paused_s", "bn_paused_t")

    async def notify(self, sub, key, subject_key, text_key, inv=None, **extra):
        if self.store.notice_sent(sub["user_id"], key):
            return
        lang = sub["lang"]
        inv = inv or self.store.unpaid_invoice(sub["user_id"])
        kw = {
            "name": sub["name"], "app": cfg.APP_NAME, "date": fmt_date(sub["period_end"], lang),
            "grace": GRACE_DAYS, "link": f"{cfg.BASE_URL}/app/billing",
            "number": inv["number"] if inv else "", "total": rupiah(inv["total"]) if inv else "", **extra,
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
        """New proof or contact message: e-mail the admins and, if set, the admin Telegram chat."""
        for addr in cfg.ADMIN_EMAILS:
            await self.email(addr, subject, text)
        if cfg.ADMIN_TELEGRAM_CHAT_ID and self.notifier.enabled("telegram"):
            try:
                await self.notifier.telegram(cfg.ADMIN_TELEGRAM_CHAT_ID, f"{subject}\n\n{text}")
            except Exception as e:
                log.error("Admin Telegram notice failed: %s", e)


# Settings an admin can change on /app/admin/settings, stored in the database and applied live.
SETTING_KEYS = {
    "price_basic": int, "price_business": int, "price_basic_yearly": int, "price_business_yearly": int,
    "trial_days": int, "grace_days": int, "allow_signup": lambda v: v == "1",
    "contact_email": str, "contact_whatsapp": str,
}


def current_settings():
    return {
        "price_basic": PLANS["basic"]["monthly"], "price_business": PLANS["business"]["monthly"],
        "price_basic_yearly": PLANS["basic"]["yearly"], "price_business_yearly": PLANS["business"]["yearly"],
        "trial_days": TRIAL_DAYS, "grace_days": GRACE_DAYS, "allow_signup": cfg.ALLOW_SIGNUP,
        "contact_email": cfg.CONTACT_EMAIL, "contact_whatsapp": cfg.CONTACT_WHATSAPP,
    }


def apply_settings(store):
    """Overlay saved admin settings on the environment defaults. Yearly prices default to 10x monthly."""
    global TRIAL_DAYS, GRACE_DAYS
    if store.get_setting("cfg_wa_en_approved") == "1":  # English WhatsApp templates approved by Meta
        cfg.WA_TEMPLATE_LANGS = ["id", "en"]
    elif store.get_setting("cfg_wa_en_approved") == "0":
        cfg.WA_TEMPLATE_LANGS = ["id"]
    vals = {}
    for key, conv in SETTING_KEYS.items():
        raw = store.get_setting("cfg_" + key)
        if raw is None:
            continue
        try:
            vals[key] = conv(raw)
        except ValueError:
            continue
    for plan in PAID:
        if f"price_{plan}" in vals:
            PLANS[plan]["monthly"] = vals[f"price_{plan}"]
        PLANS[plan]["yearly"] = vals.get(f"price_{plan}_yearly", PLANS[plan]["monthly"] * 10)
    TRIAL_DAYS = vals.get("trial_days", TRIAL_DAYS)
    GRACE_DAYS = vals.get("grace_days", GRACE_DAYS)
    cfg.ALLOW_SIGNUP = vals.get("allow_signup", cfg.ALLOW_SIGNUP)
    cfg.CONTACT_EMAIL = vals.get("contact_email", cfg.CONTACT_EMAIL)
    cfg.CONTACT_WHATSAPP = vals.get("contact_whatsapp", cfg.CONTACT_WHATSAPP)
