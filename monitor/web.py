"""Web interface: landing page, accounts, client dashboard."""

import datetime as dt
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode, urlparse

from aiohttp import web
from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import settings as cfg
from .engine import build_alert, fmt_time, host_is_public
from .i18n import LANGS, fmt_duration, t

HERE = Path(__file__).parent
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TG_RE = re.compile(r"^-?\d{5,20}$")
WA_RE = re.compile(r"^[1-9]\d{8,14}$")
log = logging.getLogger("web")


def normalize_wa(number):
    """Accept 0812..., +62 812-..., 62812... and return 62812... (digits only, country code first)."""
    digits = re.sub(r"[\s\-().+]", "", number or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    elif digits.startswith("8"):
        digits = "62" + digits
    return digits if WA_RE.match(digits) else None
INTERVALS = (1, 2, 5, 10, 15, 30)  # minutes offered in the form

env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]))


# --------------------------------------------------------------------------- helpers

def client_ip(request):
    if cfg.TRUST_PROXY:
        fwd = request.headers.get("X-Forwarded-For", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.remote or "?"


class LoginLimiter:
    """At most 5 failed logins per IP+email in 15 minutes."""

    def __init__(self, limit=5, window=900):
        self.limit, self.window = limit, window
        self.fails = defaultdict(list)

    def _key(self, request, email):
        return f"{client_ip(request)}|{email.lower()}"

    def blocked(self, request, email):
        now = time.time()
        k = self._key(request, email)
        self.fails[k] = [x for x in self.fails[k] if now - x < self.window]
        return len(self.fails[k]) >= self.limit

    def fail(self, request, email):
        self.fails[self._key(request, email)].append(time.time())

    def clear(self, request, email):
        self.fails.pop(self._key(request, email), None)


def safe_next(value, default="/app"):
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return default


def ago(ts, lang):
    if not ts:
        return "–"
    return t(lang, "ago", v=fmt_duration(time.time() - ts, lang))


def pct(v):
    return "–" if v is None else f"{v:.2f}%"


def ms(v):
    return "–" if v is None else f"{v:.0f} ms"


def chart_path(series, width=640, height=120, pad=8):
    """SVG path + point markers for the response-time chart; gaps where there is no data."""
    vals = [v for v in series if v is not None]
    if not vals:
        return "", [], 0
    top = max(vals) * 1.15 or 1
    step = (width - 2 * pad) / max(len(series) - 1, 1)
    d, points, pen = [], [], False
    for i, v in enumerate(series):
        if v is None:
            pen = False
            continue
        x = pad + i * step
        y = height - pad - (v / top) * (height - 2 * pad)
        d.append(f"{'L' if pen else 'M'}{x:.1f} {y:.1f}")
        points.append((round(x, 1), round(y, 1)))
        pen = True
    return " ".join(d), points, top


# --------------------------------------------------------------------------- app

def build_app(store, engine, notifier):
    limiter = LoginLimiter()

    def lang_of(request):
        user = request.get("user")
        if user:
            return user["lang"]
        lang = request.cookies.get("lang")
        return lang if lang in LANGS else cfg.DEFAULT_LANG

    def render(request, template, status=200, **ctx):
        lang = lang_of(request)
        user = request.get("user")
        anon_csrf = request.get("anon_csrf")
        ctx.update(
            lang=lang,
            tr=lambda key, **kw: t(lang, key, **kw),
            app_name=cfg.APP_NAME,
            company_name=cfg.COMPANY_NAME,
            contact_email=cfg.CONTACT_EMAIL,
            contact_whatsapp=cfg.CONTACT_WHATSAPP,
            allow_signup=cfg.ALLOW_SIGNUP,
            user=user,
            csrf=user["csrf"] if user else anon_csrf,
            path=request.path_qs,
            year=dt.datetime.now(cfg.TZ).year,
            msg=t(lang, request.query["msg"]) if request.query.get("msg") in _MSG_KEYS else None,
            msg_ok=request.query.get("ok") == "1",
        )
        resp = web.Response(text=env.get_template(template).render(**ctx), content_type="text/html", status=status)
        if anon_csrf and request.cookies.get("csrf_anon") != anon_csrf:
            resp.set_cookie("csrf_anon", anon_csrf, httponly=True, samesite="Lax", secure=cfg.SECURE_COOKIES)
        return resp

    def redirect(location, **query):
        if query:
            location += ("&" if "?" in location else "?") + urlencode(query)
        raise web.HTTPSeeOther(location)

    async def form(request):
        data = await request.post()
        return {k: (v.strip() if isinstance(v, str) else v) for k, v in data.items()}

    def check_csrf(request, data):
        expected = request["user"]["csrf"] if request.get("user") else request.cookies.get("csrf_anon", "")
        if not expected or not hmac.compare_digest(str(data.get("csrf", "")), expected):
            raise web.HTTPForbidden(text="Invalid form token. Go back, reload the page and try again.")

    # middleware ------------------------------------------------------------
    @web.middleware
    async def session_mw(request, handler):
        request["user"] = store.session(request.cookies.get("sid"))
        if not request["user"]:
            request["anon_csrf"] = request.cookies.get("csrf_anon") or secrets.token_urlsafe(24)
        if request.path.startswith("/app") and not request["user"]:
            redirect("/login", next=request.path_qs)
        resp = await handler(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; "
            "font-src 'self'; script-src 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        if request.path.startswith("/app"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    # public ----------------------------------------------------------------
    async def landing(request):
        return render(request, "landing.html")

    async def set_lang(request):
        code = request.match_info["code"]
        if code not in LANGS:
            raise web.HTTPNotFound()
        if request.get("user"):
            store.set_user_lang(request["user"]["id"], code)
        resp = web.HTTPSeeOther(safe_next(request.query.get("next"), "/"))
        resp.set_cookie("lang", code, max_age=365 * 86400, samesite="Lax", secure=cfg.SECURE_COOKIES)
        raise resp

    async def healthz(request):
        return web.Response(text="ok")

    # auth ------------------------------------------------------------------
    def start_session(user_id, next_url):
        token = store.create_session(user_id, cfg.SESSION_DAYS)
        resp = web.HTTPSeeOther(safe_next(next_url))
        resp.set_cookie("sid", token, max_age=cfg.SESSION_DAYS * 86400, httponly=True,
                        samesite="Lax", secure=cfg.SECURE_COOKIES)
        return resp

    async def login_page(request):
        if request.get("user"):
            redirect("/app")
        return render(request, "auth.html", mode="login", values={}, next=request.query.get("next", ""))

    async def login_post(request):
        data = await form(request)
        check_csrf(request, data)
        email = data.get("email", "")
        lang = lang_of(request)
        if limiter.blocked(request, email):
            return render(request, "auth.html", 429, mode="login", error=t(lang, "err_locked"),
                          values={"email": email}, next=data.get("next", ""))
        user = store.user_by_email(email)
        from .db import verify_password
        if not user or not verify_password(data.get("password", ""), user["password_hash"]):
            limiter.fail(request, email)
            return render(request, "auth.html", 400, mode="login", error=t(lang, "err_login"),
                          values={"email": email}, next=data.get("next", ""))
        limiter.clear(request, email)
        raise start_session(user["id"], data.get("next"))

    async def signup_page(request):
        if request.get("user"):
            redirect("/app")
        return render(request, "auth.html", mode="signup", values={}, next="")

    async def signup_post(request):
        data = await form(request)
        check_csrf(request, data)
        lang = lang_of(request)
        if not cfg.ALLOW_SIGNUP:
            raise web.HTTPForbidden()
        email, name = data.get("email", "").lower(), data.get("name", "")
        password, company = data.get("password", ""), data.get("company", "")
        error = None
        if not name:
            error = t(lang, "err_name")
        elif not EMAIL_RE.match(email) or len(email) > 200:
            error = t(lang, "err_email")
        elif len(password) < 10:
            error = t(lang, "err_password")
        elif store.user_by_email(email):
            error = t(lang, "err_exists")
        if error:
            return render(request, "auth.html", 400, mode="signup", error=error,
                          values={"email": email, "name": name, "company": company}, next="")
        user_id = store.create_user(email, name[:100], company[:100], password, lang,
                                    is_admin=email in cfg.ADMIN_EMAILS)
        raise start_session(user_id, "/app")

    async def logout(request):
        data = await form(request)
        if request.get("user"):
            check_csrf(request, data)
            store.delete_session(request.cookies.get("sid"))
        resp = web.HTTPSeeOther("/")
        resp.del_cookie("sid")
        raise resp

    # dashboard -------------------------------------------------------------
    def site_rows(user, lang):
        now = time.time()
        rows = []
        for s in store.sites_for(user["id"]):
            last = store.last_check(s["id"])
            incident = store.open_incident(s["id"])
            up30, _ = store.uptime(s["id"], now - 30 * 86400)
            _, ms24 = store.uptime(s["id"], now - 86400)
            sslrow = store.ssl_status(s["id"])
            if s["paused"]:
                state = "paused"
            elif incident:
                state = "down"
            elif last is None:
                state = "pending"
            else:
                state = "up"
            ssl_text, ssl_note, ssl_warn = "–", "", False
            if sslrow and sslrow["expires"]:
                days = int((sslrow["expires"] - now) // 86400)
                ssl_text = dt.datetime.fromtimestamp(sslrow["expires"], cfg.TZ).strftime("%d %b %Y")
                ssl_note = t(lang, "ssl_expired") if days < 0 else t(lang, "ssl_days", n=days)
                ssl_warn = days <= cfg.SSL_WARN_DAYS
            rows.append({
                "id": s["id"], "name": s["name"], "url": s["url"], "state": state,
                "state_label": t(lang, f"st_{state}"),
                "reason": incident["reason"] if incident else None,
                "since": fmt_time(incident["started"]) if incident else None,
                "down_for": fmt_duration(now - incident["started"], lang) if incident else None,
                "uptime": pct(up30), "uptime_raw": up30,
                "resp": (f"HTTP {last['status_code']}" if last and last["status_code"] and last["status_code"] >= 400
                         else ms(last["response_ms"]) if last else "–"),
                "avg24": ms24,
                "ssl": ssl_text, "ssl_note": ssl_note, "ssl_warn": ssl_warn,
                "last": ago(last["ts"], lang) if last else "–",
                "paused": bool(s["paused"]), "keyword": s["keyword"],
                "interval_min": s["interval"] // 60,
            })
        return rows

    async def dashboard(request, error=None, values=None, status=200):
        user = request["user"]
        lang = user["lang"]
        rows = site_rows(user, lang)
        now = time.time()
        active = [r for r in rows if not r["paused"]]
        ups = [r["uptime_raw"] for r in active if r["uptime_raw"] is not None]
        avgs = [r["avg24"] for r in active if r["avg24"] is not None]
        series = store.response_series([r["id"] for r in active], now - 86400)
        path, points, top = chart_path(series)
        # Shaded area only when the line has no gaps (one segment).
        area = (f"{path} L{points[-1][0]} 112 L{points[0][0]} 112Z"
                if path and path.count("M") == 1 and len(points) > 1 else "")
        incidents = [incident_view(i, lang) for i in store.incidents_for(user["id"], 6)]
        return render(
            request, "dashboard.html", status,
            page="overview", rows=rows, down=[r for r in rows if r["state"] == "down"],
            stat_sites=len(rows), stat_down=sum(r["state"] == "down" for r in rows),
            stat_uptime=pct(sum(ups) / len(ups)) if ups else "–",
            stat_resp=ms(sum(avgs) / len(avgs)) if avgs else "–",
            chart_path=path, chart_area=area, chart_points=points, chart_top=f"{top:.0f} ms" if top else "",
            incidents=incidents, contacts_count=len(store.contacts_for(user["id"])),
            max_sites=cfg.MAX_SITES_PER_USER, intervals=[m for m in INTERVALS if m * 60 >= cfg.MIN_INTERVAL],
            error=error, values=values or {}, open_add=bool(error) or not rows,
        )

    def incident_view(i, lang):
        end = i["ended"] or time.time()
        return {
            "site": i["site_name"], "url": i["site_url"], "reason": i["reason"],
            "started": fmt_time(i["started"]), "ongoing": i["ended"] is None,
            "duration": fmt_duration(end - i["started"], lang),
        }

    async def add_site(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        url, name, keyword = data.get("url", ""), data.get("name", ""), data.get("keyword", "")
        try:
            minutes = int(data.get("interval", "1"))
        except ValueError:
            minutes = 1
        interval = max(minutes * 60, cfg.MIN_INTERVAL)
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or len(url) > 500:
            return await dashboard(request, t(lang, "err_url"), data, 400)
        if not await host_is_public(parsed.hostname):
            return await dashboard(request, t(lang, "err_private"), data, 400)
        if store.count_sites(user["id"]) >= cfg.MAX_SITES_PER_USER:
            return await dashboard(request, t(lang, "err_limit", max=cfg.MAX_SITES_PER_USER), data, 400)
        store.add_site(user["id"], (name or parsed.hostname)[:100], url, keyword[:200] or None, interval)
        redirect("/app", msg="site_added", ok="1")

    async def site_action(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        site_id = int(request.match_info["id"])
        action = request.match_info["action"]
        if not store.site(site_id, user["id"]):
            raise web.HTTPNotFound()
        if action == "delete":
            store.delete_site(site_id, user["id"])
        elif action == "pause":
            store.set_paused(site_id, user["id"], True)
        elif action == "resume":
            store.set_paused(site_id, user["id"], False)
        elif action == "check":
            store.schedule(site_id, 0)
        else:
            raise web.HTTPNotFound()
        redirect("/app")

    async def incidents_page(request):
        user = request["user"]
        items = [incident_view(i, user["lang"]) for i in store.incidents_for(user["id"], 200)]
        return render(request, "incidents.html", page="incidents", incidents=items)

    # contacts --------------------------------------------------------------
    async def contacts_page(request, error=None, values=None, status=200):
        user = request["user"]
        bot = f"@{cfg.TELEGRAM_BOT_USERNAME}" if cfg.TELEGRAM_BOT_USERNAME else "the bot"
        return render(
            request, "contacts.html", status, page="contacts",
            contacts=store.contacts_for(user["id"]), error=error, values=values or {},
            tg_on=notifier.enabled("telegram"), email_on=notifier.enabled("email"),
            wa_on=notifier.enabled("whatsapp"), wa_number=cfg.WHATSAPP_NUMBER,
            tg_help=t(user["lang"], "tg_help", bot=bot),
            notice=request.query.get("notice"),
        )

    async def add_contact(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        channel, target, label = data.get("channel"), data.get("target", ""), data.get("label", "")[:60]
        if channel == "email" and not EMAIL_RE.match(target):
            return await contacts_page(request, t(lang, "err_email"), data, 400)
        if channel == "telegram" and not TG_RE.match(target):
            return await contacts_page(request, t(lang, "err_tg"), data, 400)
        if channel == "whatsapp":
            target = normalize_wa(target)
            if not target:
                return await contacts_page(request, t(lang, "err_wa"), data, 400)
        if channel not in ("email", "telegram", "whatsapp"):
            raise web.HTTPBadRequest()
        store.add_contact(user["id"], channel, target.lower() if channel == "email" else target, label or None)
        redirect("/app/contacts", msg="saved", ok="1")

    async def contact_action(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        contact = store.contact(int(request.match_info["id"]), user["id"])
        if not contact:
            raise web.HTTPNotFound()
        if request.match_info["action"] == "delete":
            store.delete_contact(contact["id"], user["id"])
            redirect("/app/contacts")
        if not notifier.enabled(contact["channel"]):
            redirect("/app/contacts", notice=t(lang, "channel_off", channel=contact["channel"].title()))
        try:
            if contact["channel"] == "whatsapp":
                # WhatsApp only allows approved templates: send the "back online" template with test values.
                test = build_alert("alert_up", "[TEST]", lang, t(lang, "wa_test_site"), cfg.BASE_URL,
                                   duration=t(lang, "wa_test_duration"), time=fmt_time(time.time(), lang))
            else:
                test = build_alert("alert_test", "[TEST]", lang, cfg.APP_NAME, cfg.BASE_URL, app=cfg.APP_NAME)
            await notifier.send_one(contact, test)
            redirect("/app/contacts", notice=t(lang, "test_sent", target=contact["target"]), ok="1")
        except web.HTTPException:
            raise
        except Exception as e:
            redirect("/app/contacts", notice=t(lang, "test_failed", target=contact["target"], error=str(e)[:150]))

    # settings --------------------------------------------------------------
    async def settings_page(request, error=None, status=200):
        return render(request, "settings.html", status, page="settings", error=error)

    async def settings_post(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        which = request.match_info["which"]
        if which == "profile":
            name = data.get("name", "")[:100] or user["name"]
            store.update_profile(user["id"], name, data.get("company", "")[:100])
            if data.get("lang") in LANGS:
                store.set_user_lang(user["id"], data["lang"])
            redirect("/app/settings", msg="saved", ok="1")
        if which == "password":
            from .db import verify_password
            if not verify_password(data.get("current", ""), user["password_hash"]):
                return await settings_page(request, t(user["lang"], "err_current_pw"), 400)
            if len(data.get("new", "")) < 10:
                return await settings_page(request, t(user["lang"], "err_password"), 400)
            store.set_password(user["id"], data["new"])
            resp = web.HTTPSeeOther("/login?" + urlencode({"msg": "pw_changed"}))
            resp.del_cookie("sid")
            raise resp
        raise web.HTTPNotFound()

    # webhooks --------------------------------------------------------------
    async def apicoid_webhook(request):
        """Delivery events from Api.co.id, signed with HMAC-SHA256 of the raw body (X-Webhook-Signature)."""
        secret = cfg.APICOID_WEBHOOK_SECRET
        if not secret:
            raise web.HTTPNotFound()
        raw = await request.read()
        expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
        signature = request.headers.get("X-Webhook-Signature", "").strip().lower()
        if signature.startswith("sha256="):
            signature = signature[7:]
        if not hmac.compare_digest(signature, expected):
            log.warning("Rejected webhook with a bad signature from %s", client_ip(request))
            raise web.HTTPForbidden()
        try:
            payload = json.loads(raw)
        except ValueError:
            raise web.HTTPBadRequest()
        event = str(payload.get("event", ""))
        data = payload.get("data") or {}
        if event in ("message.sent", "message.delivered", "message.read", "message.failed") and data.get("message_id"):
            error = data.get("error") or data.get("error_message") or data.get("reason")
            if isinstance(error, dict):
                error = error.get("message") or json.dumps(error)[:300]
            store.update_wa_status(str(data["message_id"]), event.split(".", 1)[1], str(error)[:300] if error else None)
            if event == "message.failed":
                log.warning("WhatsApp message %s failed: %s", data["message_id"], error)
        return web.json_response({"ok": True})

    # api -------------------------------------------------------------------
    async def api_status(request):
        user = request["user"]
        rows = site_rows(user, "en")
        keep = ("name", "url", "state", "reason", "uptime", "resp", "ssl", "last")
        return web.json_response([{k: r[k] for k in keep} for r in rows])

    app = web.Application(middlewares=[session_mw], client_max_size=64 * 1024)
    app.add_routes([
        web.get("/", landing),
        web.get("/healthz", healthz),
        web.get("/lang/{code}", set_lang),
        web.get("/login", login_page), web.post("/login", login_post),
        web.get("/signup", signup_page), web.post("/signup", signup_post),
        web.post("/logout", logout),
        web.get("/app", dashboard),
        web.post("/app/sites", add_site),
        web.post(r"/app/sites/{id:\d+}/{action:delete|pause|resume|check}", site_action),
        web.get("/app/incidents", incidents_page),
        web.get("/app/contacts", contacts_page),
        web.post("/app/contacts", add_contact),
        web.post(r"/app/contacts/{id:\d+}/{action:delete|test}", contact_action),
        web.get("/app/settings", settings_page),
        web.post("/app/settings/{which:profile|password}", settings_post),
        web.get("/app/api/status", api_status),
        web.post("/webhooks/apicoid", apicoid_webhook),
        web.static("/static", HERE / "static"),
    ])
    return app


_MSG_KEYS = {"site_added", "saved", "pw_changed"}
