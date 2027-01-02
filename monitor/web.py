"""Web interface: landing page, accounts, client dashboard."""

import asyncio
import os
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

from . import admin as admin_mod
from . import content_admin, mcp, public
from . import escalation as esc
from . import pricing as pr
from . import report
from . import usecases
from . import geo, legal, site
from . import billing as bl
from . import lifecycle as lc
from . import abuse, ga, metapixel, perf, proofs
from . import midtrans as mt
from . import referral as rf
from . import settings as cfg
from .engine import build_alert, fmt_date, fmt_time, host_is_public, wa_lang, alert_lang
from .i18n import LANGS, fmt_duration, sites_label, t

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
# Cache-busting stamp for /static/style.css and app.js: changes whenever either file changes.
env.globals["asset_v"] = hashlib.sha256(
    b"".join((HERE / "static" / f).read_bytes() for f in ("style.css", "app.js"))).hexdigest()[:10]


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

    def ip_failed(self, request):
        """Any failed login from this IP in the window (then the human check is shown on the login form)."""
        now, ip = time.time(), client_ip(request) + "|"
        return any(k.startswith(ip) and any(now - x < self.window for x in v) for k, v in self.fails.items())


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

def build_app(store, engine, notifier, billing=None, lifecycle=None):
    limiter = LoginLimiter()
    mt.ensure_schema(store)

    def lang_of(request):
        """Logged-in users: their setting. Visitors: ?lang= (shareable/indexable URL) > their EN/ID choice (cookie)
        > country of their IP address (Indonesia -> id, elsewhere -> en) > browser language."""
        user = request.get("user")
        if user:
            return user["lang"]
        if "lang" not in request:
            q, c = request.query.get("lang"), request.cookies.get("lang")
            if q in LANGS:
                request["lang"] = q
            elif c in LANGS:
                request["lang"] = c
            elif store.get_setting("cfg_geo_lang", "1") == "1":
                request["lang"] = geo.detect(client_ip(request), request.headers.get("User-Agent", ""),
                                             request.headers.get("Accept-Language", ""), cfg.DEFAULT_LANG)
            else:
                request["lang"] = cfg.DEFAULT_LANG
        return request["lang"]

    def render(request, template, status=200, **ctx):
        lang = lang_of(request)
        user = request.get("user")
        anon_csrf = request.get("anon_csrf")
        ctx.setdefault("notice", request.query.get("notice"))
        if template in ("auth.html", "contact.html", "auth_reset.html"):  # bot protection on public forms
            tsc = abuse.turnstile(store)
            if template == "auth.html" and ctx.get("mode") == "login":
                ctx.setdefault("human_check", limiter.ip_failed(request))
            ctx.update(form_stamp=abuse.stamp(store), ts_site=tsc["site"] if tsc["on"] else "")
            ctx["ts_page"] = bool(ctx["ts_site"]) and (template == "contact.html" or ctx.get("mode") in ("signup", "forgot") or ctx.get("human_check"))
            if ctx["ts_page"]:
                request["turnstile"] = True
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
            year=dt.datetime.now(cfg.TZ).year, sites_label=lambda n: sites_label(lang, n),
            msg=t(lang, request.query["msg"]) if request.query.get("msg") in _MSG_KEYS else None,
            msg_ok=request.query.get("ok") == "1",
            bill=bill_banner(user, lang) if user and request.path.startswith("/app") else None,
            email_verified=abuse.is_verified(user) if user else True,
            plan_prices={"p_basic": bl.rupiah(bl.PLANS["basic"]["monthly"]),
                         "p_business": bl.rupiah(bl.PLANS["business"]["monthly"])},
            pricing=pricing_table(), trial_days=bl.TRIAL_DAYS,
            vat_on=store.vat_config()["enabled"],
            admin_badge=store.metrics_review() if user and user["is_admin"] else 0,
            msg_badge=store.count_new_messages() if user and user["is_admin"] else 0,
            notif_badge=store.unread_notifications(user["id"]) if user and request.path.startswith("/app") else 0,
            notif_recent=[dict(n) | {"when": fmt_time(n["created"]), "ago": ago(n["created"], lang), "unread": n["read"] is None}
                          for n in store.notifications_for(user["id"], 6)] if user and request.path.startswith("/app") else [],
            profile=site.profile(store), wa_digits=site.wa_digits,
            uc_menu=usecases.menu(lang) if not request.path.startswith("/app") else None,
            side_aff=affiliate_banner(user, lang) if user and request.path.startswith("/app") and not request.path.startswith("/app/admin") else None,
            ref_partner=rf.is_active_partner(store, user["id"]) if user and request.path.startswith("/app") else False,
            ref_open=rf.conf(store)["enabled"] if user and request.path.startswith("/app") else False,
        )
        lg = legal.get(store)
        ctx.update(
            cookie_banner=legal.needs_banner(store, request), cookie_cats=legal.categories(store),
            cookie_consent=legal.consent_value(request) or {}, cookie_version=int(lg["banner"].get("version") or 1),
            cookie_text=lg["banner"].get("text_" + lang) or "",
            tracking=lg["tracking"] if not request.path.startswith("/app") else {},
            px_events="", ga_events="",
        )
        if user and request.path.startswith("/app") and lg["tracking"].get("ga4") and (ctx["cookie_consent"] or {}).get("analytics"):
            gevs = ga.browser_events(store, user["id"])
            if gevs:  # GA4 loads in the dashboard only to fire these, and only with analytics consent
                ctx.update(tracking={"ga4": lg["tracking"]["ga4"]}, ga_events=json.dumps(gevs))
                request["px_allow"] = True
        if user and request.path.startswith("/app") and lg["tracking"].get("meta_pixel"):
            evs = metapixel.browser_events(store, user["id"])
            if evs:  # the pixel loads in the dashboard only to fire these, and only with marketing consent
                ctx.update(tracking={**ctx["tracking"], "meta_pixel": lg["tracking"]["meta_pixel"],
                                     "google_ads": lg["tracking"].get("google_ads") or ""}, px_events=json.dumps(evs))
                request["px_allow"] = True
        resp = web.Response(text=env.get_template(template).render(**ctx), content_type="text/html", status=status)
        resp.headers["Content-Language"] = lang
        if not user:
            resp.headers["Vary"] = "Cookie, Accept-Language"
            q = request.query.get("lang")
            if q in LANGS and q != request.cookies.get("lang") and not geo.is_bot(request.headers.get("User-Agent", "")):
                # someone opened a ?lang= link: keep that language as they browse on
                resp.set_cookie("lang", q, max_age=365 * 86400, samesite="Lax", secure=cfg.SECURE_COOKIES)
            resp.headers.setdefault("Cache-Control", "private, max-age=0")
        if anon_csrf and request.cookies.get("csrf_anon") != anon_csrf:
            resp.set_cookie("csrf_anon", anon_csrf, httponly=True, samesite="Lax", secure=cfg.SECURE_COOKIES)
        return resp

    def redirect(location, **query):
        if query:
            location, _, frag = location.partition("#")
            location += ("&" if "?" in location else "?") + urlencode(query) + (f"#{frag}" if frag else "")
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
        if cfg.BASE_URL.startswith("https://"):
            # HSTS: browsers always use HTTPS for 6 months (covers www). Not on the preload list, so it stays reversible.
            resp.headers.setdefault("Strict-Transport-Security", "max-age=15768000; includeSubDomains")
        sx, cx, ix = ([], [], []) if request.path.startswith("/app") and not request.get("px_allow") else legal.csp_extra(store)
        fx = ""
        if request.get("turnstile"):  # Cloudflare Turnstile widget (script + its iframe)
            sx, cx, fx = list(sx) + ["https://challenges.cloudflare.com"], list(cx) + ["https://challenges.cloudflare.com"], "frame-src https://challenges.cloudflare.com; "
        elif request.path.startswith("/insight/"):  # articles: YouTube videos load (privacy-enhanced) only on click
            fx = "frame-src https://www.youtube-nocookie.com; "
        fa = (" " + mt._hosts("sandbox")[0] + " " + mt._hosts("production")[0]) if request.path.startswith("/app/billing/invoices/") else ""
        resp.headers.setdefault(
            "Content-Security-Policy",
            f"default-src 'self'; img-src 'self' data: {' '.join(ix)}; style-src 'self'; connect-src 'self' {' '.join(cx)}; "
            f"font-src 'self'; script-src 'self' {' '.join(sx)}; {fx}form-action 'self'{fa}; frame-ancestors 'none'".replace("  ", " "),
        )
        if request.path.startswith("/app"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    # public ----------------------------------------------------------------
    async def landing(request):
        lang = lang_of(request)
        s = site.seo(store)
        return render(request, "landing.html", meta=site.meta(store, "/", lang, page="home"),
                      schema=site.home_schema(store, cfg.BASE_URL.rstrip("/"), lang),
                      latest=[site.article_view(a, lang) for a in store.articles("published", limit=3)],
                      faq=[f for f in s["faq"] if f.get("q_" + lang) and f.get("a_" + lang)], clients=site.clients(store))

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
        if limiter.ip_failed(request) and not await abuse.turnstile_ok(notifier.session, store, data.get("cf-turnstile-response"), client_ip(request)):
            return render(request, "auth.html", 400, mode="login", error=t(lang, "err_human"),
                          values={"email": email}, next=data.get("next", ""))
        user = store.user_by_email(email)
        if user and user["disabled"]:
            user = None  # disabled accounts cannot log in; same message as a wrong password
        from .db import verify_password
        if not user or not verify_password(data.get("password", ""), user["password_hash"]):
            limiter.fail(request, email)
            return render(request, "auth.html", 400, mode="login", error=t(lang, "err_login"),
                          values={"email": email}, next=data.get("next", ""))
        limiter.clear(request, email)
        store.touch_login(user["id"])
        raise start_session(user["id"], data.get("next"))

    async def signup_page(request):
        if request.get("user"):
            redirect("/app")
        values = {"plan": request.query.get("plan") if request.query.get("plan") in bl.SIGNUP_PLANS else "free",
                  "cycle": request.query.get("cycle") if request.query.get("cycle") in bl.CYCLES else "monthly",
                  "promo": re.sub(r"[^A-Za-z0-9_-]", "", request.query.get("promo", ""))[:32].upper(),
                  "ref": rf.clean_code(request.query.get("ref") or request.cookies.get(rf.COOKIE, ""))}
        return render(request, "auth.html", mode="signup", values=values, next="", invite=invite_view(values["ref"], lang_of(request)),
                      meta=site.meta(store, "/signup", lang_of(request), page="signup"))

    def invite_view(code, lang):
        """Banner on the sign-up page for someone who came through a referral link."""
        u = rf.referrer_for(store, code)
        if not u:
            return None
        c = rf.conf(store)
        return {"who": (u["name"] or "").split(" ")[0], "sites": c["referee_sites"], "trial": c["referee_trial_days"],
                "free_sites": bl.PLANS["free"]["sites"] + c["referee_sites"], "bonus": bool(c["referee_sites"] or c["referee_trial_days"])}

    async def referral_link(request):
        """/r/CODE: remember the inviter for 60 days and open the sign-up page."""
        code = rf.clean_code(request.match_info["code"])
        resp = web.HTTPSeeOther("/signup?" + urlencode({"ref": code}) if rf.referrer_for(store, code) else "/signup")
        if rf.referrer_for(store, code):
            resp.set_cookie(rf.COOKIE, code, max_age=rf.COOKIE_DAYS * 86400, samesite="Lax", secure=cfg.SECURE_COOKIES,
                            httponly=True)
        raise resp

    async def signup_post(request):
        data = await form(request)
        check_csrf(request, data)
        lang = lang_of(request)
        if not cfg.ALLOW_SIGNUP:
            raise web.HTTPForbidden()
        ip = client_ip(request)
        if abuse.looks_like_bot(store, data):
            log.info("Sign-up dropped as a bot (trap) from %s", ip)
            redirect("/signup?sent=1")  # say nothing useful to a bot
        if abuse.signups.full(ip):
            return render(request, "auth.html", 429, mode="signup", error=t(lang, "err_signup_rate"),
                          values={"plan": "free", "cycle": "monthly"}, next="", invite=None)
        email, name = data.get("email", "").lower(), data.get("name", "")
        password, company = data.get("password", ""), data.get("company", "")
        plan = data.get("plan") if data.get("plan") in bl.SIGNUP_PLANS else "free"
        cycle = data.get("cycle") if data.get("cycle") in bl.CYCLES else "monthly"
        ref_code = rf.clean_code(data.get("ref") or request.cookies.get(rf.COOKIE, ""))
        promo_code = data.get("promo", "").strip().upper()[:32] if plan != "free" else ""
        promo = None
        error = None
        if promo_code:
            promo, perr = pr.check(store, promo_code, plan, cycle)
            if perr:
                error = t(lang, perr)
        if error:
            pass
        elif not name:
            error = t(lang, "err_name")
        elif not EMAIL_RE.match(email) or len(email) > 200:
            error = t(lang, "err_email")
        elif len(password) < 10:
            error = t(lang, "err_password")
        elif store.user_by_email(email):
            error = t(lang, "err_exists")
        elif not await abuse.turnstile_ok(notifier.session, store, data.get("cf-turnstile-response"), ip):
            error = t(lang, "err_human")
        if error:
            return render(request, "auth.html", 400, mode="signup", error=error,
                          values={"email": email, "name": name, "company": company, "plan": plan, "cycle": cycle,
                                  "promo": promo_code, "ref": ref_code}, next="", invite=invite_view(ref_code, lang))
        user_id = store.create_user(email, name[:100], company[:100], password, lang,
                                    is_admin=email in cfg.ADMIN_EMAILS, plan=plan, cycle=cycle, verified=False)
        abuse.signups.add(ip)
        asyncio.create_task(send_verify(store.user(user_id)))
        if promo:
            pr.attach(store, user_id, promo)
        inviter = rf.referrer_for(store, ref_code, email)
        if inviter:
            rf.on_signup(store, inviter, user_id, plan)
        if ga.capture(store, user_id, request):
            ga.track(store, user_id, "sign_up", method="email")
            if plan in bl.PAID:
                ga.track(store, user_id, "start_trial", currency="IDR", value=bl.PLANS[plan]["monthly"], plan=plan)
        if metapixel.capture(store, user_id, request):
            metapixel.track(store, user_id, "CompleteRegistration", url=cfg.BASE_URL + "/signup")
            if plan in bl.PAID:
                metapixel.track(store, user_id, "StartTrial", value=bl.PLANS[plan]["monthly"], url=cfg.BASE_URL + "/signup")
        if lifecycle:
            asyncio.create_task(lifecycle.welcome(user_id))
        resp = start_session(user_id, "/app")
        resp.del_cookie(rf.COOKIE)
        raise resp

    # e-mail verification ---------------------------------------------------------
    # forgotten password --------------------------------------------------------
    async def forgot_page(request):
        if request.get("user"):
            redirect("/app/settings#password")
        return render(request, "auth_reset.html", mode="forgot", values={"email": request.query.get("email", "")[:200]})

    async def forgot_post(request):
        data = await form(request)
        check_csrf(request, data)
        lang = lang_of(request)
        email = (data.get("email") or "").strip().lower()[:200]
        ip = client_ip(request)
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return render(request, "auth_reset.html", 400, mode="forgot", error=t(lang, "fp_err_email"), values={"email": email})
        if abuse.forgot_ip.full(ip):
            return render(request, "auth_reset.html", 429, mode="forgot", error=t(lang, "fp_err_rate"), values={"email": email})
        if not await abuse.turnstile_ok(notifier.session, store, data.get("cf-turnstile-response"), ip):
            return render(request, "auth_reset.html", 400, mode="forgot", error=t(lang, "err_human"), values={"email": email})
        abuse.forgot_ip.add(ip)
        user = store.user_by_email(email)
        # Same answer whether or not the address has an account, so the form can't be used to find customers.
        if user and not user["disabled"] and not abuse.forgot_email.full(email):
            abuse.forgot_email.add(email)
            asyncio.create_task(send_reset(user, ip))
        elif user:
            log.info("Password reset for user %s not sent (disabled or limit)", user["id"])
        return render(request, "auth_reset.html", mode="sent", values={"email": email})

    async def send_reset(user, ip):
        lang = user["lang"]
        kw = dict(app=cfg.APP_NAME, name=(user["name"] or "").split(" ")[0] or user["email"], link=abuse.reset_url(store, user),
                  minutes=abuse.RESET_MINUTES, ip=ip)
        log.info("Password reset link sent to user %s", user["id"])
        if billing:
            await billing.email(user["email"], t(lang, "fp_mail_s", **kw), t(lang, "fp_mail_t", **kw))
        else:
            log.info("Reset link for %s: %s", user["email"], kw["link"])

    def reset_args(request, data=None):
        src = data if data is not None else request.query
        return src.get("u"), src.get("e"), src.get("t")

    async def reset_page(request):
        u = abuse.check_reset(store, *reset_args(request))
        if not u:
            return render(request, "auth_reset.html", 400, mode="bad", values={})
        q = request.query
        return render(request, "auth_reset.html", mode="reset", values={"email": u["email"]},
                      link={"u": q.get("u"), "e": q.get("e"), "t": q.get("t")})

    async def reset_post(request):
        data = await form(request)
        check_csrf(request, data)
        lang = lang_of(request)
        u = abuse.check_reset(store, *reset_args(request, data))
        if not u:
            return render(request, "auth_reset.html", 400, mode="bad", values={})
        link = {"u": data.get("u"), "e": data.get("e"), "t": data.get("t")}
        pw, pw2 = data.get("password", ""), data.get("password2", "")
        err = None
        if len(pw) < 10:
            err = t(lang, "err_password")
        elif len(pw) > 200:
            err = t(lang, "fp_err_long")
        elif pw != pw2:
            err = t(lang, "fp_err_match")
        elif u["email"].lower() in pw.lower():
            err = t(lang, "fp_err_email_pw")
        if err:
            return render(request, "auth_reset.html", 400, mode="reset", error=err, values={"email": u["email"]}, link=link)
        store.set_password(u["id"], pw)       # also signs out every session, and makes this link unusable
        if not abuse.is_verified(u):
            abuse.mark_verified(store, u["id"])  # opening the e-mailed link proves the address
        limiter.clear(request, u["email"])
        store.touch_login(u["id"])
        log.info("Password reset completed for user %s", u["id"])
        kw = dict(app=cfg.APP_NAME, name=(u["name"] or "").split(" ")[0] or u["email"], ip=client_ip(request),
                  when=fmt_time(time.time(), u["lang"]), link=f"{cfg.BASE_URL}/forgot-password")
        if billing:
            asyncio.create_task(billing.email(u["email"], t(u["lang"], "fp_done_mail_s", **kw), t(u["lang"], "fp_done_mail_t", **kw)))
        raise start_session(u["id"], "/app?msg=fp_done&ok=1")

    async def send_verify(user):
        if not user or abuse.is_verified(user):
            return
        lang = user["lang"]
        kw = dict(app=cfg.APP_NAME, name=(user["name"] or "").split(" ")[0], link=abuse.verify_url(store, user),
                  days=abuse.VERIFY_DAYS)
        if billing:
            await billing.email(user["email"], t(lang, "ev_mail_s", **kw), t(lang, "ev_mail_t", **kw))
        else:
            log.info("Verification link for %s: %s", user["email"], kw["link"])

    async def verify_email(request):
        u = abuse.check_verify(store, request.query.get("u"), request.query.get("e"), request.query.get("t"))
        if not u:
            lang = lang_of(request)
            return render(request, "message.html", 400, title=t(lang, "ev_bad_h"), text=t(lang, "ev_bad_p"),
                          link="/app", link_text=t(lang, "dashboard"))
        abuse.mark_verified(store, u["id"])
        log.info("E-mail verified: %s", u["email"])
        redirect("/app", msg="ev_done", ok="1")

    async def verify_resend(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        if abuse.is_verified(user):
            redirect("/app")
        if abuse.resends.full(user["id"]):
            redirect("/app", notice=t(user["lang"], "ev_resend_wait"))
        abuse.resends.add(user["id"])
        await send_verify(user)
        redirect("/app", msg="ev_resent", ok="1")

    # e-mail links -------------------------------------------------------------
    async def email_click(request):
        """/e/{send id}?to=/path: count the click, then go to the page (own site only)."""
        try:
            store.email_click_id(int(request.match_info["id"]))
        except (ValueError, Exception):
            pass
        raise web.HTTPFound(safe_next(request.query.get("to"), "/app"))

    async def unsubscribe(request):
        """One-click unsubscribe from lifecycle e-mails (GET shows a page, POST unsubscribes, as RFC 8058 wants)."""
        try:
            uid = int(request.query.get("u", "0"))
        except ValueError:
            uid = 0
        tok = request.query.get("t", "")
        u = store.user(uid) if uid else None
        if not u or not lc.valid_unsub(store, uid, tok):
            raise web.HTTPNotFound()
        lang = u["lang"]
        done = None
        if request.method == "POST":
            data = await request.post()
            optout = data.get("action", "out") != "in"
            store.set_email_optout(uid, optout)
            done = "out" if optout else "in"
        html = env.get_template("unsubscribe.html").render(
            tr=lambda key, **kw: t(lang, key, **kw), lang=lang, app_name=cfg.APP_NAME, email=u["email"],
            optout=bool(store.user(uid)["email_optout"]), done=done, action=f"/email/unsubscribe?u={uid}&t={tok}")
        return web.Response(text=html, content_type="text/html")

    # referral page --------------------------------------------------------------
    PARTNER_CHANNELS = ("clients", "social", "community", "website", "ads", "other")

    def referral_join_page(request, error=None, values=None, status=200):
        user = request["user"]
        lang = user["lang"]
        c = rf.conf(store)
        kyc = kyc_of(user)
        vals = values or {"full_name": user["name"] or "", "phone": kyc.get("phone", ""), "city": kyc.get("city", ""),
                          "company": kyc.get("legal_name") or user["company"] or "", "npwp": kyc.get("npwp", ""),
                          "website": kyc.get("website", ""), "kind": "company" if kyc.get("legal_name") else "individual"}
        terms_html, _ = site.render_markdown(legal.render(store, "referral", lang, site.profile(store)))
        return render(request, "referral_join.html", status, page="referral", c=c, error=error, values=vals,
                      pct=f"{c['share_pct']:g}%", min_payout=bl.rupiah(c["min_payout"]), hold=c["hold_days"],
                      example=bl.rupiah(round(bl.PLANS["business"]["monthly"] * c["share_pct"] / 100)),
                      example_year=bl.rupiah(round(bl.PLANS["business"]["monthly"] * 12 * c["share_pct"] / 100)),
                      terms_html=terms_html, channels=PARTNER_CHANNELS)

    async def referral_join(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        if not rf.conf(store)["enabled"]:
            redirect("/app/referral")
        raw = await request.post()
        vals = {k: (data.get(k) or "").strip() for k in ("full_name", "phone", "city", "company", "npwp", "website", "kind")}
        vals["kind"] = "company" if vals["kind"] == "company" else "individual"
        chans = [x for x in raw.getall("channels", []) if x in PARTNER_CHANNELS]
        vals["channels"] = chans
        err = None
        npwp = re.sub(r"\D", "", vals["npwp"])
        if len(vals["full_name"]) < 3:
            err = "rj_err_name"
        elif not re.fullmatch(r"[+0-9 ()\-]{8,30}", vals["phone"]):
            err = "kyc_err_phone"
        elif vals["kind"] == "company" and len(vals["company"]) < 3:
            err = "rj_err_company"
        elif npwp and len(npwp) not in (15, 16):
            err = "kyc_err_npwp"
        elif vals["website"] and not re.match(r"https?://\S+$", vals["website"]):
            err = "kyc_err_web"
        elif not (data.get("agree_terms") and data.get("agree_data") and data.get("agree_tax")):
            err = "rj_err_agree"
        if err:
            return referral_join_page(request, t(lang, err), vals, 400)
        store.join_partner(user["id"], rf.terms_version(store), legal.ip_hash(request.remote or ""),
                           kind=vals["kind"], full_name=vals["full_name"][:120], phone=vals["phone"][:30],
                           city=vals["city"][:80] or None, company=(vals["company"][:150] or None) if vals["kind"] == "company" else None,
                           npwp=npwp or None, channels=",".join(chans) or None, website=vals["website"][:200] or None)
        store.log_admin(user["id"], "referral_join", user["id"], f"terms v{rf.terms_version(store)}")
        for adm in store.admins():
            store.add_notification(adm["id"], None, "referral", t(adm["lang"], "rj_nt_admin", who=vals["full_name"]))
        redirect("/app/referral", msg="rj_welcome", ok="1")

    async def referral_accept(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        if not store.partner(user["id"]):
            redirect("/app/referral")
        if not data.get("agree_terms"):
            redirect("/app/referral#terms", err="rj_err_agree")
        store.accept_terms(user["id"], rf.terms_version(store), legal.ip_hash(request.remote or ""))
        store.log_admin(user["id"], "referral_terms", user["id"], f"terms v{rf.terms_version(store)}")
        redirect("/app/referral", msg="saved", ok="1")

    def need_partner(user, for_payout=False):
        ps = rf.partner_state(store, user["id"])
        if not ps or not ps["active"]:
            redirect("/app/referral")
        if for_payout and ps["needs_accept"]:
            redirect("/app/referral#terms", err="rj_err_reaccept")
        return ps

    async def referral_page(request):
        user = request["user"]
        lang = user["lang"]
        ps = rf.partner_state(store, user["id"])
        if not ps:
            return referral_join_page(request)
        v = rf.view(store, user, lang)
        err = request.query.get("err")
        terms_html = None
        if ps["needs_accept"]:
            terms_html, _ = site.render_markdown(legal.render(store, "referral", lang, site.profile(store)))
        return render(request, "referral.html", page="referral", ref=v, fmt_date=lambda ts: fmt_date(ts, lang),
                      partner=ps, terms_html=terms_html,
                      error=t(lang, err) if err in ("ref_err_bank", "ref_err_holder", "ref_err_account", "ref_err_min",
                                                    "ref_err_details", "rj_err_agree", "rj_err_reaccept") else None)

    async def referral_details(request):
        """Save the bank account that payouts go to."""
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        need_partner(user)
        bank = (data.get("bank") or "").strip()[:60]
        holder = re.sub(r"\s+", " ", (data.get("holder") or "").strip())[:100]
        account = re.sub(r"[\s\-.]", "", data.get("account") or "")[:30]
        if len(bank) < 2:
            redirect("/app/referral#payout", err="ref_err_bank")
        if len(holder) < 3:
            redirect("/app/referral#payout", err="ref_err_holder")
        if not re.fullmatch(r"\d{6,20}", account):
            redirect("/app/referral#payout", err="ref_err_account")
        store.set_payout_details(user["id"], {"bank": bank, "holder": holder, "account": account})
        store.log_admin(user["id"], "payout_details", None, f"{bank} {rf.mask_account(account)}")
        redirect("/app/referral#payout", msg="saved", ok="1")

    async def referral_payout(request):
        """Ask for the available balance to be transferred."""
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        need_partner(user, for_payout=True)
        c = rf.conf(store)
        details = rf.payout_details(store.user(user["id"]))
        if not all(details.values()):
            redirect("/app/referral#payout", err="ref_err_details")
        if store.earning_totals(user["id"])["available"] < c["min_payout"]:
            redirect("/app/referral#payout", err="ref_err_min")
        pid = store.request_payout(user["id"], details, c["tax_pct"])
        if not pid:
            redirect("/app/referral#payout", err="ref_err_min")
        p = store.payout(pid)
        for adm in store.admins():
            store.add_notification(adm["id"], None, "referral",
                                   t(adm["lang"], "ref_nt_admin_payout", who=user["name"] or user["email"], amount=bl.rupiah(p["net"])))
        log.info("Payout %s requested by user %s: %s", pid, user["id"], p["net"])
        redirect("/app/referral#payout", msg="ref_payout_requested", ok="1")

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
                "id": s["id"], "name": s["name"], "url": s["url"], "state": state, "critical": bool(s["critical"]),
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
                "first": perf.to_date(s["created"]).isoformat(),
                "rp_from": max(perf.to_date(s["created"]), perf.today() - dt.timedelta(days=7)).isoformat(),
                "interval_min": s["interval"] // 60,
                # raw values for sorting
                "resp_raw": (100000 + last["status_code"] if last and last["status_code"] and last["status_code"] >= 400
                             else last["response_ms"] if last else None),
                "ssl_raw": sslrow["expires"] if sslrow and sslrow["expires"] else None,
                "last_raw": last["ts"] if last else None,
            })
        return rows

    SITE_SORTS = ("name", "status", "uptime", "resp", "ssl", "last")
    STATE_RANK = {"down": 0, "pending": 1, "up": 2, "paused": 3}

    def table_view(rows, query):
        """Filter and sort the websites table. Critical websites stay pinned on top."""
        q = (query.get("q") or "").strip().lower()[:100]
        status = query.get("status") if query.get("status") in ("up", "down", "paused", "critical") else "all"
        sort = query.get("sort") if query.get("sort") in SITE_SORTS else "status"
        direction = "desc" if query.get("dir") == "desc" else "asc"
        out = [r for r in rows if not q or q in r["name"].lower() or q in r["url"].lower()]
        if status == "critical":
            out = [r for r in out if r["critical"]]
        elif status == "paused":
            out = [r for r in out if r["paused"]]
        elif status in ("up", "down"):
            out = [r for r in out if r["state"] == status]
        keyf = {"name": lambda r: r["name"].lower(), "status": lambda r: STATE_RANK.get(r["state"], 9),
                "uptime": lambda r: r["uptime_raw"], "resp": lambda r: r["resp_raw"],
                "ssl": lambda r: r["ssl_raw"], "last": lambda r: r["last_raw"]}[sort]
        present = sorted([r for r in out if keyf(r) is not None], key=lambda r: (keyf(r), r["name"].lower()),
                         reverse=direction == "desc")
        out = present + sorted([r for r in out if keyf(r) is None], key=lambda r: r["name"].lower())  # blanks last
        out = [r for r in out if r["critical"]] + [r for r in out if not r["critical"]]  # stable: pinned first
        counts = {"all": len(rows), "up": sum(r["state"] == "up" for r in rows), "down": sum(r["state"] == "down" for r in rows),
                  "paused": sum(r["paused"] for r in rows), "critical": sum(r["critical"] for r in rows)}
        return {"rows": out, "q": q if query.get("q") else "", "status": status, "sort": sort, "dir": direction,
                "counts": counts, "filtered": bool(q) or status != "all"}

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
            incidents=incidents, contacts_count=store.count_people(user["id"]),
            max_sites=user_limits(user)["sites"] if user["is_admin"] else min(cfg.MAX_SITES_PER_USER, user_limits(user)["sites"]),
            intervals=[m for m in INTERVALS if m * 60 >= max(cfg.MIN_INTERVAL, user_limits(user)["interval"])],
            keyword_ok=user_limits(user)["keyword"], critical_ok=user_limits(user)["critical"],
            hero=status_hero(rows, lang),
            tv=table_view(rows, request.query), rp_menu=perf.menu(lang),
            rp_max=(perf.today() - dt.timedelta(days=1)).isoformat(),
            rp_min=min((r["first"] for r in rows), default=None),
        )

    def status_hero(rows, lang):
        active = [r for r in rows if not r["paused"]]
        down = [r for r in active if r["state"] == "down"]
        if not rows:
            return {"tone": "idle", "title": t(lang, "hero_empty_t"), "sub": t(lang, "hero_empty_s")}
        if down:
            return {"tone": "down", "title": t(lang, "hero_down_t1" if len(down) == 1 else "hero_down_t", n=len(down)),
                    "sub": ", ".join(r["name"] for r in down[:3]) + (" …" if len(down) > 3 else "")}
        if not active:
            return {"tone": "idle", "title": t(lang, "hero_paused_t"), "sub": t(lang, "hero_paused_s")}
        return {"tone": "up", "title": t(lang, "hero_up_t1" if len(active) == 1 else "hero_up_t", n=len(active)), "sub": t(lang, "hero_up_s")}

    def site_form_ctx(user):
        lim = user_limits(user)
        max_sites = lim["sites"] if user["is_admin"] else min(cfg.MAX_SITES_PER_USER, lim["sites"])
        return dict(max_sites=max_sites, used=store.count_sites(user["id"]),
                    intervals=[m for m in INTERVALS if m * 60 >= max(cfg.MIN_INTERVAL, lim["interval"])],
                    keyword_ok=lim["keyword"], ladder=ladder_view(user), contacts_count=store.count_people(user["id"]))

    async def site_new(request, error=None, values=None, status=200):
        user = request["user"]
        return render(request, "site_new.html", status, page="site_new", error=error, values=values or {},
                      **site_form_ctx(user))

    def cause_of(reason):
        """Short cause category for an outage reason, for labels and advice."""
        r = (reason or "").lower()
        if r.startswith("timeout"):
            return "timeout"
        if "ssl" in r or "certificate" in r:
            return "ssl"
        if "name or service" in r or "nodename" in r or "getaddrinfo" in r or "dns" in r or "no address" in r:
            return "dns"
        if r.startswith("connection failed"):
            return "connect"
        if r.startswith("keyword"):
            return "keyword"
        m = re.match(r"http (\d{3})", r)
        if m:
            return "http5xx" if m.group(1).startswith("5") else "http4xx"
        if "redirect" in r:
            return "redirect"
        return "other"

    def incident_view(i, lang):
        end = i["ended"] or time.time()
        return {
            "id": i["id"], "site": i["site_name"], "url": i["site_url"], "reason": i["reason"],
            "started": fmt_time(i["started"]), "ongoing": i["ended"] is None,
            "ended": fmt_time(i["ended"]) if i["ended"] else "",
            "duration": fmt_duration(end - i["started"], lang), "seconds": end - i["started"],
            "cause": cause_of(i["reason"]), "sent": [c for c in ("telegram", "email", "whatsapp") if c in (i["sent"] or "")],
            "acked": bool(i["acked_at"]), "has_note": bool(i["note"]),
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
        lim = user_limits(user)
        interval = max(minutes * 60, cfg.MIN_INTERVAL, lim["interval"])
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or len(url) > 500:
            return await site_new(request, t(lang, "err_url"), data, 400)
        if not await host_is_public(parsed.hostname):
            return await site_new(request, t(lang, "err_private"), data, 400)
        max_sites = min(cfg.MAX_SITES_PER_USER, lim["sites"]) if not user["is_admin"] else lim["sites"]
        if store.count_sites(user["id"]) >= max_sites:
            plan = bl.PLAN_NAMES.get(store.subscription(user["id"])["plan"], "")
            return await site_new(request, t(lang, "err_plan_limit", plan=plan, max=max_sites), data, 400)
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
        elif action in ("critical", "normal"):
            if not user_limits(user)["critical"]:
                raise web.HTTPForbidden()
            store.set_site_critical(site_id, user["id"], action == "critical")
            redirect("/app", msg="saved", ok="1")
        else:
            raise web.HTTPNotFound()
        redirect("/app")

    async def sites_bulk(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        action = data.get("action")
        if action not in ("check", "pause", "resume"):
            raise web.HTTPNotFound()
        try:
            ids = {int(x) for x in (data.get("ids") or "").split(",") if x.strip()}
        except ValueError:
            raise web.HTTPBadRequest()
        mine = [s for s in store.sites_for(user["id"]) if s["id"] in ids]
        for s in mine:
            if action == "check":
                store.schedule(s["id"], 0)
            else:
                store.set_paused(s["id"], user["id"], action == "pause")
        redirect("/app#sites", msg="bulk_" + action, ok="1")

    async def incidents_page(request):
        user = request["user"]
        lang = user["lang"]
        items = [incident_view(i, lang) for i in store.incidents_for(user["id"], 500)]
        show = request.query.get("show") if request.query.get("show") in ("ongoing", "resolved") else "all"
        month_ago = time.time() - 30 * 86400
        recent = [i for i, raw in zip(items, store.incidents_for(user["id"], 500)) if raw["started"] >= month_ago]
        done = [i["seconds"] for i in recent if not i["ongoing"]]
        stats = {"count": len(recent), "ongoing": sum(1 for i in items if i["ongoing"]),
                 "downtime": fmt_duration(sum(i["seconds"] for i in recent), lang) if recent else "0",
                 "mttr": fmt_duration(sum(done) / len(done), lang) if done else "–",
                 "longest": fmt_duration(max(i["seconds"] for i in recent), lang) if recent else "–"}
        if show == "ongoing":
            items = [i for i in items if i["ongoing"]]
        elif show == "resolved":
            items = [i for i in items if not i["ongoing"]]
        return render(request, "incidents.html", page="incidents", incidents=items[:200], stats=stats, show=show)

    async def incident_page(request):
        user = request["user"]
        v, events, channels = incident_data(user, int(request.match_info["id"]))
        return render(request, "incident.html", page="incident", inc=v, events=events, channels=channels,
                      location=t(user["lang"], "inc_location"))

    def incident_data(user, incident_id, max_checks=60):
        """Everything shown about one incident: summary, timeline events and per-channel alert stats."""
        lang = user["lang"]
        inc = store.incident_for(incident_id, user["id"])
        if not inc:
            raise web.HTTPNotFound()
        now = time.time()
        end = inc["ended"] or now
        checks = store.checks_between(inc["site_id"], inc["started"] - 1, end + 1, 1000)
        failed = [c for c in checks if not c["ok"]]
        codes = {}
        for c in failed:
            k = str(c["status_code"]) if c["status_code"] else cause_of(c["error"])
            codes[k] = codes.get(k, 0) + 1
        before = store.avg_response(inc["site_id"], inc["started"] - 3600, inc["started"])
        after = store.avg_response(inc["site_id"], inc["ended"], inc["ended"] + 3600) if inc["ended"] else None
        month_start = dt.datetime.fromtimestamp(now, cfg.TZ).replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()
        up30, _ = store.uptime(inc["site_id"], now - 30 * 86400)
        events = []
        for e in store.incident_events(inc["id"]):
            events.append({"ts": e["ts"], "time": fmt_time(e["ts"]), "kind": e["kind"], "channel": e["channel"],
                           "detail": e["detail"], "ok": e["ok"], "failed": e["failed"],
                           "after": fmt_duration(e["ts"] - inc["started"], lang)})
        # failed checks between alerts give the rhythm of the outage; keep the timeline readable
        for c in failed[:max_checks]:
            events.append({"ts": c["ts"], "time": fmt_time(c["ts"]), "kind": "check", "detail": c["error"],
                           "code": c["status_code"], "ms": round(c["response_ms"]) if c["response_ms"] else None,
                           "after": fmt_duration(c["ts"] - inc["started"], lang)})
        events.sort(key=lambda e: (e["ts"], 0 if e["kind"] in ("down", "flap") else 1))
        channels = {}
        for e in events:
            if e["kind"] in ("alert", "reminder") and e["channel"]:
                ch = channels.setdefault(e["channel"], {"first": None, "after": None, "sent": 0, "ok": 0, "failed": 0})
                if e["kind"] == "alert" and e["detail"] == "down" and ch["first"] is None:
                    ch["first"], ch["after"] = e["time"], e["after"]
                ch["sent"] += 1
                ch["ok"] += e["ok"]
                ch["failed"] += e["failed"]
        v = incident_view(dict(inc), lang)
        v.update(
            started_full=fmt_time(inc["started"]), ended_full=fmt_time(inc["ended"]) if inc["ended"] else None,
            interval=inc["site_interval"] // 60, every=every_text(inc["site_interval"], lang), checks_total=len(checks), checks_failed=len(failed),
            first_error=failed[0]["error"] if failed else inc["reason"], last_error=failed[-1]["error"] if failed else inc["reason"],
            codes=sorted(codes.items(), key=lambda x: -x[1]),
            before_ms=round(before) if before else None, after_ms=round(after) if after else None,
            month_downtime=fmt_duration(store.downtime_since(inc["site_id"], month_start), lang),
            uptime30=f"{up30:.2f}%" if up30 is not None else "–",
            acked_at=fmt_time(inc["acked_at"]) if inc["acked_at"] else None, acked_by=inc["acked_by"], note=inc["note"] or "",
            started_ts=inc["started"], ended_ts=inc["ended"], site_id=inc["site_id"],
        )
        return v, events, channels

    async def incident_report(request):
        user = request["user"]
        lang = user["lang"]
        fmt = request.match_info["fmt"]
        v, events, channels = incident_data(user, int(request.match_info["id"]), max_checks=1000)
        slug = re.sub(r"[^a-z0-9]+", "-", v["site"].lower()).strip("-")[:40] or "site"
        day = dt.datetime.fromtimestamp(v["started_ts"], cfg.TZ).strftime("%Y%m%d")
        name = f"dipantau-incident-{v['id']}-{slug}-{day}.{fmt}"
        if fmt == "csv":
            body, ctype = report.incident_csv(v, events, lang).encode("utf-8-sig"), "text/csv; charset=utf-8"
        else:
            body, ctype = report.incident_pdf(v, events, channels, lang, t(lang, "inc_location"),
                                              user, site.profile(store)), "application/pdf"
        return web.Response(body=body, content_type=ctype.split(";")[0], charset="utf-8" if fmt == "csv" else None,
                            headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})

    # performance reports (built on request, never stored) ----------------------
    def report_sites(user, raw):
        """The websites named in ?sites=1,2 (all must be the user's), or None for all of them."""
        if not raw:
            return None
        try:
            ids = {int(x) for x in raw.split(",") if x.strip()}
        except ValueError:
            raise web.HTTPNotFound()
        chosen = [s for s in store.sites_for(user["id"]) if s["id"] in ids]
        if not ids or len(chosen) != len(ids):
            raise web.HTTPNotFound()
        return chosen

    async def report_download(request):
        user = request["user"]
        lang = user["lang"]
        kind, key, fmt = request.match_info["kind"], request.match_info["key"], request.match_info["fmt"]
        chosen = report_sites(user, request.query.get("sites") or request.query.get("site") or "")
        pool = chosen or store.sites_for(user["id"])
        first = perf.to_date(min(s["created"] for s in pool)) if pool else None
        end = None
        if kind == "custom":
            rng = perf.parse_custom(key)
            if not rng:
                raise web.HTTPNotFound()
            start, end = rng
            if end > perf.today():
                redirect("/app#sites", notice=t(lang, "rm_err_future"))
            if (end - start).days > perf.MAX_CUSTOM_DAYS:
                redirect("/app#sites", notice=t(lang, "rm_err_long", n=perf.MAX_CUSTOM_DAYS))
            if not first or end <= first:
                redirect("/app#sites", notice=t(lang, "rm_err_before", date=perf.fmt_day(first, lang) if first else "-"))
        elif kind in perf.KINDS:
            start = perf.parse_key(kind, key)
            if not start or perf.key_of(kind, start) != key:
                raise web.HTTPNotFound()
            if not perf.is_available(kind, start, first):
                cur = perf.period_start(kind, perf.today())
                redirect("/app#sites", notice=t(lang, "pr_not_yet", date=perf.fmt_day(perf.unlock_day(kind, cur), lang)))
        else:
            raise web.HTTPNotFound()
        site_ids = [s["id"] for s in chosen] if chosen else None
        name = perf.filename(kind, start, chosen, end) + "." + fmt
        # The store is one SQLite connection, so the report is built on this thread (well under a second).
        if fmt == "csv":
            body, ctype = perf.to_csv(store, user, kind, start, site_ids, end).encode("utf-8-sig"), "text/csv"
        else:
            body, ctype = perf.to_pdf(store, user, kind, start, site.profile(store), site_ids, end), "application/pdf"
        log.info("Performance report %s %s (%s) for user %s", kind, key, fmt, user["id"])
        return web.Response(body=body, content_type=ctype, charset="utf-8" if fmt == "csv" else None,
                            headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})

    async def report_custom(request):
        """The date-range form in the report menus (works without JavaScript too)."""
        q = request.query
        try:
            a, b = dt.date.fromisoformat(q.get("from", "")), dt.date.fromisoformat(q.get("until", ""))
        except ValueError:
            redirect("/app#sites", notice=t(request["user"]["lang"], "rm_err_dates"))
        if b < a:
            a, b = b, a
        fmt = "csv" if q.get("fmt") == "csv" else "pdf"
        tail = f"?sites={q['sites']}" if q.get("sites") else ""
        raise web.HTTPSeeOther(f"/app/reports/custom/{a.isoformat()}_{b.isoformat()}.{fmt}{tail}")

    async def incidents_csv(request):
        user = request["user"]
        lang = user["lang"]
        rows = [incident_view(i, lang) for i in store.incidents_for(user["id"], 5000)]
        show = request.query.get("show")
        if show == "ongoing":
            rows = [r for r in rows if r["ongoing"]]
        elif show == "resolved":
            rows = [r for r in rows if not r["ongoing"]]
        body = report.incidents_csv(rows, lang).encode("utf-8-sig")
        name = f"dipantau-incidents-{dt.datetime.now(cfg.TZ).strftime('%Y%m%d')}.csv"
        return web.Response(body=body, content_type="text/csv", charset="utf-8",
                            headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})

    async def incident_action(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        inc = store.incident_for(int(request.match_info["id"]), user["id"])
        if not inc:
            raise web.HTTPNotFound()
        if request.match_info["action"] == "ack":
            if inc["ended"] is None and not inc["acked_at"]:
                store.ack_incident(inc["id"], user["name"] or user["email"])
                store.add_incident_event(inc["id"], "ack", detail=user["name"] or user["email"])
        else:
            note = (data.get("note") or "").strip()[:4000]
            store.set_incident_note(inc["id"], note)
            if note and not inc["note"]:
                store.add_incident_event(inc["id"], "note", detail=user["name"] or user["email"])
        redirect(f"/app/incidents/{inc['id']}", msg="saved", ok="1")

    # contacts --------------------------------------------------------------
    async def contacts_page(request, error=None, values=None, status=200, edit_id=None):
        user = request["user"]
        bot = f"@{cfg.TELEGRAM_BOT_USERNAME}" if cfg.TELEGRAM_BOT_USERNAME else "the bot"
        lim = user_limits(user)
        people = store.people_for(user["id"])
        for i, p in enumerate(people):
            p["active"] = i < lim["contacts"]  # people over the plan limit (after a downgrade) get no alerts
        return render(
            request, "contacts.html", status, page="contacts",
            people=people, error=error, values=values or {}, edit_id=edit_id,
            tg_on=notifier.enabled("telegram"), email_on=notifier.enabled("email"),
            wa_on=notifier.enabled("whatsapp"), wa_number=cfg.WHATSAPP_NUMBER,
            tg_help=t(user["lang"], "tg_help", bot=bot), wa_plan_ok=lim["whatsapp"],
            contact_max=lim["contacts"], can_add=len(people) < lim["contacts"], routing_ok=lim["routing"],
            ladder=ladder_view(user),
            plan_name=bl.PLAN_NAMES.get(store.subscription(user["id"])["plan"], ""),
            notice=request.query.get("notice"),
        )

    def person_fields(data, lang, user_id, person_id=None):
        """Validate one person's name and channels. Returns (values, error)."""
        name = data.get("name", "").strip()[:60]
        wa_raw, email, tg = data.get("whatsapp", "").strip(), data.get("email", "").strip().lower(), data.get("telegram", "").strip()
        if not name:
            return None, t(lang, "err_person_name")
        if not (wa_raw or email or tg):
            return None, t(lang, "err_person_channel")
        wa = normalize_wa(wa_raw) if wa_raw else ""
        if wa_raw and not wa:
            return None, t(lang, "err_wa")
        if email and (not EMAIL_RE.match(email) or len(email) > 200):
            return None, t(lang, "err_email")
        if tg and not TG_RE.match(tg):
            return None, t(lang, "err_tg")
        for ch, target in (("whatsapp", wa), ("email", email), ("telegram", tg)):
            if target and store.target_taken(user_id, ch, target, person_id):
                return None, t(lang, "err_target_taken", target=("+" + target) if ch == "whatsapp" else target)
        return {"name": name, "whatsapp": wa, "email": email, "telegram": tg}, None

    async def add_contact(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        lim = user_limits(user)
        if store.count_people(user["id"]) >= lim["contacts"]:
            plan = bl.PLAN_NAMES.get(store.subscription(user["id"])["plan"], "")
            return await contacts_page(request, t(lang, "err_contact_limit", plan=plan, max=lim["contacts"]), data, 400)
        vals, err = person_fields(data, lang, user["id"])
        if err:
            return await contacts_page(request, err, data, 400)
        if vals["whatsapp"] and not lim["whatsapp"]:
            return await contacts_page(request, t(lang, "err_wa_plan"), data, 400)
        pid = store.add_person(user["id"], vals["name"])
        for ch in ("whatsapp", "email", "telegram"):
            store.set_person_channel(user["id"], pid, ch, vals[ch])
        redirect("/app/contacts", msg="saved", ok="1")

    async def person_action(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        person = store.person(int(request.match_info["id"]), user["id"])
        if not person:
            raise web.HTTPNotFound()
        if request.match_info.get("action") == "delete":
            store.delete_person(person["id"], user["id"])
            redirect("/app/contacts", msg="saved", ok="1")
        vals, err = person_fields(data, lang, user["id"], person["id"])
        if err:
            return await contacts_page(request, err, data, 400, edit_id=person["id"])
        store.rename_person(person["id"], vals["name"])
        for ch in ("whatsapp", "email", "telegram"):
            store.set_person_channel(user["id"], person["id"], ch, vals[ch])
        if user_limits(user)["routing"] and data.get("routing") == "1":
            store.set_person_channels_off(person["id"], user["id"],
                                          [ch for ch in ("whatsapp", "email", "telegram") if data.get("on_" + ch) != "1"])
        redirect("/app/contacts", msg="saved", ok="1")

    async def contact_action(request):
        user = request["user"]
        lang = user["lang"]
        data = await form(request)
        check_csrf(request, data)
        contact = store.contact(int(request.match_info["id"]), user["id"])
        if not contact:
            raise web.HTTPNotFound()
        if not notifier.enabled(contact["channel"]):
            redirect("/app/contacts", notice=t(lang, "channel_off", channel=contact["channel"].title()))
        why = abuse.allow_test(store, user, contact["channel"])
        if why:
            redirect("/app/contacts", notice=t(lang, why, n=abuse.caps(store)["test" if why == "cap_test_reached" else "wa"]))
        try:
            alang = alert_lang(user)  # test messages go out in the alert language, like real alerts
            if contact["channel"] == "whatsapp":
                # WhatsApp only allows approved templates: send the "back online" template with test values.
                wl = wa_lang(alang)
                test = build_alert("alert_up", "[TEST]", alang, t(wl, "wa_test_site"), cfg.BASE_URL,
                                   duration=t(wl, "wa_test_duration"), time=fmt_time(time.time(), wl))
            else:
                test = build_alert("alert_test", "[TEST]", alang, cfg.APP_NAME, cfg.BASE_URL, app=cfg.APP_NAME)
            await notifier.send_one(contact, test)
            redirect("/app/contacts", notice=t(lang, "test_sent", target=contact["target"]), ok="1")
        except web.HTTPException:
            raise
        except Exception as e:
            redirect("/app/contacts", notice=t(lang, "test_failed", target=contact["target"], error=str(e)[:150]))

    # settings --------------------------------------------------------------
    def ladder_view(user):
        lim = user_limits(user)
        lad = esc.ladder(store, user, lim)
        base = esc.defaults(store)
        return {"lim": lim, "minutes": {k: (lad[k] // 60 if lad[k] is not None else None) for k in esc.STEPS},
                "default_minutes": {k: base[k] // 60 for k in esc.STEPS},
                "reminder": lad["reminder"] // 60, "reminder_choices": [x // 60 for x in esc.REMINDER_CHOICES],
                "plan": bl.PLAN_NAMES.get(store.subscription(user["id"])["plan"], "")}

    KYC_FIELDS = {"phone": 30, "job_title": 80, "legal_name": 120, "npwp": 25, "industry": 40, "company_size": 20,
                  "website": 200, "address": 300, "city": 80, "province": 80, "postal_code": 10}
    KYC_INDUSTRIES = ("agency", "ecommerce", "media", "education", "finance", "health", "government", "ngo",
                      "manufacturing", "technology", "hospitality", "other")

    def kyc_of(user):
        try:
            data = json.loads(user["kyc"] or "{}") if user["kyc"] else {}
        except (ValueError, KeyError, IndexError):
            data = {}
        return {k: str(data.get(k) or "") for k in KYC_FIELDS}

    async def settings_page(request, error=None, status=200, kyc_values=None):
        kyc = kyc_values or kyc_of(request["user"])
        pct = round(100 * sum(1 for v in kyc.values() if v) / len(KYC_FIELDS))
        return render(request, "settings.html", status, page="settings", error=error, kyc=kyc, kyc_pct=pct,
                      kyc_industries=KYC_INDUSTRIES, wa_en="en" in cfg.WA_TEMPLATE_LANGS)

    async def kyc_save(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        lang = user["lang"]
        vals = {k: (data.get(k) or "").strip()[:n] for k, n in KYC_FIELDS.items()}
        if vals["industry"] and vals["industry"] not in KYC_INDUSTRIES:
            vals["industry"] = ""
        if vals["company_size"] not in ("", "1-10", "11-50", "51-200", "201-1000", "1000+"):
            vals["company_size"] = ""
        digits = re.sub(r"\D", "", vals["npwp"])
        if vals["npwp"] and len(digits) not in (15, 16):
            return await settings_page(request, t(lang, "kyc_err_npwp"), 400, vals)
        if vals["phone"] and not re.fullmatch(r"[+0-9 ()\-]{8,30}", vals["phone"]):
            return await settings_page(request, t(lang, "kyc_err_phone"), 400, vals)
        if vals["website"] and not re.match(r"https?://[^\s/]+\.[^\s]+", vals["website"]):
            return await settings_page(request, t(lang, "kyc_err_web"), 400, vals)
        if vals["postal_code"] and not re.fullmatch(r"\d{5}", vals["postal_code"]):
            return await settings_page(request, t(lang, "kyc_err_postal"), 400, vals)
        store.set_kyc(user["id"], {k: v for k, v in vals.items() if v})
        redirect("/app/settings#company", msg="saved", ok="1")

    async def alert_lang_save(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        choice = data.get("alert_lang")
        if choice in ("id", "en"):
            store.db.execute("UPDATE users SET alert_lang=? WHERE id=?", (choice, user["id"]))
            store.db.commit()
        redirect("/app/settings#alert-lang" if data.get("back") == "settings" else "/app", msg="al_saved", ok="1")

    async def alerts_save(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        lim = user_limits(user)
        if not lim["custom_ladder"]:
            raise web.HTTPForbidden()
        if data.get("reset") == "1":
            store.set_alert_prefs(user["id"], None)
            redirect("/app/contacts#alerts", msg="saved", ok="1")
        prefs = {}
        for ch in esc.CHANNELS:
            raw = re.sub(r"\D", "", data.get(ch, ""))
            if raw == "" or int(raw) > 60:
                return await contacts_page(request, error=t(user["lang"], "esc_err_minutes"), status=400)
            prefs[ch] = int(raw) * 60
        rem = re.sub(r"\D", "", data.get("reminder", "0")) or "0"
        if int(rem) * 60 not in esc.REMINDER_CHOICES:
            rem = "0"
        prefs["reminder"] = int(rem) * 60
        store.set_alert_prefs(user["id"], prefs)
        redirect("/app/contacts#alerts", msg="saved", ok="1")

    async def notifications_page(request):
        user = request["user"]
        items = []
        for n in store.notifications_for(user["id"], 200):
            items.append(dict(n) | {"when": fmt_time(n["created"]), "ago": ago(n["created"], user["lang"]), "unread": n["read"] is None})
        resp = render(request, "notifications.html", page="notifications", items=items)
        store.mark_notifications_read(user["id"])
        return resp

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
        if which == "emails":
            store.set_email_optout(user["id"], data.get("tips") != "1")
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


    # billing helpers -------------------------------------------------------
    PROOF_DIR = Path(cfg.DB_PATH).parent / "proofs"
    MAGIC = {b"\xff\xd8\xff": "jpg", b"\x89PNG": "png", b"%PDF": "pdf"}

    def every_text(seconds, lang):
        n = seconds // 60
        return t(lang, "every_1") if n <= 1 else t(lang, "every_n", n=n)

    def plan_view(plan, lang, sub=None, cycle="monthly"):
        lim = bl.limits(sub) if plan == "managed" and sub else bl.PLANS[plan]
        return {
            "id": plan, "name": bl.PLAN_NAMES[plan],
            "price": bl.rupiah(bl.price(plan, cycle, sub)),
            "monthly": bl.rupiah(bl.price(plan, "monthly", sub)), "yearly": bl.rupiah(bl.price(plan, "yearly", sub)),
            "per_month_yearly": bl.rupiah(bl.price(plan, "yearly", sub) // 12),
            "save": bl.yearly_saving_pct(plan) if plan in bl.PAID else 0,
            "limits": t(lang, "limits_line2", sites=lim["sites"], contacts=lim["contacts"],
                        every=every_text(lim["interval"], lang)),
            **sale_view(plan, cycle, lang),
        }

    def sale_view(plan, cycle, lang):
        """Sale price fields for a plan card: was (list price), price (after sale), sale label and end date."""
        if plan not in bl.PAID:
            return {}
        full, after, s = pr.sale_price(store, plan, cycle)
        if not s:
            return {"was": None}
        return {"was": bl.rupiah(full), "price": bl.rupiah(after), "per_month_yearly": bl.rupiah(after // 12) if cycle == "yearly" else None,
                "sale_label": s["label"] or t(lang, "sale_off", n=s["pct"]),
                "sale_ends": t(lang, "sale_until", date=fmt_date(s["ends"], lang)) if s["ends"] else ""}

    def pricing_table():
        """Prices for the public pages (landing, sign-up)."""
        fr = bl.PLANS["free"]
        out = {"free": {"monthly": bl.rupiah(0), "yearly": bl.rupiah(0), "sites": fr["sites"], "contacts": fr["contacts"],
                        "every": fr["interval"] // 60, "monthly_was": None, "yearly_was": None, "sale_pct": 0}}
        for p in bl.PAID:
            fm, m, s = pr.sale_price(store, p, "monthly")
            fy, y, _ = pr.sale_price(store, p, "yearly")
            out[p] = {"monthly": bl.rupiah(m), "yearly": bl.rupiah(y), "per_month_yearly": bl.rupiah(y // 12),
                      "save": bl.yearly_saving_pct(p), "sites": bl.PLANS[p]["sites"], "contacts": bl.PLANS[p]["contacts"],
                      "every": max(bl.PLANS[p]["interval"] // 60, 1),
                      "monthly_was": bl.rupiah(fm) if s else None, "yearly_was": bl.rupiah(fy) if s else None,
                      "sale_pct": s["pct"] if s else 0, "sale_label": (s["label"] if s else "")}
        return out

    def invoice_view(inv, lang):
        return {
            **dict(inv), "total_fmt": bl.rupiah(inv["total"]), "amount_fmt": bl.rupiah(inv["amount"]),
            "discount_fmt": bl.rupiah(inv["discount"]), "plan_name": bl.PLAN_NAMES.get(inv["plan"], inv["plan"]),
            "promo_fmt": bl.rupiah(inv["promo_amount"]) if inv["promo_amount"] else "",
            "subtotal_fmt": bl.rupiah(max(inv["amount"] - inv["discount"] - inv["promo_amount"] - inv["credit_amount"], 0)),
            "credit_fmt": bl.rupiah(inv["credit_amount"]) if inv["credit_amount"] else "",
            "vat_fmt": bl.rupiah(inv["vat_amount"]), "vat_base_fmt": bl.rupiah(inv["vat_base"]),
            "vat_rate_fmt": f"{inv['vat_rate']:g}%", "vat_eff": (f"{inv['vat_rate'] * 11 / 12:g}%" if inv["vat_dpp"] == "11/12" else ""),
            "status_label": t(lang, "inv_" + inv["status"]), "kind_label": t(lang, "kind_" + inv["kind"]),
            "cycle_label": t(lang, "cyc_yearly" if inv["months"] >= 12 else "cyc_monthly"),
            "created_fmt": fmt_date(inv["created"], lang), "due_fmt": fmt_date(inv["due"], lang),
            "paid_fmt": fmt_date(inv["paid_at"], lang) if inv["paid_at"] else "",
            "period_fmt": (f"{fmt_date(inv['period_start'], lang)} – {fmt_date(inv['period_end'], lang)}"
                           if inv["period_start"] else "–"),
        }

    def bill_banner(user, lang):
        """One line above every app page when the account needs to act on billing."""
        sub = store.subscription(user["id"])
        if not sub or user["is_admin"]:
            return None
        now = time.time()
        st = bl.state(sub, now)
        inv = store.unpaid_invoice(user["id"])
        link = f"/app/billing/invoices/{inv['id']}" if inv else "/app/billing"
        action = t(lang, "bn_pay") if inv else t(lang, "bn_choose")
        if st == "paused":
            return {"tone": "err", "title": t(lang, "bn_t_paused"), "text": t(lang, "bn_paused"), "link": link, "action": action}
        if inv and inv["status"] == "review":
            return {"tone": "info", "text": t(lang, "bn_review", number=inv["number"]), "link": link, "action": t(lang, "view")}
        if st == "past_due":
            return {"tone": "err", "title": t(lang, "bn_t_overdue"), "link": link, "action": action, "text": t(
                lang, "bn_past_due", date=fmt_date(sub["period_end"], lang), number=inv["number"] if inv else "",
                pause=fmt_date(sub["period_end"] + bl.GRACE_DAYS * bl.DAY, lang))}
        if inv and inv["status"] in ("open", "rejected"):
            return {"tone": "err", "title": t(lang, "bn_t_rejected" if inv["status"] == "rejected" else "bn_t_unpaid"),
                    "link": link, "action": action, "text": t(
                lang, "bn_invoice", number=inv["number"], total=bl.rupiah(inv["total"]), date=fmt_date(inv["due"], lang))}
        if st == "trialing" and bl.days_left(sub, now) <= 7 and not inv:
            return {"tone": "info", "link": link, "action": action, "text": t(
                lang, "bn_trial", n=bl.days_left(sub, now), date=fmt_date(sub["period_end"], lang))}
        return None

    def bank_accounts():
        """Accounts entered on the admin page; BANK_ACCOUNTS in the environment is the fallback."""
        try:
            saved = json.loads(store.get_setting("bank_accounts") or "[]")
        except ValueError:
            saved = []
        return [a for a in saved if a.get("bank") and a.get("number")] or cfg.BANK_ACCOUNTS

    QRIS_DIR = Path(cfg.DB_PATH).parent / "qris"

    def qris_info():
        """QRIS image shown on invoices: an admin upload if any, else the bundled Krona poster. None when hidden."""
        if store.get_setting("qris_enabled", "1") != "1":
            return None
        name = store.get_setting("qris_file")
        return {"url": "/app/billing/qris?v=" + (name or "default")[:24]}

    async def qris_image(request):
        name = store.get_setting("qris_file")
        path = QRIS_DIR / name if name and "/" not in name else HERE / "static" / "img" / "qris-default.jpg"
        if not path.is_file():
            path = HERE / "static" / "img" / "qris-default.jpg"
        ctype = "image/png" if path.suffix == ".png" else "image/jpeg"
        return web.Response(body=path.read_bytes(), content_type=ctype,
                            headers={"Cache-Control": "private, max-age=86400"})

    async def admin_qris(request):
        require_admin(request)
        fields, blob, too_big = {}, b"", False
        reader = await request.multipart()
        async for part in reader:
            if part.name == "file" and part.filename:
                while True:
                    chunk = await part.read_chunk(65536)
                    if not chunk:
                        break
                    blob += chunk
                    if len(blob) > 3 * 1024 * 1024:
                        too_big = True
                        break
            elif part.name in ("csrf", "enabled", "action"):
                fields[part.name] = (await part.text())[:50]
        check_csrf(request, fields)
        lang = request["user"]["lang"]
        if fields.get("action") == "reset":
            store.set_setting("qris_file", None)
            store.log_admin(request["user"]["id"], "qris_reset", None, "back to bundled QRIS")
        elif blob:
            ext = "png" if blob.startswith(b"\x89PNG") else "jpg" if blob.startswith(b"\xff\xd8\xff") else None
            if too_big or not ext:
                redirect("/app/admin/settings", notice=t(lang, "qris_err"))
            QRIS_DIR.mkdir(parents=True, exist_ok=True)
            name = f"qris-{secrets.token_hex(6)}.{ext}"
            (QRIS_DIR / name).write_bytes(blob)
            store.set_setting("qris_file", name)
            store.log_admin(request["user"]["id"], "qris_upload", name)
        enabled = "1" if fields.get("enabled") else "0"
        if store.get_setting("qris_enabled", "1") != enabled:
            store.set_setting("qris_enabled", enabled)
            store.log_admin(request["user"]["id"], "qris_" + ("on" if enabled == "1" else "off"))
        redirect("/app/admin/settings", msg="adm_saved", ok="1")

    def user_limits(user):
        return bl.limits(store.subscription(user["id"]))

    # billing pages ---------------------------------------------------------
    async def billing_page(request, error=None, status=200):
        user = request["user"]
        lang = user["lang"]
        if not error and request.query.get("err", "").startswith("promo_err_"):
            error = t(lang, request.query["err"])
        sub = store.subscription(user["id"])
        now = time.time()
        st = bl.state(sub, now)
        cur_cycle = bl.cycle_of(sub)
        cycle = request.query.get("cycle") if request.query.get("cycle") in bl.CYCLES else cur_cycle
        if st == "trialing":
            line = t(lang, "bill_trial_until", date=fmt_date(sub["period_end"], lang), n=bl.days_left(sub, now))
        elif st == "past_due":
            line = t(lang, "bill_due_until", date=fmt_date(sub["period_end"], lang),
                     pause=fmt_date(sub["period_end"] + bl.GRACE_DAYS * bl.DAY, lang))
        elif st == "paused":
            line = t(lang, "bill_paused_since", date=fmt_date(sub["period_end"] + bl.GRACE_DAYS * bl.DAY, lang))
        elif sub["plan"] == "free":
            lim = bl.limits(sub)
            line = t(lang, "bill_free_line", sites_label=sites_label(lang, lim["sites"]).lower())
        elif sub["period_end"] is None:
            line = t(lang, "bill_no_expiry")
        else:
            line = t(lang, "bill_until", date=fmt_date(sub["period_end"], lang))
        options = []
        for plan in bl.PAID:
            q = bl.quote(sub, plan, cycle, now)
            pv = plan_view(plan, lang, cycle=cycle)
            is_current = sub["plan"] == plan and cur_cycle == cycle and st == "active" and not sub["on_trial"]
            pv["note"] = None
            if is_current:
                pv["action"] = None
            elif q is None:
                scheduled = (sub["next_plan"] or sub["plan"]) == plan and (sub["next_cycle"] or cur_cycle) == cycle
                pv["action"] = None if scheduled else "switch"
                pv["label"] = t(lang, "switch_at_renewal", plan=pv["name"], cycle=t(lang, "cyc_" + cycle).lower())
            elif sub["plan"] == "free" and not sub["trial_used"]:
                pv["action"] = "trial"
                pv["label"] = t(lang, "start_trial_of", plan=pv["name"], n=bl.TRIAL_DAYS)
                pv["note"] = t(lang, "trial_from_free_note")
            else:
                kind = q[0]
                pv["action"] = "pay"
                chosen = sub["plan"] == plan and cur_cycle == cycle
                pv["label"] = t(lang, "upgrade_to" if kind == "upgrade" else ("pay_plan" if chosen else "pick"), plan=pv["name"])
                pv["note"] = (t(lang, "upgrade_note") if kind == "upgrade"
                              else t(lang, "keep_trial_note") if st == "trialing" else None)
            pv["current"] = is_current
            pv["chosen"] = st == "trialing" and sub["plan"] == plan and cur_cycle == cycle
            pv["highlight"] = plan == "business"
            options.append(pv)
        nxt = None
        if sub["next_plan"] or sub["next_cycle"]:
            nxt = f"{bl.PLAN_NAMES[sub['next_plan'] or sub['plan']]} · {t(lang, 'cyc_' + (sub['next_cycle'] or cur_cycle))}"
        return render(
            request, "billing.html", status, page="billing", error=error,
            sub=sub, st=st, st_label=t(lang, "st_" + st), plan_name=bl.PLAN_NAMES.get(sub["plan"], sub["plan"]),
            cycle_name=t(lang, "cyc_" + cur_cycle), cycle=cycle,
            status_line=line, limits=plan_view(sub["plan"], lang, sub)["limits"],
            next_plan=nxt, options=options, invoices=[invoice_view(i, lang) for i in store.invoices_for(user["id"])],
            unpaid=store.unpaid_invoice(user["id"]), promo=promo_state(sub, lang),
            credit=bl.rupiah(sub["credit"]) if sub["credit"] else None,
        )

    def affiliate_banner(user, lang):
        """What the affiliate card in the dashboard sidebar shows: an invitation, or the partner's link and earnings."""
        c = rf.conf(store)
        if not c["enabled"]:
            return None
        ps = rf.partner_state(store, user["id"])
        if ps and not ps["active"]:
            return None  # suspended partners see their status on the affiliate page, not a promotion
        pct = c["share_pct"]
        clients = 5
        per_month = round(bl.PLANS["business"]["monthly"] * pct / 100 * clients)
        out = {"partner": bool(ps), "pct": f"{pct:g}", "lifetime": not c["share_months"], "months": c["share_months"],
               "clients": clients, "per_month": bl.rupiah(per_month), "per_year": bl.rupiah(per_month * 12),
               "min_payout": bl.rupiah(c["min_payout"]), "plan": bl.PLAN_NAMES["business"]}
        if ps:
            tot = store.earning_totals(user["id"])
            refs = store.referrals_by(user["id"])
            out.update(url=rf.link(store, user["id"]), earned=bl.rupiah(tot["total"]), available=bl.rupiah(tot["available"]),
                       invited=len(refs), paying=sum(1 for r in refs if r["paid_at"]))
        return out

    def promo_state(sub, lang):
        if not sub["promo_code"] or sub["promo_left"] == 0:
            return None
        p = store.promo_by_code(sub["promo_code"])
        if not p:
            return None
        return {"code": p["code"], "label": pr.promo_label(p, lang),
                "left": t(lang, "promo_left_all") if sub["promo_left"] < 0 else t(lang, "promo_left_n", n=sub["promo_left"])}

    async def billing_promo(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        lang = user["lang"]
        sub = store.subscription(user["id"])
        if sub["plan"] == "managed":
            raise web.HTTPNotFound()
        code = data.get("promo", "").strip().upper()[:32]
        promo, err = pr.check(store, code, user_id=user["id"])
        if err:
            redirect("/app/billing#promo", err=err)
        pr.attach(store, user["id"], promo)
        inv = store.unpaid_invoice(user["id"])
        if inv and inv["status"] in ("open", "rejected") and inv["kind"] in ("new", "renewal", "upgrade"):
            sub = store.subscription(user["id"])
            off = pr.best(store, sub, inv["plan"], "yearly" if inv["months"] >= 12 else "monthly", inv["amount"] - inv["discount"], lang)
            if off[2] == promo["code"] and off[0] > inv["promo_amount"]:
                store.reprice_invoice(inv["id"], off)
                if sub["promo_left"] > 0:
                    store.update_subscription(user["id"], promo_left=sub["promo_left"] - 1)
                redirect(f"/app/billing/invoices/{inv['id']}", msg="promo_applied_inv", ok="1")
        redirect("/app/billing#promo", msg="promo_applied", ok="1")

    async def billing_choose(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        plan, cycle = data.get("plan"), data.get("cycle", "monthly")
        if plan not in bl.PAID or cycle not in bl.CYCLES:
            raise web.HTTPBadRequest()
        sub = store.subscription(user["id"])
        if data.get("action") == "trial":
            if bl.start_trial(store, user["id"], plan, cycle):
                redirect("/app/billing", msg="msg_trial_started", ok="1")
            redirect("/app/billing")
        if data.get("action") == "keep":
            store.update_subscription(user["id"], next_plan=None, next_cycle=None)
            redirect("/app/billing", msg="saved", ok="1")
        q = bl.quote(sub, plan, cycle)
        if q is None:  # cheaper plan or other cycle while active: applies at renewal
            store.update_subscription(user["id"], next_plan=plan if plan != sub["plan"] else None,
                                      next_cycle=cycle if cycle != bl.cycle_of(sub) else None)
            redirect("/app/billing", msg="msg_switch_set", ok="1")
        kind, amount, discount = q
        old = store.unpaid_invoice(user["id"])
        if old and old["status"] == "review":
            redirect(f"/app/billing/invoices/{old['id']}")
        if old:  # replace an unpaid invoice that has no receipt under review
            store.set_invoice(old["id"], status="void")
        if sub["on_trial"] and (plan != sub["plan"] or cycle != bl.cycle_of(sub)):
            store.update_subscription(user["id"], plan=plan, cycle=cycle)  # trial continues on the new choice
        promo = pr.for_new_invoice(store, user["id"], plan, cycle, amount, user["lang"])
        due = time.time() + 3 * bl.DAY
        sub = store.subscription(user["id"])
        if sub["on_trial"] and sub["period_end"] and sub["period_end"] > time.time():
            due = sub["period_end"]  # pay by the last day of the free trial
        inv_id = store.create_invoice(user["id"], plan, kind, amount, discount, due,
                                      months=bl.CYCLES[cycle], promo=promo)
        redirect(f"/app/billing/invoices/{inv_id}", msg="msg_invoice_made", ok="1")

    async def invoice_page(request, error=None, status=200):
        user = request["user"]
        inv = store.invoice(int(request.match_info["id"]), None if user["is_admin"] else user["id"])
        if not inv:
            raise web.HTTPNotFound()
        owner = store.user(inv["user_id"])
        lang = user["lang"]
        back = request.query.get("mt")
        if back and mt.config(store)["on"]:
            row = mt.tx(store, back)
            if row and row["invoice_id"] == inv["id"]:
                try:
                    await mt.sync(notifier.session, store, back, mt_paid)
                except Exception:
                    log.exception("Midtrans status check on return failed")
                inv = store.invoice(inv["id"], None if user["is_admin"] else user["id"])
        return render(request, "invoice.html", status, page="billing", inv=invoice_view(inv, lang), owner=owner,
                      banks=bank_accounts(), qris=qris_info(), error=error, can_pay=inv["status"] in ("open", "rejected"),
                      company=site.profile(store)["legal_name"], online=online_view(inv, lang))

    def online_view(inv, lang):
        """What the invoice page shows for Midtrans: offer, waiting, failed or paid."""
        on = mt.enabled(store)
        row = mt.latest(store, inv["id"])
        if inv["status"] == "paid" and inv["method"] == "midtrans":
            d = json.loads(row["detail"] or "{}") if row else {}
            return {"state": "paid", "method": mt.method_name(row["payment_type"] if row else ""),
                    "amount": bl.rupiah(inv["total"]), "when": fmt_time(inv["paid_at"]) if inv["paid_at"] else "",
                    "until": fmt_date(inv["period_end"], lang) if inv["period_end"] else "", "plan": bl.PLAN_NAMES.get(inv["plan"], inv["plan"])}
        if not on or inv["status"] not in ("open", "rejected"):
            return None
        out = {"state": "offer", "amount": bl.rupiah(mt.gross_for(inv)), "saved": bl.rupiah(inv["unique_code"]) if inv["unique_code"] else "",
               "sandbox": mt.config(store)["mode"] == "sandbox"}
        if row and row["status"] == "pending":
            d = json.loads(row["detail"] or "{}")
            exp = ""
            try:  # Midtrans gives "YYYY-MM-DD HH:MM:SS" in Jakarta time
                exp = fmt_time(dt.datetime.strptime(d.get("expiry_time", "")[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=cfg.TZ).timestamp())
            except (ValueError, TypeError):
                pass
            out.update(state="waiting", method=mt.method_name(row["payment_type"]), expiry=exp, url=row["redirect_url"])
        elif row and row["status"] in mt.FAILED_STATES and row["updated"] > time.time() - 3 * 86400:
            out.update(state="failed")
        return out

    def mt_paid(inv, row, st):
        """A verified Midtrans settlement: the invoice is paid for the amount charged (no unique code)."""
        store.set_invoice(inv["id"], method="midtrans", gateway_ref=row["order_id"], total=row["gross"], unique_code=0)
        inv = store.invoice(inv["id"])
        end = bl.apply_payment(store, inv)
        owner = store.user(inv["user_id"])
        olang = owner["lang"]
        log.info("Midtrans payment %s settled %s via %s", row["order_id"], inv["number"], row["payment_type"] or st.get("payment_type"))
        if billing:
            kw = dict(app=cfg.APP_NAME, name=owner["name"], total=bl.rupiah(inv["total"]), number=inv["number"],
                      plan=bl.PLAN_NAMES[inv["plan"]], date=fmt_date(end, olang))
            asyncio.create_task(billing.email(owner["email"], t(olang, "bn_paid_s", **kw), t(olang, "bn_paid_t", **kw)))
            asyncio.create_task(billing.tell_admins(f"Midtrans: {inv['number']} paid", f"{owner['email']} paid {bl.rupiah(inv['total'])} "
                                                    f"via {mt.method_name(row['payment_type'] or st.get('payment_type'))} ({row['order_id']})."))

    async def pay_online(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        inv = store.invoice(int(request.match_info["id"]), user["id"])
        if not inv or inv["status"] not in ("open", "rejected") or not mt.enabled(store):
            raise web.HTTPNotFound()
        if mt.gross_for(inv) < 1:
            redirect(f"/app/billing/invoices/{inv['id']}")
        label = f"diPantau {bl.PLAN_NAMES.get(inv['plan'], inv['plan'])} {t('en', 'cyc_yearly' if inv['months'] >= 12 else 'cyc_monthly')}"
        try:
            url = await mt.create(notifier.session, store, inv, user, bl.PLAN_NAMES.get(inv["plan"]), label)
        except Exception:
            log.exception("Midtrans: could not start payment for %s", inv["number"])
            redirect(f"/app/billing/invoices/{inv['id']}", msg="mt_err")
        raise web.HTTPSeeOther(url)

    async def midtrans_notify(request):
        """Midtrans HTTP notification. Signature first, then the Status API decides; always answer 200 once handled."""
        try:
            p = await request.json()
        except Exception:
            return web.Response(status=400, text="bad json")
        if not isinstance(p, dict) or not mt.signature_ok(store, p):
            log.warning("Midtrans notification with a bad signature for %s from %s", str(p.get("order_id") if isinstance(p, dict) else "")[:60], client_ip(request))
            return web.Response(status=403, text="bad signature")
        oid = str(p.get("order_id", ""))
        if not mt.tx(store, oid):
            return web.Response(text="unknown order")  # e.g. Midtrans's own test notification
        try:
            await mt.sync(notifier.session, store, oid, mt_paid)
        except Exception:
            log.exception("Midtrans notification %s could not be processed", oid)
            return web.Response(status=500, text="retry")
        return web.Response(text="ok")

    async def invoice_cancel(request):
        user = request["user"]
        data = await form(request)
        check_csrf(request, data)
        inv = store.invoice(int(request.match_info["id"]), user["id"])
        if not inv or inv["status"] not in ("open", "rejected"):
            raise web.HTTPNotFound()
        store.set_invoice(inv["id"], status="void")
        redirect("/app/billing", msg="msg_cancelled", ok="1")

    async def proof_upload(request):
        user = request["user"]
        lang = user["lang"]
        inv = store.invoice(int(request.match_info["id"]), user["id"])
        if not inv or inv["status"] not in ("open", "rejected"):
            raise web.HTTPNotFound()
        fields, blob, too_big = {}, b"", False
        reader = await request.multipart()
        async for part in reader:
            if part.name == "file":
                while True:
                    chunk = await part.read_chunk(65536)
                    if not chunk:
                        break
                    blob += chunk
                    if len(blob) > cfg.PROOF_MAX_BYTES:
                        too_big = True
                        break
            elif part.name in ("csrf", "sender", "bank", "note"):
                fields[part.name] = (await part.text())[:300].strip()
        check_csrf(request, fields)
        if too_big or not blob:
            return await invoice_page(request, t(lang, "err_proof_file"), 400)
        if not fields.get("sender"):
            return await invoice_page(request, t(lang, "err_proof_sender"), 400)
        try:  # decode and re-save images (drops EXIF/GPS and anything hidden), refuse PDFs with active content
            blob, ext = await asyncio.to_thread(proofs.clean, blob)
        except proofs.Rejected as e:
            log.warning("Receipt refused for invoice %s: %s", inv["number"], e.reason)
            return await invoice_page(request, t(lang, e.reason), 400)
        fields = {k: re.sub(r"[\x00-\x1f\x7f]+", " ", v).strip() for k, v in fields.items()}  # one-line values
        PROOF_DIR.mkdir(parents=True, exist_ok=True)
        name = f"{inv['id']}-{secrets.token_hex(8)}.{ext}"
        (PROOF_DIR / name).write_bytes(blob)
        os.chmod(PROOF_DIR / name, 0o600)
        store.set_invoice(inv["id"], status="review", proof_file=name, proof_sender=fields["sender"][:100],
                          proof_bank=fields.get("bank", "")[:60], proof_note=fields.get("note", "")[:300],
                          proof_at=time.time(), review_note=None)
        if billing:
            kw = dict(app=cfg.APP_NAME, user=user["name"], email=user["email"], number=inv["number"],
                      total=bl.rupiah(inv["total"]), sender=fields["sender"], bank=fields.get("bank") or "-",
                      link=f"{cfg.BASE_URL}/app/admin/billing")
            asyncio.create_task(billing.tell_admins(t("id", "bn_proof_s", **kw), t("id", "bn_proof_t", **kw)))
        redirect(f"/app/billing/invoices/{inv['id']}", msg="msg_proof_sent", ok="1")

    async def proof_file(request):
        user = request["user"]
        inv = store.invoice(int(request.match_info["id"]), None if user["is_admin"] else user["id"])
        if not inv or not inv["proof_file"] or "/" in inv["proof_file"]:
            raise web.HTTPNotFound()
        path = PROOF_DIR / inv["proof_file"]
        if not path.is_file():
            raise web.HTTPNotFound()
        ext = path.suffix.lstrip(".")
        ctype = {"jpg": "image/jpeg", "png": "image/png", "pdf": "application/pdf", "webp": "image/webp"}[ext]
        return web.Response(body=path.read_bytes(), content_type=ctype, headers={
            "Content-Disposition": f'inline; filename="{inv["number"]}.{ext}"',
            "Content-Security-Policy": "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; sandbox",
            "Cross-Origin-Resource-Policy": "same-origin", "X-Robots-Tag": "noindex",
            "Cache-Control": "private, no-store"})

    # admin -----------------------------------------------------------------
    def require_admin(request):
        if not request["user"]["is_admin"]:
            raise web.HTTPNotFound()

    async def admin_billing(request):
        require_admin(request)
        status = request.query.get("status", "")
        lang = request["user"]["lang"]
        now = time.time()
        customers = []
        for sub in store.all_subscriptions():
            st = bl.state(sub, now)
            customers.append({**dict(sub), "st": st, "st_label": t(lang, "st_" + st),
                              "plan_name": bl.PLAN_NAMES.get(sub["plan"], sub["plan"]),
                              "end_fmt": fmt_date(sub["period_end"], lang) if sub["period_end"] else "–",
                              "end_iso": dt.datetime.fromtimestamp(sub["period_end"], cfg.TZ).date().isoformat()
                              if sub["period_end"] else ""})
        return render(request, "admin_billing.html", page="admin_billing",
                      review=[invoice_view(i, lang) for i in store.invoices_by_status(("review",))],
                      unpaid=[invoice_view(i, lang) for i in store.invoices_by_status(("open", "rejected"))],
                      all_invoices=[invoice_view(i, lang) for i in store.all_invoices(status or None, 200)],
                      inv_status=status if status in ("open", "review", "paid", "rejected", "void") else "",
                      customers=customers, plans=list(bl.PLANS), plan_names=bl.PLAN_NAMES,
                      banks=(bank_accounts() + [{}, {}, {}])[:3],
                      notice=request.query.get("notice"))

    async def admin_invoice(request):
        require_admin(request)
        data = await form(request)
        check_csrf(request, data)
        inv = store.invoice(int(request.match_info["id"]))
        if not inv or inv["status"] not in ("open", "review", "rejected"):
            raise web.HTTPNotFound()
        owner = store.user(inv["user_id"])
        olang = owner["lang"]
        if request.match_info["action"] == "approve":
            end = bl.apply_payment(store, inv, reviewer=request["user"]["id"])
            store.log_admin(request["user"]["id"], "payment_confirm", inv["number"], f"{owner['email']} {bl.rupiah(inv['total'])}")
            if billing:
                kw = dict(app=cfg.APP_NAME, name=owner["name"], total=bl.rupiah(inv["total"]), number=inv["number"],
                          plan=bl.PLAN_NAMES[inv["plan"]], date=fmt_date(end, olang))
                asyncio.create_task(billing.email(owner["email"], t(olang, "bn_paid_s", **kw), t(olang, "bn_paid_t", **kw)))
            redirect("/app/admin/billing", msg="adm_approved", ok="1")
        note = (data.get("note") or t(olang, "reject_default"))[:300]
        store.set_invoice(inv["id"], status="rejected", review_note=note, reviewed_by=request["user"]["id"])
        store.log_admin(request["user"]["id"], "payment_reject", inv["number"], note)
        if billing:
            kw = dict(app=cfg.APP_NAME, name=owner["name"], number=inv["number"], note=note,
                      link=f"{cfg.BASE_URL}/app/billing/invoices/{inv['id']}")
            asyncio.create_task(billing.email(owner["email"], t(olang, "bn_reject_s", **kw), t(olang, "bn_reject_t", **kw)))
        redirect("/app/admin/billing", msg="adm_rejected", ok="1")

    async def admin_banks(request):
        require_admin(request)
        data = await form(request)
        check_csrf(request, data)
        rows = []
        for n in range(3):
            bank, number, holder = (data.get(f"{f}{n}", "")[:60] for f in ("bank", "number", "holder"))
            number = re.sub(r"[^0-9\- ]", "", number)[:40]
            if bank and number:
                rows.append({"bank": bank, "number": number, "holder": holder or cfg.COMPANY_NAME})
        store.set_setting("bank_accounts", json.dumps(rows))
        store.log_admin(request["user"]["id"], "bank_accounts", None, ", ".join(r["bank"] for r in rows) or "none")
        redirect(safe_next(data.get("back"), "/app/admin/settings"), msg="adm_saved", ok="1")

    async def admin_claim(request):
        token = request.query.get("token", "")
        stored = store.get_setting("admin_claim")
        if not stored or not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), stored):
            raise web.HTTPNotFound()
        if request.method == "POST":
            data = await form(request)
            check_csrf(request, data)
            store.make_admin(request["user"]["id"])
            store.set_setting("admin_claim", None)
            store.log_admin(request["user"]["id"], "admin_claim", request["user"]["email"])
            redirect("/app/admin", msg="adm_saved", ok="1")
        return render(request, "admin_claim.html", page="admin_overview", token=token)

    async def admin_set_plan(request):
        require_admin(request)
        data = await form(request)
        check_csrf(request, data)
        uid = int(request.match_info["id"])
        if not store.subscription(uid) or data.get("plan") not in bl.PLANS:
            raise web.HTTPNotFound()
        end = None
        if data.get("period_end"):
            try:
                end = dt.datetime.combine(dt.date.fromisoformat(data["period_end"]), dt.time(23, 59), cfg.TZ).timestamp()
            except ValueError:
                raise web.HTTPBadRequest(text="Date must be YYYY-MM-DD")
        num = lambda k: int(re.sub(r"\D", "", data.get(k, "")) or 0) or None
        cycle = data.get("cycle") if data.get("cycle") in bl.CYCLES else "monthly"
        on_trial = 1 if data.get("on_trial") and data["plan"] in bl.PAID and end else 0
        store.update_subscription(uid, plan=data["plan"], cycle=cycle, on_trial=on_trial, period_end=end,
                                  custom_price=num("price"), custom_sites=num("sites"), custom_contacts=num("contacts"),
                                  next_plan=None, next_cycle=None)
        target = store.user(uid)
        store.log_admin(request["user"]["id"], "plan_set", target["email"],
                        f"{data['plan']} {cycle}{' trial' if on_trial else ''} until {data.get('period_end') or 'no expiry'}"
                        + (f", Rp {num('price')}" if num("price") else "")
                        + (f", {num('sites')} sites" if num("sites") else "")
                        + (f", {num('contacts')} contacts" if num("contacts") else ""))
        redirect(safe_next(data.get("back"), "/app/admin/billing"), msg="adm_saved", ok="1")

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

    from types import SimpleNamespace
    ctx = SimpleNamespace(store=store, notifier=notifier, billing=billing, lang_of=lang_of, client_ip=client_ip,
                          render=render, form=form, check_csrf=check_csrf,
                          redirect=redirect, safe_next=safe_next, fmt_date=fmt_date, fmt_time=fmt_time, ago=ago,
                          invoice_view=invoice_view, bank_accounts=bank_accounts, qris_info=qris_info,
                          user_limits=user_limits, intervals=INTERVALS, lifecycle=lifecycle, env=env,
                          send_reset=send_reset, send_verify=send_verify)

    app = web.Application(middlewares=[session_mw], client_max_size=cfg.PROOF_MAX_BYTES + 256 * 1024)
    app.add_routes([
        web.get("/", landing),
        web.get("/healthz", healthz),
        web.get("/lang/{code}", set_lang),
        web.get("/login", login_page), web.post("/login", login_post),
        web.get("/forgot-password", forgot_page), web.post("/forgot-password", forgot_post),
        web.get("/reset-password", reset_page), web.post("/reset-password", reset_post),
        web.get("/signup", signup_page), web.post("/signup", signup_post),
        web.post("/logout", logout),
        web.get("/app", dashboard),
        web.post("/app/sites", add_site),
        web.get("/app/sites/new", site_new),
        web.post(r"/app/sites/{id:\d+}/{action:delete|pause|resume|check|critical|normal}", site_action),
        web.get("/app/incidents", incidents_page),
        web.get("/app/reports/custom", report_custom),
        web.post("/app/sites/bulk", sites_bulk),
        web.get(r"/app/reports/{kind:[a-z]+}/{key:[0-9A-Za-z_\-]+}.{fmt:pdf|csv}", report_download),
        web.get("/app/contacts", contacts_page),
        web.post("/app/contacts", add_contact),
        web.post(r"/app/contacts/{id:\d+}/{action:test}", contact_action),
        web.post(r"/app/contacts/people/{id:\d+}", person_action),
        web.post(r"/app/contacts/people/{id:\d+}/{action:delete}", person_action),
        web.get("/app/settings", settings_page),
        web.post("/app/settings/{which:profile|password|emails}", settings_post),
        web.post("/app/settings/alerts", alerts_save),
        web.post("/app/settings/alert-lang", alert_lang_save),
        web.get("/verify-email", verify_email),
        web.post("/app/verify-email/resend", verify_resend),
        web.post("/app/settings/kyc", kyc_save),
        web.post("/app/billing/promo", billing_promo),
        web.get(r"/app/incidents/{id:\d+}/report.{fmt:pdf|csv}", incident_report),
        web.get("/app/incidents.csv", incidents_csv),
        web.get(r"/app/incidents/{id:\d+}", incident_page),
        web.post(r"/app/incidents/{id:\d+}/{action:ack|note}", incident_action),
        web.get("/app/notifications", notifications_page),
        web.get("/app/api/status", api_status),
        web.get("/app/billing", billing_page),
        web.post("/app/billing/choose", billing_choose),
        web.get(r"/app/billing/invoices/{id:\d+}", invoice_page),
        web.post(r"/app/billing/invoices/{id:\d+}/proof", proof_upload),
        web.get(r"/app/billing/invoices/{id:\d+}/proof", proof_file),
        web.post(r"/app/billing/invoices/{id:\d+}/cancel", invoice_cancel),
        web.post(r"/app/billing/invoices/{id:\d+}/pay-online", pay_online),
        web.post("/billing/midtrans/notify", midtrans_notify),
        web.get("/app/admin/billing", admin_billing),
        web.get("/app/billing/qris", qris_image),
        web.post("/app/admin/qris", admin_qris),
        web.post(r"/app/admin/invoices/{id:\d+}/{action:approve|reject}", admin_invoice),
        web.post(r"/app/admin/users/{id:\d+}/plan", admin_set_plan),
        web.post("/app/admin/banks", admin_banks),
        web.get("/app/admin/claim", admin_claim), web.post("/app/admin/claim", admin_claim),
        web.post("/webhooks/apicoid", apicoid_webhook),
        web.get(r"/r/{code}", referral_link),
        web.get(r"/e/{id:\d+}", email_click),
        web.get("/email/unsubscribe", unsubscribe), web.post("/email/unsubscribe", unsubscribe),
        web.get("/app/referral", referral_page),
        web.post("/app/referral/details", referral_details),
        web.post("/app/referral/join", referral_join),
        web.post("/app/referral/accept", referral_accept),
        web.post("/app/referral/payout", referral_payout),
        web.static("/static", HERE / "static"),
    ])
    app.add_routes(admin_mod.routes(ctx))
    from . import growth_admin
    app.add_routes(growth_admin.routes(ctx))
    try:
        from . import media as media_mod
        media_mod.backfill(store)
        from . import seed
        seed.run(store)
    except Exception as e:  # never block start-up on the library
        log.warning("media backfill/seed skipped: %s", e)
    app.add_routes(public.routes(ctx))
    app.add_routes(content_admin.routes(ctx))
    app.add_routes(mcp.routes(ctx))
    return app


_MSG_KEYS = {"mt_err", "mt_saved", "mt_test_ok", "mt_test_bad", "mt_test_net", "mt_mismatch", "mt_cleared", "bulk_check", "bulk_pause", "bulk_resume", "ev_done", "fp_done", "um_reset_sent", "um_verify_sent", "um_verified", "ev_resent", "al_saved", "ga_connected", "ga_disconnected", "bk_done", "rst_done", "site_added", "saved", "pw_changed", "msg_invoice_made", "msg_switch_set", "msg_cancelled",
             "msg_proof_sent", "adm_approved", "adm_rejected", "adm_saved", "adm_deleted", "adm_deleted_article", "media_uploaded", "media_deleted",
             "promo_created", "promo_applied", "ref_payout_requested", "rj_welcome", "promo_applied_inv", "kyc_saved", "inc_note_saved", "inc_ack_done",
             "msg_trial_started", "lc_test_sent", "lc_test_failed"}
