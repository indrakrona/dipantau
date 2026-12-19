"""Onboarding (lifecycle) e-mails, sent through the platform's SMTP account (Amazon SES).

- The series and its copy live in lifecycle_content.py. Each e-mail has a send time (hours after sign-up) and a
  condition; it is sent once, inside a 4-day window after its time, between 08:00 and 20:00 Jakarta time, with
  at least 20 hours between two lifecycle e-mails to the same person. The welcome e-mail goes out right after
  sign-up, at any hour.
- Only accounts created after the series was switched on get it (admins and disabled accounts never do).
- Every e-mail has a one-click unsubscribe (List-Unsubscribe header and footer link). It stops these e-mails
  only; alerts and invoices still arrive.
- Links go through /e/{send id}?to=... so clicks are counted per e-mail (Admin -> E-mails), and carry UTM tags.
"""

import asyncio
import datetime as dt
import hashlib
import hmac
import logging
import secrets
import time
from pathlib import Path
from urllib.parse import quote, urlencode

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from . import billing as bl
from . import referral
from . import settings as cfg
from .i18n import sites_label
from .lifecycle_content import C, GOALS, SERIES, UI

log = logging.getLogger("lifecycle")

HERE = Path(__file__).parent
env = Environment(loader=FileSystemLoader(HERE / "templates" / "email"), autoescape=select_autoescape(["html"]))
KEYS = [k for k, _, _ in SERIES]
WINDOW_HOURS = 96
MIN_GAP = 20 * 3600
SEND_FROM_HOUR, SEND_TO_HOUR = 8, 20
ENABLED_KEY, START_KEY, OFF_KEY = "lc_enabled", "lc_start", "lc_off"


# ---------------------------------------------------------------- settings
def enabled(store):
    """Off until an admin switches it on (Admin -> Onboarding e-mails), so the copy is reviewed first."""
    return store.get_setting(ENABLED_KEY, "0") == "1"


def enabled_before(store):
    return store.get_setting(START_KEY) is not None


def started(store):
    """When the series was switched on; accounts created before that are left alone."""
    v = store.get_setting(START_KEY)
    if v is None:
        v = str(time.time())
        store.set_setting(START_KEY, v)
    return float(v)


def disabled_keys(store):
    return set((store.get_setting(OFF_KEY) or "").split(",")) - {""}


def secret(store):
    s = store.get_setting("email_secret")
    if not s:
        s = secrets.token_hex(32)
        store.set_setting("email_secret", s)
    return s


def unsub_token(store, user_id):
    return hmac.new(secret(store).encode(), f"unsub:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def unsub_url(store, user_id):
    return f"{cfg.BASE_URL}/email/unsubscribe?u={user_id}&t={unsub_token(store, user_id)}"


def valid_unsub(store, user_id, token):
    return hmac.compare_digest(unsub_token(store, user_id), token or "")


# ---------------------------------------------------------------- personal facts
def _fmt_int(n, lang):
    return f"{int(n or 0):,}".replace(",", "." if lang == "id" else ",")


def facts_for(store, user, lang, now=None):
    """Values the copy can use: {first}, {plan}, {sites}, {checks_fmt}, {uptime}, ... plus flags for conditions."""
    now = now or time.time()
    sub = store.subscription(user["id"])
    lim = bl.limits(sub)
    f = store.lifecycle_facts(user["id"], since=user["created"])
    rc = referral.conf(store)
    first = (user["name"] or "").strip().split(" ")[0] or ("there" if lang == "en" else "Kak")
    days = max(1, int((now - user["created"]) // 86400))
    checks, ok = f["checks"], f["checks_ok"]
    uptime = (f"{ok * 100 / checks:.2f}%" if checks else "–")
    if lang == "id":
        uptime = uptime.replace(".", ",")
    basic = bl.PLANS["basic"]
    plan = sub["plan"] if sub else "free"
    trial_left = bl.days_left(sub, now) if sub and sub["on_trial"] else None
    trial_used = bool(sub and ("trial_used" in sub.keys()) and sub["trial_used"])
    en = lang == "en"
    v = {
        "first": first, "name": user["name"], "email": user["email"], "plan": bl.PLAN_NAMES.get(plan, plan),
        "plan_id": plan, "sites": f["sites"], "websites": f["sites"], "site_limit": lim["sites"],
        "site_limit_label": sites_label(lang, lim["sites"]).lower(),
        "has_site": f["sites"] > 0, "has_contact": (f["telegram"] + f["email_contacts"] + f["whatsapp"]) > 0,
        "telegram_n": f["telegram"], "checks": checks, "checks_fmt": _fmt_int(checks, lang), "uptime": uptime,
        "incidents": f["incidents"], "avg_fmt": f"{int(f['avg_ms'])} ms" if f["avg_ms"] else "–", "days": days,
        "bot": "@" + (cfg.TELEGRAM_BOT_USERNAME or "dipantau_alert_bot"), "ssl_days": cfg.SSL_WARN_DAYS,
        "trial_days": bl.TRIAL_DAYS, "basic_price": bl.rupiah(basic["monthly"]),
        "basic_daily": bl.rupiah(round(basic["monthly"] / 30 / 100) * 100), "basic_sites": basic["sites"],
        "ref_referee_sites": rc["referee_sites"], "ref_trial_days": rc["referee_trial_days"],
        "ref_referrer_sites": rc["referrer_sites"], "ref_cap": rc["cap_sites"], "ref_credit": bl.rupiah(rc["referrer_credit"]),
        "ref_pct": f"{rc['share_pct']:g}%", "ref_min": bl.rupiah(rc["min_payout"]), "ref_hold": rc["hold_days"],
        "ref_example": bl.rupiah(round(bl.PLANS["business"]["monthly"] * rc["share_pct"] / 100)),
        "ref_example_year": bl.rupiah(round(bl.PLANS["business"]["monthly"] * 12 * rc["share_pct"] / 100)),
        "ref_url": referral.link(store, user["id"]), "referral_on": rc["enabled"],
        "is_partner": referral.is_active_partner(store, user["id"]),
    }
    # e-mail 5: keyword checks are on Business and Managed
    if lim["keyword"]:
        v["keyword_line"] = ("Your plan includes keyword checks. Add one to each important website: open the site, "
                             "edit it and fill in \"Keyword\"." if en else
                             "Paket Anda sudah termasuk cek kata kunci. Pasang di setiap website penting: buka "
                             "Tambah website dan isi kolom \"Kata kunci\".")
        v["keyword_cta"], v["keyword_path"] = ("Add a keyword check", "/app/sites/new") if en else ("Pasang cek kata kunci", "/app/sites/new")
    else:
        v["keyword_line"] = ("Keyword checks come with the Business plan, together with custom alert timing and "
                             "\"still down\" reminders." if en else
                             "Cek kata kunci tersedia di paket Business, bersama pengaturan waktu notifikasi sendiri "
                             "dan pengingat \"masih down\".")
        v["keyword_cta"] = ("Try Business free for {n} days" if en else "Coba Business gratis {n} hari").format(n=bl.TRIAL_DAYS) \
            if not trial_used else ("See the Business plan" if en else "Lihat paket Business")
        v["keyword_path"] = "/app/billing"
    # e-mail 7: what the numbers mean and what to do next
    if f["incidents"]:
        v["report_line"] = (f"We caught {f['incidents']} outage(s) and told you while they were happening. Each one is "
                            "logged under Incidents with its cause and duration, and you can download a PDF report."
                            if en else
                            f"Kami menangkap {f['incidents']} gangguan dan memberi tahu Anda saat itu juga. Semuanya "
                            "tercatat di menu Insiden lengkap dengan penyebab dan durasinya, dan bisa diunduh sebagai laporan PDF.")
    else:
        v["report_line"] = ("No outages so far. That's the best kind of report. We'll keep watching, so you don't have to."
                            if en else "Belum ada gangguan sama sekali. Itu laporan terbaik. Kami tetap berjaga, jadi Anda tidak perlu.")
    if plan == "free":
        v["plan_line"] = (f"On Free, your sites are checked every 5 minutes with Telegram and e-mail alerts. Basic checks "
                          f"every minute and adds WhatsApp, from {bl.rupiah(basic['monthly'])} a month." if en else
                          f"Di paket Free, website dicek setiap 5 menit dengan notifikasi Telegram dan e-mail. Basic "
                          f"mengecek setiap menit dan menambah WhatsApp, mulai {bl.rupiah(basic['monthly'])} per bulan.")
        v["report_cta"], v["report_path"] = ("Compare plans" if en else "Bandingkan paket"), "/app/billing"
    elif trial_left is not None:
        v["plan_line"] = (f"Your free {v['plan']} trial ends in {trial_left} day(s). Pay by bank transfer or QRIS to keep "
                          "1-minute checks and WhatsApp alerts. If you don't, your account simply moves to Free." if en else
                          f"Masa coba gratis {v['plan']} Anda berakhir dalam {trial_left} hari. Bayar via transfer bank "
                          "atau QRIS agar tetap dicek tiap menit dan dapat notifikasi WhatsApp. Jika tidak, akun Anda "
                          "otomatis pindah ke paket Free.")
        v["report_cta"], v["report_path"] = ("Keep my plan" if en else "Lanjutkan paket saya"), "/app/billing"
    else:
        v["plan_line"] = ("Need a report for a client or your boss? Every incident can be downloaded as a PDF."
                          if en else "Butuh laporan untuk klien atau atasan? Setiap insiden bisa diunduh sebagai PDF.")
        v["report_cta"], v["report_path"] = ("Open my dashboard" if en else "Buka dasbor saya"), "/app"
    # e-mail 8
    v["wa_cta"] = (("Try Basic free for {n} days" if en else "Coba Basic gratis {n} hari").format(n=bl.TRIAL_DAYS)
                   if not trial_used else ("Upgrade to Basic" if en else "Upgrade ke Basic"))
    return v


CONDITIONS = {
    "always": lambda v: True,
    "no_site": lambda v: not v["has_site"],
    "no_telegram": lambda v: v["telegram_n"] == 0 and bool(cfg.TELEGRAM_BOT_TOKEN),
    "has_site": lambda v: v["has_site"],
    "on_free": lambda v: v["plan_id"] == "free",
    "referral_on": lambda v: v["referral_on"],
}


# ---------------------------------------------------------------- rendering
def _fill(text, v):
    """Format copy with escaped values; the copy itself may contain <b> tags."""
    safe = {k: escape(x) if isinstance(x, str) else x for k, x in v.items()}
    try:
        return Markup(text.format(**safe))
    except (KeyError, IndexError):
        return Markup(text)


def _strip(html):
    import re
    return re.sub(r"<[^>]+>", "", str(html))


def render(store, key, user, lang, send_id=None, v=None):
    """(subject, html, text) for one e-mail. send_id makes tracked links; None (preview) links straight."""
    lang = lang if lang in ("en", "id") else "id"
    v = v or facts_for(store, user, lang)
    c, ui = C[key][lang], UI[lang]
    base = cfg.BASE_URL

    def url(path):
        if path == "tg":
            target = f"https://t.me/{(cfg.TELEGRAM_BOT_USERNAME or 'dipantau_alert_bot')}?start=dipantau"
            return target
        sep = "&" if "?" in path else "?"
        path = f"{path}{sep}" + urlencode({"utm_source": "dipantau", "utm_medium": "email",
                                           "utm_campaign": "onboarding", "utm_content": key})
        if send_id:
            return f"{base}/e/{send_id}?to={quote(path, safe='')}"
        return base + path

    blocks, text = [], []
    for b in c["blocks"]:
        kind = b[0]
        if kind in ("p", "h"):
            body = _fill(b[1], v)
            blocks.append({"kind": kind, "html": body})
            text.append(_strip(body).upper() if kind == "h" else _strip(body))
        elif kind == "list":
            items = [_fill(i, v) for i in b[1]]
            blocks.append({"kind": "list", "rows": items})
            text.extend("• " + _strip(i) for i in items)
        elif kind == "steps":
            steps = [{"n": i + 1, "title": _fill(t, v), "text": _fill(d, v), "done": bool(flag and v.get(flag))}
                     for i, (t, d, flag) in enumerate(b[1])]
            blocks.append({"kind": "steps", "steps": steps})
            text.extend(f"{s['n']}. {_strip(s['title'])}{' (' + ui['done'] + ')' if s['done'] else ''}: {_strip(s['text'])}"
                        for s in steps)
        elif kind == "cta":
            label, href = _fill(b[1], v), url(str(_fill(b[2], v)))
            blocks.append({"kind": "cta", "label": label, "url": href})
            text.append(f"{_strip(label)}: {href}")
        elif kind == "box":
            blocks.append({"kind": "box", "tone": b[1], "title": _fill(b[2], v), "html": _fill(b[3], v)})
            text.append(f"{_strip(_fill(b[2], v))}: {_strip(_fill(b[3], v))}")
        elif kind == "img":
            blocks.append({"kind": "img", "src": f"{base}/static/img/email/{b[1]}", "alt": b[2], "width": b[3]})
        elif kind == "ladder":
            blocks.append({"kind": "ladder", "title": ui["ladder_title"], "rows": ui["ladder"],
                           "free": v["plan_id"] == "free"})
            text.append(ui["ladder_title"] + ": " + " → ".join(f"{r[1]} ({r[2]})" for r in ui["ladder"]))
        elif kind == "calc":
            blocks.append({"kind": "calc", "rows": ui["calc_rows"], "note": ui["calc_note"]})
            text.extend(f"{a}: {b_}" for a, b_ in ui["calc_rows"])
            text.append(ui["calc_note"])
        elif kind == "stats":
            rows = [(lab, v.get(k, "–")) for k, lab in ui["stats"]]
            blocks.append({"kind": "stats", "rows": rows})
            text.extend(f"{a}: {b_}" for a, b_ in rows)
        elif kind == "referral" and not v.get("is_partner"):
            # not registered yet: the link only works after joining and accepting the programme terms
            blocks.append({"kind": "box", "tone": "tip", "title": ui["join_title"], "html": ui["join_text"]})
            text.append(f"{ui['join_title']}: {_strip(ui['join_text'])}")
        elif kind == "referral":
            share = ui["share_text"].format(url=v["ref_url"])
            blocks.append({"kind": "referral", "label": ui["ref_copy"], "url": v["ref_url"],
                           "links": [(ui["share_wa"], "https://wa.me/?text=" + quote(share)),
                                     (ui["share_tg"], "https://t.me/share/url?" + urlencode({"url": v["ref_url"], "text": share})),
                                     (ui["share_fb"], "https://www.facebook.com/sharer/sharer.php?u=" + quote(v["ref_url"])),
                                     (ui["share_in"], "https://www.linkedin.com/sharing/share-offsite/?url=" + quote(v["ref_url"]))]})
            text.append(f"{ui['ref_copy']}: {v['ref_url']}")
        elif kind == "sign":
            blocks.append({"kind": "sign", "lines": ui["sign"]})
            text.append("\n".join(ui["sign"]))
    subject = str(_strip(_fill(c["subject"], v)))
    unsub = unsub_url(store, user["id"]) if user.get("id") else "#"
    html = env.get_template("lifecycle.html").render(
        lang=lang, subject=subject, preheader=_strip(_fill(c["preheader"], v)), eyebrow=c["eyebrow"],
        title=_fill(c["title"], v), blocks=blocks, base=base, app=cfg.APP_NAME, company=cfg.COMPANY_NAME,
        footer_why=ui["footer_why"].format(email=v["email"]), unsub=unsub, unsub_label=ui["unsub"],
        unsub_note=ui["unsub_note"], dash=url("/app"), view_label=ui["view_browser"], year=dt.date.today().year,
        fb="https://www.facebook.com/dipantaucom")
    text.append("")
    text.append(f"{ui['unsub']}: {unsub}")
    return subject, html, "\n\n".join(str(x) for x in text)


# ---------------------------------------------------------------- sending
def _in_window(now):
    h = dt.datetime.fromtimestamp(now, cfg.TZ).hour
    return SEND_FROM_HOUR <= h < SEND_TO_HOUR


def due(store, user, now=None, v=None):
    """The next e-mail this account should get now, or None."""
    now = now or time.time()
    sent = store.email_sent_keys(user["id"])
    last = max(sent.values()) if sent else None
    off = disabled_keys(store)
    for key, hours, cond in SERIES:
        if key in sent or key in off:
            continue
        at = user["created"] + hours * 3600
        if now < at:
            return None  # later e-mails are later still
        if now > at + WINDOW_HOURS * 3600:
            continue  # missed its window (e.g. series paused): skip, don't send stale e-mails
        if key != "welcome" and (not _in_window(now) or (last and now - last < MIN_GAP)):
            return None
        v = v or facts_for(store, user, user["lang"], now)
        if not CONDITIONS[cond](v):
            continue
        return key
    return None


def _plain_user(row):
    return {k: row[k] for k in ("id", "email", "name", "lang", "created")}


async def send(store, notifier, key, user, lang=None, to=None, track=True):
    """Render and send one e-mail. user: row or dict. Returns (ok, error)."""
    lang = lang or user["lang"]
    u = _plain_user(user)
    send_id = store.log_email(u["id"], key, lang, ok=False) if track else None
    subject, html, text = render(store, key, u, lang, send_id)
    headers = {"List-Unsubscribe": f"<{unsub_url(store, u['id'])}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    try:
        await asyncio.to_thread(notifier.email, to or u["email"], subject, text, html=html, headers=headers,
                                sender=cfg.LIFECYCLE_FROM or None, reply_to=cfg.LIFECYCLE_REPLY_TO or cfg.CONTACT_EMAIL or None)
        if send_id:
            store.update_email_send(send_id, ok=1)
        return True, None
    except Exception as e:
        log.error("Lifecycle e-mail %s to %s failed: %s", key, to or u["email"], e)
        if send_id:
            store.update_email_send(send_id, ok=0, error=str(e))
        return False, str(e)


class Lifecycle:
    """Every 10 minutes: send due onboarding e-mails and check referral activations."""

    def __init__(self, store, notifier):
        self.store, self.notifier = store, notifier

    async def loop(self):
        await asyncio.sleep(45)
        while True:
            try:
                await self.run_once()
            except Exception:
                log.exception("Lifecycle loop error")
            await asyncio.sleep(600)

    async def run_once(self, now=None):
        now = now or time.time()
        try:
            from . import ga, metapixel
            ga.check_activations(self.store)
            metapixel.check_activations(self.store)
            await metapixel.flush(self.store)
        except Exception:
            log.exception("Meta conversion events failed")
        for r, sites in referral.check_activations(self.store):
            ref = self.store.user(r["referrer_id"])
            if ref:
                from .i18n import t
                self.store.add_notification(ref["id"], None, "referral", t(ref["lang"], "ref_nt_active", n=sites))
        if not enabled(self.store) or not self.notifier.enabled("email"):
            return
        since = started(self.store)
        for user in self.store.lifecycle_candidates(since):
            key = due(self.store, user, now)
            if key:
                await send(self.store, self.notifier, key, user)

    async def welcome(self, user_id):
        """Right after sign-up."""
        await asyncio.sleep(5)
        user = self.store.user(user_id)
        if not user or user["is_admin"] or not enabled(self.store) or not self.notifier.enabled("email") or "welcome" in disabled_keys(self.store):
            return
        if user["created"] < started(self.store):
            return
        if "welcome" not in self.store.email_sent_keys(user_id):
            await send(self.store, self.notifier, "welcome", user)


def series_rows(store, lang):
    """Admin overview of the series with counts."""
    stats = store.email_stats()
    off = disabled_keys(store)
    rows = []
    for key, hours, cond in SERIES:
        s = stats.get(key, {})
        sent, clicked = s.get("ok") or 0, s.get("clicked") or 0
        rows.append({"key": key, "day": hours // 24, "hours": hours, "cond": cond,
                     "goal": GOALS[key][1 if lang == "id" else 0], "subject_en": C[key]["en"]["subject"],
                     "subject_id": C[key]["id"]["subject"], "sent": sent, "failed": (s.get("sent") or 0) - sent,
                     "clicked": clicked, "ctr": f"{clicked * 100 / sent:.0f}%" if sent else "–", "on": key not in off})
    return rows
