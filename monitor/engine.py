"""Monitoring engine: runs checks, tracks incidents, sends alerts."""

import asyncio
import datetime as dt
import ipaddress
import logging
import smtplib
import socket
import ssl
import time
from dataclasses import dataclass
from email import policy as email_policy
from email.message import EmailMessage
from urllib.parse import urlparse

import aiohttp
from aiohttp.abc import AbstractResolver
from aiohttp.resolver import ThreadedResolver

from . import billing
from . import escalation as esc
from . import settings as cfg
from .i18n import fmt_duration, t

log = logging.getLogger("engine")


# --------------------------------------------------------------------------- safety

class PrivateAddressError(OSError):
    pass


def is_public_ip(ip):
    addr = ipaddress.ip_address(ip)
    return not (addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_multicast
                or addr.is_reserved or addr.is_unspecified)


class SafeResolver(AbstractResolver):
    """Refuses to connect to private, loopback or link-local addresses (SSRF protection).

    Every connection, including redirects, resolves through here, so a public
    hostname that later points at an internal address is also refused.
    """

    def __init__(self):
        self._inner = ThreadedResolver()

    async def resolve(self, host, port=0, family=socket.AF_INET):
        hosts = await self._inner.resolve(host, port, family)
        if not cfg.ALLOW_PRIVATE_TARGETS:
            for h in hosts:
                if not is_public_ip(h["host"]):
                    raise PrivateAddressError(f"{host} resolves to a private address")
        return hosts

    async def close(self):
        await self._inner.close()


async def host_is_public(host):
    if cfg.ALLOW_PRIVATE_TARGETS:
        return True
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, None)
    except socket.gaierror:
        return True  # unresolvable now; the check itself will report it
    return all(is_public_ip(info[4][0]) for info in infos)


# --------------------------------------------------------------------------- formatting

MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def fmt_date(ts, lang="en"):
    d = dt.datetime.fromtimestamp(ts, cfg.TZ)
    month = MONTHS_ID[d.month - 1] if lang == "id" else d.strftime("%b")
    return f"{d.day:02d} {month} {d.year}"


def fmt_time(ts, lang="en"):
    d = dt.datetime.fromtimestamp(ts, cfg.TZ)
    zone = "WIB" if cfg.TZ.key == "Asia/Jakarta" else d.strftime("%Z")
    return f"{fmt_date(ts, lang)} {d:%H:%M} {zone}"


# --------------------------------------------------------------------------- checks

@dataclass
class Result:
    ok: bool
    ts: float
    status_code: int | None = None
    response_ms: float | None = None
    error: str | None = None


def _literal_ip_blocked(url):
    """aiohttp skips the resolver for IP literals, so check those here."""
    if cfg.ALLOW_PRIVATE_TARGETS:
        return False
    host = urlparse(url).hostname or ""
    try:
        return not is_public_ip(host)
    except ValueError:
        return False  # a hostname: SafeResolver checks it


async def http_check(session, url, keyword, max_redirects=5):
    ts = time.time()
    start = time.monotonic()
    try:
        for _ in range(max_redirects + 1):
            if _literal_ip_blocked(url):
                return Result(False, ts, error="blocked: private address")
            async with session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=cfg.CHECK_TIMEOUT),
                allow_redirects=False,
                headers={"User-Agent": cfg.USER_AGENT},
            ) as r:
                if r.status in (301, 302, 303, 307, 308) and r.headers.get("Location"):
                    url = str(r.url.join(aiohttp.client.URL(r.headers["Location"])))
                    if urlparse(url).scheme not in ("http", "https"):
                        return Result(False, ts, r.status, error="redirect to unsupported scheme")
                    continue
                body = (await r.content.read(2_000_000)).decode("utf-8", "replace") if keyword else ""
                ms = (time.monotonic() - start) * 1000
                if r.status >= 400:
                    return Result(False, ts, r.status, ms, f"HTTP {r.status} {r.reason or ''}".strip())
                if keyword and keyword not in body:
                    return Result(False, ts, r.status, ms, f"keyword '{keyword}' not found on page")
                return Result(True, ts, r.status, ms)
        return Result(False, ts, error="too many redirects")
    except asyncio.TimeoutError:
        return Result(False, ts, error=f"timeout after {cfg.CHECK_TIMEOUT}s")
    except aiohttp.ClientConnectorCertificateError as e:
        return Result(False, ts, error=f"SSL certificate error: {e.certificate_error}")
    except aiohttp.ClientConnectorError as e:
        if isinstance(getattr(e, "os_error", None), PrivateAddressError) or isinstance(e.__cause__, PrivateAddressError):
            return Result(False, ts, error="blocked: private address")
        return Result(False, ts, error=f"connection failed: {e.os_error or e}")
    except PrivateAddressError:
        return Result(False, ts, error="blocked: private address")
    except aiohttp.ClientError as e:
        return Result(False, ts, error=f"{type(e).__name__}: {e}")


async def cert_expiry(host, port=443):
    if not await host_is_public(host):
        raise PrivateAddressError(host)
    ctx = ssl.create_default_context()
    _, writer = await asyncio.wait_for(
        asyncio.open_connection(host, port, ssl=ctx, server_hostname=host), cfg.CHECK_TIMEOUT
    )
    try:
        cert = writer.get_extra_info("peercert")
    finally:
        writer.close()
    return ssl.cert_time_to_seconds(cert["notAfter"])


# --------------------------------------------------------------------------- notifications

# Each alert maps to an approved WhatsApp template; the body variables are listed in order.
WA_TEMPLATES = {
    "alert_down": (cfg.WA_TEMPLATE_DOWN, ("name", "url", "reason", "time")),
    "alert_up": (cfg.WA_TEMPLATE_UP, ("name", "url", "duration", "time")),
    "alert_ssl": (cfg.WA_TEMPLATE_SSL, ("name", "url", "days", "date")),
    # An expired certificate makes the website check fail, so the "down" template covers it.
}


def wa_param(value):
    """Meta rejects template parameters with newlines, tabs or long runs of spaces."""
    text = " ".join(str(value).split())
    return text[:900] or "-"


class Alert:
    """One alert, ready for every channel: plain text for email/Telegram, a template for WhatsApp."""

    def __init__(self, subject, text, wa_template=None, wa_lang=None, wa_params=None):
        self.subject, self.text = subject, text
        self.wa_template, self.wa_lang, self.wa_params = wa_template, wa_lang, wa_params or []


class Notifier:
    def __init__(self, session, store=None):
        self.session = session
        self.store = store

    @staticmethod
    def enabled(channel):
        if channel == "telegram":
            return bool(cfg.TELEGRAM_BOT_TOKEN)
        if channel == "whatsapp":
            return bool(cfg.APICOID_API_KEY)
        return bool(cfg.SMTP_HOST)

    async def send_one(self, contact, alert):
        channel = contact["channel"]
        if channel == "telegram":
            await self.telegram(contact["target"], alert.text)
        elif channel == "whatsapp":
            if not alert.wa_template:
                return  # no WhatsApp template for this alert type
            message_id = await self.whatsapp(contact["target"], alert.wa_template, alert.wa_lang, alert.wa_params)
            if self.store and message_id:
                self.store.record_wa_message(message_id, contact["id"])
        else:
            await asyncio.to_thread(self.email, contact["target"], alert.subject, alert.text)

    async def send_all(self, contacts, alert):
        """Send to every contact on an enabled channel. Returns [(channel, ok)] for each attempt."""
        live = [c for c in contacts if self.enabled(c["channel"])]
        if not live:
            log.warning("No deliverable contact, alert only logged:\n%s", alert.text)
            return []
        out = []
        for c, r in zip(live, await asyncio.gather(*[self.send_one(c, alert) for c in live], return_exceptions=True)):
            if isinstance(r, Exception):
                log.error("Alert delivery to %s %s failed: %s", c["channel"], c["target"], r)
                if self.store:
                    self.store.set_contact_status(c["id"], "failed", str(r)[:300])
            out.append((c["channel"], not isinstance(r, Exception)))
        return out

    async def telegram(self, chat_id, text):
        url = f"https://api.telegram.org/bot{cfg.TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        async with self.session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as r:
            if r.status != 200:
                data = await r.json(content_type=None)
                raise RuntimeError(data.get("description", f"HTTP {r.status}"))

    async def whatsapp(self, phone, template, lang_code, params):
        """Send an approved template through Api.co.id. Returns the message id."""
        body = {
            "phone_number": phone,
            "channel": "whatsapp",
            "message_type": "template",
            "template": {
                "name": template,
                "language": {"code": lang_code},
                "components": [{"type": "body", "parameters": [{"type": "text", "text": wa_param(p)} for p in params]}],
            },
        }
        if cfg.WHATSAPP_PHONE_NUMBER_ID:
            body["whatsapp_phone_number_id"] = cfg.WHATSAPP_PHONE_NUMBER_ID
        headers = {"Authorization": f"Bearer {cfg.APICOID_API_KEY}", "Content-Type": "application/json"}
        async with self.session.post(f"{cfg.APICOID_BASE_URL}/messages/send", json=body, headers=headers,
                                     timeout=aiohttp.ClientTimeout(total=20)) as r:
            try:
                data = await r.json(content_type=None)
            except Exception:
                data = {"message": (await r.text())[:300]}
            if r.status >= 300 or (isinstance(data, dict) and data.get("success") is False):
                err = data.get("error") if isinstance(data, dict) else None
                if isinstance(err, dict):
                    err = err.get("message") or err
                raise RuntimeError(f"WhatsApp HTTP {r.status}: {err or data.get('message') or data}")
        payload = data.get("data", data) if isinstance(data, dict) else {}
        return payload.get("message_id") if isinstance(payload, dict) else None

    @staticmethod
    def email(to, subject, text, html=None, headers=None, sender=None, reply_to=None):
        # long ASCII headers (List-Unsubscribe URLs) must stay plain: fold at 998, not encode at 78
        msg = EmailMessage(policy=email_policy.SMTP.clone(max_line_length=998))
        msg["Subject"] = subject
        msg["From"] = sender or cfg.SMTP_FROM
        msg["To"] = to
        if reply_to:
            msg["Reply-To"] = reply_to
        for k, v in (headers or {}).items():
            msg[k] = v
        msg.set_content(text, cte="quoted-printable")
        if html:
            msg.add_alternative(html, subtype="html", cte="quoted-printable")
        if cfg.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(cfg.SMTP_HOST, cfg.SMTP_PORT, timeout=20)
        else:
            server = smtplib.SMTP(cfg.SMTP_HOST, cfg.SMTP_PORT, timeout=20)
            if cfg.SMTP_STARTTLS:
                server.starttls()
        with server as s:
            if cfg.SMTP_USER:
                s.login(cfg.SMTP_USER, cfg.SMTP_PASS)
            s.send_message(msg)


def alert_lang(user):
    """Language for alerts (WhatsApp, Telegram, e-mail): the user's choice, Bahasa Indonesia until they choose."""
    if not user:
        return "id"
    try:
        chosen = user["alert_lang"]
    except (KeyError, IndexError):
        chosen = None
    return chosen if chosen in ("id", "en") else "id"


def wa_lang(lang):
    """The language the WhatsApp template is sent in: the user's own if approved, else the first approved one."""
    langs = cfg.WA_TEMPLATE_LANGS or ["id"]
    return lang if lang in langs else langs[0]


def build_alert(key, tag, lang, site_name, url, wa_kw=None, **kw):
    """Assemble the text and WhatsApp template for one alert in the user's language.
    wa_kw: the same values formatted in the WhatsApp template language, when that differs from the user's."""
    text = t(lang, key, name=site_name, url=url, **kw)
    values = {"name": site_name, "url": url, **kw, **(wa_kw or {})}
    template, fields = WA_TEMPLATES.get(key, (None, ()))
    wl = wa_lang(lang)
    return Alert(
        subject=f"{tag} {site_name}",
        text=text,
        wa_template=template or None,
        wa_lang=cfg.WA_LANG_ID if wl == "id" else cfg.WA_LANG_EN,
        wa_params=[values.get(f, "") for f in fields],
    )


# --------------------------------------------------------------------------- engine

class Engine:
    def __init__(self, store, check_session, notifier, api_session):
        self.store = store
        self.check_session = check_session  # uses SafeResolver
        self.api_session = api_session      # Telegram API etc.
        self.notifier = notifier
        self.on_cap = None  # set by __main__: tell the admins once when an account hits a daily cap
        self.sem = asyncio.Semaphore(cfg.MAX_CONCURRENT_CHECKS)
        self.running = set()

    async def scheduler(self):
        while True:
            try:
                now = time.time()
                for site in self.store.due_sites(now, billing.GRACE_DAYS * billing.DAY):
                    if site["id"] in self.running:
                        continue
                    every = max(site["interval"], billing.PLANS.get(site["plan"], billing.PLANS["business"])["interval"])
                    self.store.schedule(site["id"], now + every)
                    self.running.add(site["id"])
                    asyncio.create_task(self._run(site["id"]))
            except Exception:
                log.exception("Scheduler error")
            await asyncio.sleep(2)

    async def _run(self, site_id):
        try:
            async with self.sem:
                await self.check_site(site_id)
        except Exception:
            log.exception("Check failed for site %s", site_id)
        finally:
            self.running.discard(site_id)

    async def check_site(self, site_id):
        site = self.store.site(site_id)
        if site is None or site["paused"]:
            return None
        # Keyword (defacement) checks are a Business feature.
        keyword = site["keyword"] if billing.limits(self.store.subscription(site["user_id"]))["keyword"] else None
        res = await http_check(self.check_session, site["url"], keyword)
        attempt = 0
        while not res.ok and attempt < cfg.RETRIES and not res.error.startswith("blocked"):
            attempt += 1
            await asyncio.sleep(cfg.RETRY_DELAY)
            res = await http_check(self.check_session, site["url"], keyword)
        site = self.store.site(site_id)  # may have been deleted or paused meanwhile
        if site is None or site["paused"]:
            return None
        self.store.record_check(site_id, res)
        await self.update_state(site, res)
        if not res.ok:
            # While down, re-check quickly so each escalation step fires on time (any plan).
            self.store.schedule(site_id, time.time() + esc.defaults(self.store)["recheck"])
        return res

    def _log_sends(self, incident_id, kind, channels, results, ts, detail):
        """One timeline entry per channel: how many contacts got it and how many deliveries failed."""
        results = results or []
        for ch in sorted(channels):
            ok = sum(1 for c, good in results if c == ch and good)
            bad = sum(1 for c, good in results if c == ch and not good)
            self.store.add_incident_event(incident_id, kind, ts, channel=ch, detail=detail, ok=ok, failed=bad)

    def _note(self, site, kind, key, lang, ts, **kw):
        """Dashboard notification: every outage shows up here first, whatever the escalation step."""
        self.store.add_notification(site["user_id"], site["id"], kind,
                                    t(lang, key, name=site["name"], **kw), ts)

    async def update_state(self, site, res):
        incident = self.store.open_incident(site["id"])
        user = self.store.user(site["user_id"])
        lang = user["lang"] if user else cfg.DEFAULT_LANG
        if not res.ok:
            if incident is None:
                prev = self.store.last_incident(site["id"])
                flap = esc.defaults(self.store)["flap"]
                if prev and prev["ended"] and res.ts - prev["ended"] <= flap:
                    # Down again within minutes of recovering: same incident, so the ladder does not restart.
                    self.store.reopen_incident(prev["id"])
                    self.store.add_incident_event(prev["id"], "flap", res.ts, detail=res.error)
                    log.warning("DOWN again %s (flapping, incident %s reopened)", site["name"], prev["id"])
                    self._note(site, "down", "nt_flap", lang, res.ts, reason=res.error)
                else:
                    self.store.start_incident(site["id"], res.ts, res.error)
                    self.store.add_incident_event(self.store.open_incident(site["id"])["id"], "down", res.ts, detail=res.error)
                    log.warning("DOWN %s (%s): %s", site["name"], site["url"], res.error)
                    self._note(site, "down", "nt_down", lang, res.ts, reason=res.error)
                incident = self.store.open_incident(site["id"])
            await self.escalate(site, incident, res.ts, user)
        elif incident is not None:
            self.store.end_incident(incident["id"], res.ts)
            self.store.add_incident_event(incident["id"], "up", res.ts)
            duration = res.ts - incident["started"]
            log.info("UP %s", site["name"])
            self._note(site, "up", "nt_up", lang, res.ts, duration=fmt_duration(duration, lang))
            sent = esc.sent_of(incident)
            if sent:  # recovery goes only to the channels that heard about the outage
                results = await self.alert(site, "alert_up", "[UP]", ts=res.ts, duration_seconds=duration, channels=sent)
                self._log_sends(incident["id"], "alert", sent, results, res.ts, "up")

    async def escalate(self, site, incident, now, user=None):
        """Alert the channels whose step the outage has reached; on plans with reminders, repeat on Telegram and
        e-mail while it lasts."""
        user = user or self.store.user(site["user_id"])
        lim = billing.limits(self.store.subscription(site["user_id"]))
        lad = esc.ladder(self.store, user, lim, site)
        elapsed = now - incident["started"]
        sent = esc.sent_of(incident)
        new = esc.due(lad, elapsed, sent)
        if new:
            self.store.set_incident_sent(incident["id"], sent | set(new))
            log.info("Escalate %s after %ds: %s", site["name"], int(elapsed), ",".join(new))
            results = await self.alert(site, "alert_down", "[DOWN]", ts=incident["started"], reason=incident["reason"],
                                       channels=set(new))
            self._log_sends(incident["id"], "alert", new, results, now, "down")
            return
        if lad["reminder"] and sent - {"whatsapp"} and not incident["acked_at"]:
            last = incident["last_reminder"] or incident["started"]
            if now - last >= lad["reminder"]:
                self.store.set_incident_reminded(incident["id"], now)
                lang = user["lang"] if user else cfg.DEFAULT_LANG
                self._note(site, "still_down", "nt_still", lang, now, duration=fmt_duration(elapsed, lang))
                results = await self.alert(site, "alert_still_down", "[STILL DOWN]", ts=incident["started"],
                                           duration_seconds=elapsed, reason=incident["reason"], channels=sent - {"whatsapp"})
                self._log_sends(incident["id"], "reminder", sent - {"whatsapp"}, results, now, "still_down")
        # The AI phone call step (lad["call"]) is not live yet: nothing to send.

    async def alert(self, site, key, tag, ts=None, duration_seconds=None, expires=None, channels=None, **kw):
        user = self.store.user(site["user_id"])
        lang = alert_lang(user)
        if ts is not None:
            kw["time"] = fmt_time(ts, lang)
        if duration_seconds is not None:
            kw["duration"] = fmt_duration(duration_seconds, lang)
        if expires is not None:
            kw["date"] = fmt_date(expires, lang)
        wl, wa_kw = wa_lang(lang), None
        if wl != lang:  # WhatsApp goes out in the template's language: format its values the same way
            wa_kw = {}
            if ts is not None:
                wa_kw["time"] = fmt_time(ts, wl)
            if duration_seconds is not None:
                wa_kw["duration"] = fmt_duration(duration_seconds, wl)
            if expires is not None:
                wa_kw["date"] = fmt_date(expires, wl)
        alert = build_alert(key, tag, lang, site["name"], site["url"], wa_kw=wa_kw, **kw)
        lim = billing.limits(self.store.subscription(site["user_id"]))
        # Only as many people as the plan allows (oldest first); each gets the alert on all of their channels.
        contacts = self.store.alert_contacts(site["user_id"], lim["contacts"])
        if not lim["whatsapp"]:
            contacts = [c for c in contacts if c["channel"] != "whatsapp"]
        if channels is not None:
            contacts = [c for c in contacts if c["channel"] in channels]
        if lim.get("routing"):  # Managed: a person may opt out of some channels
            contacts = [c for c in contacts if c["channel"] not in (c["channels_off"] or "").split(",")]
        contacts = self.gate(user, contacts)
        if not contacts:
            return []
        return await self.notifier.send_all(contacts, alert)

    def gate(self, user, contacts):
        """Costly channels need a verified e-mail, and WhatsApp has a daily cap per account."""
        from . import abuse
        if not abuse.is_verified(user):
            return [c for c in contacts if c["channel"] not in ("whatsapp", "email")]
        wa = [c for c in contacts if c["channel"] == "whatsapp"]
        if not wa:
            return contacts
        cap = abuse.caps(self.store)["wa"]
        allowed = min(len(wa), max(0, cap - abuse.used(self.store, user["id"], "wa")))
        if allowed:
            abuse.take(self.store, user["id"], "wa", cap, allowed)
        if allowed < len(wa):
            skip = {id(c) for c in wa[allowed:]}
            contacts = [c for c in contacts if id(c) not in skip]
            self.cap_hit(user, "wa", cap)
        return contacts

    def cap_hit(self, user, kind, cap):
        from . import abuse
        if not abuse.first_hit_today(self.store, user["id"], kind):
            return
        lang = user["lang"]
        self.store.add_notification(user["id"], None, "limit", t(lang, f"cap_{kind}_note", n=cap))
        log.warning("Daily %s cap (%d) reached for %s", kind, cap, user["email"])
        if self.on_cap:
            try:
                self.on_cap(user, kind, cap)
            except Exception:
                log.exception("cap notice failed")

    async def ssl_loop(self, every=6 * 3600):
        await asyncio.sleep(20)
        while True:
            for site in self.store.https_sites(time.time(), billing.GRACE_DAYS * billing.DAY):
                try:
                    await self.check_ssl(site)
                except Exception as e:
                    self.store.set_ssl(site["id"], None, str(e)[:200])
            await asyncio.sleep(every)

    async def check_ssl(self, site):
        parsed = urlparse(site["url"])
        expires = await cert_expiry(parsed.hostname, parsed.port or 443)
        days = int((expires - time.time()) // 86400)
        today = dt.datetime.now(cfg.TZ).date().isoformat()
        prev = self.store.ssl_status(site["id"])
        self.store.set_ssl(site["id"], expires, None)
        if days > cfg.SSL_WARN_DAYS or (prev and prev["last_warned"] == today):
            return
        user = self.store.user(site["user_id"])
        lang = user["lang"] if user else cfg.DEFAULT_LANG
        self._note(site, "ssl", "nt_ssl_expired" if days < 0 else "nt_ssl", lang, time.time(), days=days,
                   date=fmt_date(expires, lang))
        await self.alert(site, "alert_ssl_expired" if days < 0 else "alert_ssl", "[SSL]", days=days, expires=expires)
        self.store.set_ssl(site["id"], expires, None, last_warned=today)

    async def prune_loop(self):
        while True:
            await asyncio.sleep(24 * 3600)
            log.info("Pruned %d old checks", self.store.prune(cfg.KEEP_DAYS))
            self.store.prune_consents()  # consent records are kept two years as proof, then removed

    async def telegram_listener(self):
        """Replies to /start with the chat ID, so users can paste it into the dashboard."""
        if not cfg.TELEGRAM_BOT_TOKEN:
            return
        base = f"https://api.telegram.org/bot{cfg.TELEGRAM_BOT_TOKEN}"
        offset = 0
        while True:
            try:
                async with self.api_session.get(
                    f"{base}/getUpdates", params={"timeout": 50, "offset": offset},
                    timeout=aiohttp.ClientTimeout(total=60),
                ) as r:
                    data = await r.json(content_type=None)
                for upd in data.get("result", []):
                    offset = upd["update_id"] + 1
                    msg = upd.get("message") or {}
                    text = (msg.get("text") or "").strip()
                    if text.startswith("/start") or text.startswith("/id"):
                        chat_id = msg["chat"]["id"]
                        reply = (f"{cfg.APP_NAME}\nChat ID: {chat_id}\n\n"
                                 f"Paste this number into Alert contacts in your dashboard.\n"
                                 f"Tempel angka ini di menu Kontak notifikasi pada dasbor Anda.")
                        await self.notifier.telegram(chat_id, reply)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log.warning("Telegram listener: %s", e)
                await asyncio.sleep(10)
