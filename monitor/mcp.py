"""MCP server for AI agents: https://<site>/mcp (Streamable HTTP, JSON responses).

Dual-era: modern clients (2026-07-28, per-request `_meta`, no handshake) and legacy clients (`initialize`
handshake, 2025-03-26 .. 2025-11-25) are served on the same endpoint, statelessly.

Authentication: `Authorization: Bearer <token>` with either
  - a personal API key made under Settings -> AI agents (dpk_...), or
  - an OAuth 2.1 access token (dpa_...) from the built-in authorization server: PKCE (S256), Client ID
    Metadata Documents, Dynamic Client Registration, refresh-token rotation, RFC 8707 resource binding.
Scopes: `read` (status, incidents, contacts) and `write` (add/change/pause/delete monitors, test alerts).
"""

import base64
import datetime as dt
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from collections import defaultdict
from urllib.parse import urlencode, urlparse

import aiohttp
from aiohttp import web

from . import billing as bl
from . import escalation as esc
from . import site
from . import settings as cfg
from .engine import build_alert, fmt_time, host_is_public, wa_lang, alert_lang
from .i18n import t

log = logging.getLogger("mcp")

MODERN = ["2026-07-28"]
LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26"]
SUPPORTED = MODERN + LEGACY
SCOPES = ("read", "write")
ACCESS_TTL = 3600
REFRESH_TTL = 60 * 86400
CODE_TTL = 600
MAX_KEYS = 20
SERVER_INFO = {"name": "diPantau", "title": "diPantau.com website monitoring", "version": "1.0.0"}
META_PV = "io.modelcontextprotocol/protocolVersion"

INSTRUCTIONS = (
    "diPantau.com monitors websites for downtime, slow responses, keyword changes and SSL expiry, and alerts the "
    "account's contacts on WhatsApp, Telegram and e-mail. Monitors are identified by monitor_id (see list_monitors). "
    "Times are ISO 8601 in Asia/Jakarta (UTC+7). Plan limits (number of monitors, shortest check interval, contacts) "
    "come from get_account; adding beyond them fails. Ask the user before deleting a monitor."
)


def b64url(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def iso(ts):
    return dt.datetime.fromtimestamp(ts, cfg.TZ).isoformat(timespec="seconds") if ts else None


def base_url():
    return cfg.BASE_URL.rstrip("/")


def resource_url():
    return base_url() + "/mcp"


def normalize_resource(value):
    """The canonical MCP resource for any accepted spelling of it, else None (RFC 8707 audience check)."""
    if not value:
        return resource_url()
    p = urlparse(value.strip())
    b = urlparse(base_url())
    if p.scheme.lower() != b.scheme or (p.netloc or "").lower() != b.netloc.lower() or p.query or p.fragment:
        return None
    return resource_url() if p.path.rstrip("/") in ("", "/mcp") else None


# --------------------------------------------------------------------------- redirect URIs

BAD_SCHEMES = {"javascript", "data", "file", "vbscript", "blob", "about", "ftp", "ws", "wss", "http", "https"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def valid_redirect(uri):
    if not isinstance(uri, str) or not uri or len(uri) > 500 or any(c in uri for c in "\r\n\t "):
        return False
    p = urlparse(uri)
    if p.fragment:
        return False
    if p.scheme == "https":
        return bool(p.hostname)
    if p.scheme == "http":
        return (p.hostname or "") in LOOPBACK
    # native app schemes such as cursor:// or vscode://
    return bool(re.fullmatch(r"[a-z][a-z0-9+.\-]{1,40}", p.scheme or "")) and p.scheme not in BAD_SCHEMES


def redirect_matches(registered, given):
    """Exact match; loopback http redirects may use any port (RFC 8252 7.3)."""
    for r in registered:
        if r == given:
            return True
        a, b = urlparse(r), urlparse(given)
        if (a.scheme == b.scheme == "http" and (a.hostname or "") in LOOPBACK and a.hostname == b.hostname
                and a.path == b.path and a.query == b.query):
            return True
    return False


def with_query(uri, **params):
    params = {k: v for k, v in params.items() if v is not None}
    return uri + ("&" if "?" in uri else "?") + urlencode(params)


# --------------------------------------------------------------------------- rate limits

class Window:
    def __init__(self, limit, seconds):
        self.limit, self.seconds = limit, seconds
        self.hits = defaultdict(list)

    def hit(self, key):
        now = time.time()
        recent = [x for x in self.hits[key] if now - x < self.seconds]
        if len(recent) >= self.limit:
            self.hits[key] = recent
            return False
        recent.append(now)
        self.hits[key] = recent
        if len(self.hits) > 5000:  # keep memory bounded
            for k in [k for k, v in self.hits.items() if not v or now - v[-1] > self.seconds][:2500]:
                self.hits.pop(k, None)
        return True


class ToolError(Exception):
    pass


class NeedWrite(Exception):
    pass


# --------------------------------------------------------------------------- tools

def _int(v, name, lo=None, hi=None):
    if isinstance(v, bool):
        raise ToolError(f"{name} must be a whole number")
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ToolError(f"{name} must be a whole number")
    if (lo is not None and n < lo) or (hi is not None and n > hi):
        raise ToolError(f"{name} must be between {lo} and {hi}")
    return n


MONITOR_ID = {"type": "integer", "description": "The monitor's id, from list_monitors."}
RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}

TOOLS = [
    {"name": "get_account", "title": "Account, plan and limits",
     "description": "The account's plan, billing status, limits (monitors, contacts, shortest check interval) and "
                    "current usage, plus which alert channels the platform has enabled.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": RO, "scope": "read"},
    {"name": "list_monitors", "title": "List monitored websites",
     "description": "Every monitored website with its current state (up, down, paused, pending), 30-day uptime, "
                    "last response time, SSL expiry and when it was last checked.",
     "inputSchema": {"type": "object", "properties": {
         "state": {"type": "string", "enum": ["up", "down", "paused", "pending"],
                   "description": "Only return monitors in this state."}}, "additionalProperties": False},
     "annotations": RO, "scope": "read"},
    {"name": "get_monitor", "title": "Monitor details",
     "description": "One monitor in detail: settings, current state and open incident, uptime over 24 hours, 7 days "
                    "and 30 days, average response time, SSL certificate, the latest checks and recent incidents.",
     "inputSchema": {"type": "object", "properties": {
         "monitor_id": MONITOR_ID,
         "checks": {"type": "integer", "minimum": 0, "maximum": 100, "default": 10,
                    "description": "How many recent checks to include."}},
         "required": ["monitor_id"], "additionalProperties": False},
     "annotations": RO, "scope": "read"},
    {"name": "list_incidents", "title": "Downtime incidents",
     "description": "Downtime incidents, newest first: which site, why it was down, when it started and ended, "
                    "and how long it lasted.",
     "inputSchema": {"type": "object", "properties": {
         "monitor_id": {"type": "integer", "description": "Only incidents for this monitor."},
         "ongoing_only": {"type": "boolean", "default": False, "description": "Only incidents that are still open."},
         "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20}},
         "additionalProperties": False},
     "annotations": RO, "scope": "read"},
    {"name": "list_contacts", "title": "Alert contacts",
     "description": "The people who receive alerts, each with their WhatsApp, e-mail and Telegram channels, the "
                    "contact_id of every channel (for send_test_alert) and its last delivery status. People beyond "
                    "the plan's contact limit are listed with active=false and get no alerts.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": RO, "scope": "read"},
    {"name": "add_monitor", "title": "Start monitoring a website",
     "description": "Start monitoring a public http(s) URL. Optionally give it a name, a check interval in minutes "
                    "and a keyword that must appear on the page (Business plan and up). The first check runs "
                    "within about a minute.",
     "inputSchema": {"type": "object", "properties": {
         "url": {"type": "string", "description": "Full URL, e.g. https://example.co.id/"},
         "name": {"type": "string", "maxLength": 100, "description": "Display name; defaults to the host name."},
         "check_interval_minutes": {"type": "integer", "description": "1, 2, 5, 10, 15 or 30; the plan sets the minimum."},
         "keyword": {"type": "string", "maxLength": 200,
                     "description": "Text that must be on the page, otherwise the site counts as down."}},
         "required": ["url"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
     "scope": "write"},
    {"name": "update_monitor", "title": "Change a monitor",
     "description": "Change a monitor's name, check interval, keyword or critical flag. Omitted fields stay as they "
                    "are; an empty keyword removes it.",
     "inputSchema": {"type": "object", "properties": {
         "monitor_id": MONITOR_ID,
         "name": {"type": "string", "maxLength": 100},
         "check_interval_minutes": {"type": "integer"},
         "keyword": {"type": "string", "maxLength": 200},
         "critical": {"type": "boolean", "description": "Critical sites alert every channel at once (Business and up)."}},
         "required": ["monitor_id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
     "scope": "write"},
    {"name": "pause_monitor", "title": "Pause a monitor",
     "description": "Stop checking a website (for example during planned maintenance). No alerts are sent while "
                    "paused and an open incident is closed.",
     "inputSchema": {"type": "object", "properties": {"monitor_id": MONITOR_ID},
                     "required": ["monitor_id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
     "scope": "write"},
    {"name": "resume_monitor", "title": "Resume a monitor",
     "description": "Start checking a paused website again; the next check runs right away.",
     "inputSchema": {"type": "object", "properties": {"monitor_id": MONITOR_ID},
                     "required": ["monitor_id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
     "scope": "write"},
    {"name": "check_now", "title": "Check a website now",
     "description": "Queue an immediate check of one monitor. The result appears in get_monitor within about a minute.",
     "inputSchema": {"type": "object", "properties": {"monitor_id": MONITOR_ID},
                     "required": ["monitor_id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
     "scope": "write"},
    {"name": "delete_monitor", "title": "Delete a monitor",
     "description": "Permanently delete a monitor with all its check history and incidents. This cannot be undone: "
                    "confirm with the user first, then call with confirm=true.",
     "inputSchema": {"type": "object", "properties": {
         "monitor_id": MONITOR_ID,
         "confirm": {"type": "boolean", "description": "Must be true; set it only after the user agreed."}},
         "required": ["monitor_id", "confirm"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": False},
     "scope": "write"},
    {"name": "send_test_alert", "title": "Send a test alert",
     "description": "Send a test notification to one contact channel (contact_id from list_contacts) to confirm it "
                    "receives alerts.",
     "inputSchema": {"type": "object", "properties": {
         "contact_id": {"type": "integer", "description": "The channel's contact_id from list_contacts."}},
         "required": ["contact_id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
     "scope": "write"},
]
TOOL_SCOPE = {x["name"]: x["scope"] for x in TOOLS}


def public_tools():
    return [{k: v for k, v in x.items() if k != "scope"} for x in TOOLS]


def routes(c):
    store, notifier = c.store, c.notifier
    call_limit = Window(120, 60)        # MCP requests per credential per minute
    register_limit = Window(20, 3600)   # client registrations per IP per hour
    token_limit = Window(60, 60)        # token requests per IP per minute
    cimd_session = {"s": None}

    # ------------------------------------------------------------------ helpers
    def limits(user):
        return c.user_limits(user)

    def max_sites(user):
        lim = limits(user)
        return lim["sites"] if user["is_admin"] else min(cfg.MAX_SITES_PER_USER, lim["sites"])

    def allowed_intervals(user):
        floor = max(cfg.MIN_INTERVAL, limits(user)["interval"])
        return [m for m in c.intervals if m * 60 >= floor] or [floor // 60]

    def pick_interval(user, minutes):
        allowed = allowed_intervals(user)
        if minutes is None:
            return allowed[0] * 60
        m = _int(minutes, "check_interval_minutes", 1, 1440)
        if m < allowed[0]:
            raise ToolError(f"Your plan checks at most every {allowed[0]} minute(s); choose {allowed[0]} or more "
                            f"(allowed: {', '.join(map(str, allowed))}).")
        return next((a for a in allowed if a >= m), allowed[-1]) * 60

    def site_of(user, args):
        sid = _int(args.get("monitor_id"), "monitor_id", 1)
        s = store.site(sid, user["id"])
        if not s:
            raise ToolError(f"No monitor with id {sid} on this account. Use list_monitors to see the ids.")
        return s

    def monitor_view(s, now=None):
        now = now or time.time()
        last = store.last_check(s["id"])
        inc = store.open_incident(s["id"])
        up30, _ = store.uptime(s["id"], now - 30 * 86400)
        sslrow = store.ssl_status(s["id"])
        state = "paused" if s["paused"] else "down" if inc else "pending" if last is None else "up"
        out = {
            "monitor_id": s["id"], "name": s["name"], "url": s["url"], "state": state,
            "check_interval_minutes": s["interval"] // 60, "keyword": s["keyword"], "critical": bool(s["critical"]),
            "uptime_30d_percent": round(up30, 3) if up30 is not None else None,
            "last_check": None, "ssl_expires": None, "ssl_days_left": None,
            "down_since": iso(inc["started"]) if inc else None, "down_reason": inc["reason"] if inc else None,
            "created": iso(s["created"]),
        }
        if last:
            out["last_check"] = {"at": iso(last["ts"]), "ok": bool(last["ok"]), "status_code": last["status_code"],
                                 "response_ms": round(last["response_ms"]) if last["response_ms"] is not None else None,
                                 "error": last["error"]}
        if sslrow and sslrow["expires"]:
            out["ssl_expires"] = iso(sslrow["expires"])
            out["ssl_days_left"] = int((sslrow["expires"] - now) // 86400)
        elif sslrow and sslrow["error"]:
            out["ssl_error"] = sslrow["error"]
        return out

    def incident_view(i):
        end = i["ended"] or time.time()
        return {"incident_id": i["id"], "monitor_id": i["site_id"], "site": i["site_name"] if "site_name" in i.keys() else None,
                "url": i["site_url"] if "site_url" in i.keys() else None, "reason": i["reason"],
                "started": iso(i["started"]), "ended": iso(i["ended"]), "ongoing": i["ended"] is None,
                "duration_seconds": int(end - i["started"])}

    def alert_timing(user):
        """Minutes of downtime before each channel is alerted (the dashboard gets every outage at once)."""
        lad = esc.ladder(store, user, limits(user))
        return {"dashboard": 0, **{ch: lad[ch] // 60 for ch in esc.CHANNELS},
                "phone_call": "coming soon" if lad["call"] is not None else None,
                "still_down_reminder_every": (lad["reminder"] // 60) or None,
                "customizable": bool(limits(user)["custom_ladder"])}

    # ------------------------------------------------------------------ tool handlers
    async def tool_get_account(user, args):
        sub = store.subscription(user["id"])
        lim = limits(user)
        st = bl.state(sub, time.time()) if sub else "active"
        return {
            "name": user["name"], "email": user["email"], "company": user["company"],
            "plan": bl.PLAN_NAMES.get(sub["plan"], sub["plan"]) if sub else None,
            "billing_cycle": bl.cycle_of(sub) if sub else None, "billing_status": st,
            "period_end": iso(sub["period_end"]) if sub else None,
            "limits": {"monitors": max_sites(user), "contacts": lim["contacts"],
                       "shortest_check_interval_minutes": allowed_intervals(user)[0],
                       "allowed_check_intervals_minutes": allowed_intervals(user),
                       "keyword_checks": bool(lim["keyword"]), "whatsapp_alerts": bool(lim["whatsapp"])},
            "usage": {"monitors": store.count_sites(user["id"]), "contacts": store.count_people(user["id"])},
            "alert_channels_available": [ch for ch in ("whatsapp", "telegram", "email") if notifier.enabled(ch)],
            "alert_timing_minutes": alert_timing(user),
            "monitoring_paused_for_billing": st == "paused",
            "dashboard": base_url() + "/app",
        }

    async def tool_list_monitors(user, args):
        want = args.get("state")
        if want is not None and want not in ("up", "down", "paused", "pending"):
            raise ToolError("state must be one of up, down, paused, pending")
        now = time.time()
        rows = [monitor_view(s, now) for s in store.sites_for(user["id"])]
        if want:
            rows = [r for r in rows if r["state"] == want]
        return {"count": len(rows), "monitors": rows,
                "summary": {k: sum(r["state"] == k for r in rows) for k in ("up", "down", "paused", "pending")}}

    async def tool_get_monitor(user, args):
        s = site_of(user, args)
        n = _int(args.get("checks", 10), "checks", 0, 100)
        now = time.time()
        out = monitor_view(s, now)
        uptime = {}
        for label, secs in (("24h", 86400), ("7d", 7 * 86400), ("30d", 30 * 86400)):
            up, avg = store.uptime(s["id"], now - secs)
            uptime[label] = {"uptime_percent": round(up, 3) if up is not None else None,
                             "avg_response_ms": round(avg) if avg is not None else None}
        out["stats"] = uptime
        out["recent_checks"] = [{"at": iso(r["ts"]), "ok": bool(r["ok"]), "status_code": r["status_code"],
                                 "response_ms": round(r["response_ms"]) if r["response_ms"] is not None else None,
                                 "error": r["error"]} for r in store.recent_checks(s["id"], n)] if n else []
        out["recent_incidents"] = [incident_view(dict(i) | {"site_name": s["name"], "site_url": s["url"]})
                                   for i in store.incidents_for_site(s["id"], 5)]
        return out

    async def tool_list_incidents(user, args):
        limit = _int(args.get("limit", 20), "limit", 1, 200)
        ongoing = bool(args.get("ongoing_only", False))
        rows = store.incidents_for(user["id"], 1000 if (ongoing or args.get("monitor_id") is not None) else limit)
        if args.get("monitor_id") is not None:
            sid = site_of(user, args)["id"]
            rows = [r for r in rows if r["site_id"] == sid]
        if ongoing:
            rows = [r for r in rows if r["ended"] is None]
        rows = [incident_view(dict(r)) for r in rows[:limit]]
        return {"count": len(rows), "incidents": rows}

    async def tool_list_contacts(user, args):
        lim = limits(user)
        people = []
        for i, p in enumerate(store.people_for(user["id"])):
            chans = {}
            for ch, row in p["channels"].items():
                chans[ch] = {"contact_id": row["id"], "target": ("+" + row["target"]) if ch == "whatsapp" else row["target"],
                             "last_status": row["last_status"], "last_error": row["last_error"],
                             "platform_enabled": notifier.enabled(ch)}
            people.append({"person_id": p["id"], "name": p["name"], "active": i < lim["contacts"], "channels": chans})
        return {"count": len(people), "limit": lim["contacts"], "people": people,
                "manage_at": base_url() + "/app/contacts"}

    async def tool_add_monitor(user, args):
        url = str(args.get("url") or "").strip()
        name = str(args.get("name") or "").strip()[:100]
        keyword = str(args.get("keyword") or "").strip()[:200]
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname or len(url) > 500:
            raise ToolError("url must be a full http:// or https:// address of at most 500 characters.")
        if not await host_is_public(p.hostname):
            raise ToolError("That address points to a private or internal network; only public websites can be monitored.")
        if keyword and not limits(user)["keyword"]:
            raise ToolError("Keyword checks are not included in your plan; omit keyword or upgrade the plan.")
        interval = pick_interval(user, args.get("check_interval_minutes"))
        dup = next((s for s in store.sites_for(user["id"]) if s["url"] == url), None)
        if dup:
            raise ToolError(f"{url} is already monitored as monitor_id {dup['id']} ({dup['name']}).")
        cap = max_sites(user)
        if store.count_sites(user["id"]) >= cap:
            plan = bl.PLAN_NAMES.get(store.subscription(user["id"])["plan"], "")
            raise ToolError(f"The {plan} plan allows {cap} monitors and all are in use. Delete one or upgrade the plan.")
        sid = store.add_site(user["id"], name or p.hostname, url, keyword or None, interval)
        return {"created": True, "monitor": monitor_view(store.site(sid, user["id"])),
                "note": "The first check runs within about a minute."}

    async def tool_update_monitor(user, args):
        s = site_of(user, args)
        name = str(args["name"]).strip()[:100] if args.get("name") is not None else s["name"]
        if not name:
            raise ToolError("name cannot be empty.")
        keyword = s["keyword"]
        if "keyword" in args and args["keyword"] is not None:
            keyword = str(args["keyword"]).strip()[:200] or None
            if keyword and not limits(user)["keyword"]:
                raise ToolError("Keyword checks are not included in your plan.")
        interval = pick_interval(user, args["check_interval_minutes"]) if args.get("check_interval_minutes") is not None \
            else s["interval"]
        store.update_site(s["id"], user["id"], name, keyword, interval)
        if args.get("critical") is not None:
            if not limits(user)["critical"]:
                raise ToolError("Critical sites are included in Business and Managed plans.")
            store.set_site_critical(s["id"], user["id"], bool(args["critical"]))
        return {"updated": True, "monitor": monitor_view(store.site(s["id"], user["id"]))}

    async def tool_pause_monitor(user, args):
        s = site_of(user, args)
        store.set_paused(s["id"], user["id"], True)
        return {"paused": True, "monitor": monitor_view(store.site(s["id"], user["id"]))}

    async def tool_resume_monitor(user, args):
        s = site_of(user, args)
        store.set_paused(s["id"], user["id"], False)
        return {"resumed": True, "monitor": monitor_view(store.site(s["id"], user["id"]))}

    async def tool_check_now(user, args):
        s = site_of(user, args)
        if s["paused"]:
            raise ToolError("This monitor is paused; resume it first.")
        store.schedule(s["id"], 0)
        return {"queued": True, "monitor_id": s["id"], "note": "Call get_monitor in about a minute for the result."}

    async def tool_delete_monitor(user, args):
        s = site_of(user, args)
        if args.get("confirm") is not True:
            raise ToolError("Not deleted. Ask the user to confirm, then call again with confirm=true.")
        store.delete_site(s["id"], user["id"])
        return {"deleted": True, "monitor_id": s["id"], "name": s["name"], "url": s["url"]}

    async def tool_send_test_alert(user, args):
        cid = _int(args.get("contact_id"), "contact_id", 1)
        contact = store.contact(cid, user["id"])
        if not contact:
            raise ToolError(f"No contact channel with id {cid}. Use list_contacts to see the ids.")
        if not notifier.enabled(contact["channel"]):
            raise ToolError(f"{contact['channel'].title()} alerts are not enabled on the platform.")
        from . import abuse
        why = abuse.allow_test(store, user, contact["channel"])
        if why:
            raise ToolError(t("en", why, n=abuse.caps(store)["test" if why == "cap_test_reached" else "wa"]))
        lang = alert_lang(user)
        if contact["channel"] == "whatsapp":
            wl = wa_lang(lang)
            test = build_alert("alert_up", "[TEST]", lang, t(wl, "wa_test_site"), cfg.BASE_URL,
                               duration=t(wl, "wa_test_duration"), time=fmt_time(time.time(), wl))
        else:
            test = build_alert("alert_test", "[TEST]", lang, cfg.APP_NAME, cfg.BASE_URL, app=cfg.APP_NAME)
        try:
            await notifier.send_one(contact, test)
        except Exception as e:
            raise ToolError(f"Sending failed: {str(e)[:200]}")
        target = ("+" + contact["target"]) if contact["channel"] == "whatsapp" else contact["target"]
        return {"sent": True, "channel": contact["channel"], "to": target}

    HANDLERS = {
        "get_account": tool_get_account, "list_monitors": tool_list_monitors, "get_monitor": tool_get_monitor,
        "list_incidents": tool_list_incidents, "list_contacts": tool_list_contacts, "add_monitor": tool_add_monitor,
        "update_monitor": tool_update_monitor, "pause_monitor": tool_pause_monitor, "resume_monitor": tool_resume_monitor,
        "check_now": tool_check_now, "delete_monitor": tool_delete_monitor, "send_test_alert": tool_send_test_alert,
    }

    # ------------------------------------------------------------------ HTTP plumbing
    CORS = {"Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept, MCP-Protocol-Version, Mcp-Method, "
                                            "Mcp-Name, Mcp-Session-Id, Last-Event-ID",
            "Access-Control-Expose-Headers": "WWW-Authenticate, Mcp-Session-Id",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Max-Age": "86400"}

    def jresp(data, status=200, headers=None):
        h = dict(CORS)
        h["Cache-Control"] = "no-store"
        h.update(headers or {})
        return web.json_response(data, status=status, headers=h, dumps=lambda o: json.dumps(o, ensure_ascii=False))

    async def preflight(request):
        return web.Response(status=204, headers=CORS)

    def rpc_error(mid, code, message, data=None):
        err = {"code": code, "message": message}
        if data is not None:
            err["data"] = data
        out = {"jsonrpc": "2.0", "error": err}
        if mid is not None:
            out["id"] = mid
        return out

    def prm_url():
        return base_url() + "/.well-known/oauth-protected-resource/mcp"

    def challenge(error=None, desc=None, scope="read write"):
        parts = [f'resource_metadata="{prm_url()}"', f'scope="{scope}"']
        if error:
            parts.insert(0, f'error="{error}"')
        if desc:
            parts.append(f'error_description="{desc}"')
        return "Bearer " + ", ".join(parts)

    def authenticate(request):
        """(user, scopes, kind, cred_id) or raises a 401 response."""
        auth = request.headers.get("Authorization", "")
        if not auth.lower().startswith("bearer "):
            raise web.HTTPUnauthorized(headers={**CORS, "WWW-Authenticate": challenge(), "Content-Type": "application/json"},
                                       text=json.dumps({"error": "invalid_token", "error_description":
                                                        "Sign in with OAuth or send an API key: Authorization: Bearer <key>"}))
        token = auth[7:].strip()
        user = cred = None
        if token.startswith("dpk_"):
            user, cred = store.user_by_api_key(token)
            kind = "key"
        elif token.startswith("dpa_"):
            user, cred = store.user_by_access_token(token)
            kind = "oauth"
            if cred and cred["resource"] != resource_url():  # audience check (RFC 8707)
                user = None
        if not user:
            raise web.HTTPUnauthorized(
                headers={**CORS, "WWW-Authenticate": challenge("invalid_token", "The token is invalid, expired or revoked"),
                         "Content-Type": "application/json"},
                text=json.dumps({"error": "invalid_token"}))
        request["mcp_client"] = cred["client_name"] if kind == "oauth" else guess_client(request)
        return user, set(cred["scope"].split()), kind, f"{kind}:{cred['id']}"

    def guess_client(request):
        """API keys don't say which app uses them; the User-Agent usually does."""
        ua = (request.headers.get("User-Agent") or "").lower()
        for needle, name in (("claude-code", "Claude Code"), ("claude", "Claude"), ("anthropic", "Claude"),
                             ("cursor", "Cursor"), ("chatgpt", "ChatGPT"), ("openai", "OpenAI"), ("windsurf", "Windsurf"),
                             ("codex", "Codex"), ("vscode", "VS Code"), ("copilot", "GitHub Copilot"), ("gemini", "Gemini"),
                             ("n8n", "n8n"), ("zapier", "Zapier"), ("make.com", "Make"), ("python", "Script (Python)"),
                             ("node", "Script (Node.js)"), ("curl", "curl")):
            if needle in ua:
                return name
        return "API key"

    def origin_ok(request):
        o = request.headers.get("Origin")
        if not o:
            return True
        p = urlparse(o)
        return p.scheme == "https" or (p.scheme == "http" and (p.hostname or "") in LOOPBACK)

    def header_value(raw):
        if raw and raw.startswith("=?base64?") and raw.endswith("?="):
            try:
                return base64.b64decode(raw[9:-2]).decode()
            except Exception:
                return None
        return raw

    async def mcp_get(request):
        if "text/html" in request.headers.get("Accept", "") and "text/event-stream" not in request.headers.get("Accept", ""):
            raise web.HTTPSeeOther("/mcp-server")
        return web.Response(status=405, headers={**CORS, "Allow": "POST"}, text="Use POST for MCP requests.")

    async def mcp_post(request):
        if not origin_ok(request):
            return jresp(rpc_error(None, -32600, "Origin not allowed"), 403)
        user, scopes, kind, cred_key = authenticate(request)
        if not call_limit.hit(cred_key):
            return jresp(rpc_error(None, -32000, "Too many requests; slow down."), 429, {"Retry-After": "30"})
        try:
            raw = await request.read()
            if len(raw) > 1_000_000:
                return jresp(rpc_error(None, -32600, "Request too large"), 413)
            msg = json.loads(raw or b"null")
        except ValueError:
            return jresp(rpc_error(None, -32700, "Parse error"), 400)
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
            return jresp(rpc_error(msg.get("id") if isinstance(msg, dict) else None, -32600,
                                   "Send one JSON-RPC 2.0 request or notification per POST."), 400)
        method, mid = msg["method"], msg.get("id")
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
        meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
        hdr_pv = request.headers.get("MCP-Protocol-Version")
        modern = META_PV in meta or (hdr_pv in MODERN)

        if "id" not in msg:  # notification
            return web.Response(status=202, headers=CORS)

        if modern:
            pv = meta.get(META_PV)
            if not pv or hdr_pv != pv or request.headers.get("Mcp-Method") != method:
                return jresp(rpc_error(mid, -32020, "Header mismatch: MCP-Protocol-Version and Mcp-Method must match "
                                                    "the request body"), 400)
            if pv not in SUPPORTED:
                return jresp(rpc_error(mid, -32022, "Unsupported protocol version",
                                       {"supported": SUPPORTED, "requested": pv}), 400)
            if pv in LEGACY:
                return jresp(rpc_error(mid, -32022, "Legacy versions use the initialize handshake",
                                       {"supported": SUPPORTED, "requested": pv}), 400)
            if method == "tools/call" and header_value(request.headers.get("Mcp-Name")) != params.get("name"):
                return jresp(rpc_error(mid, -32020, "Header mismatch: Mcp-Name must match params.name"), 400)
        else:
            if method != "initialize" and hdr_pv and hdr_pv not in LEGACY:
                return jresp(rpc_error(mid, -32022, "Unsupported protocol version",
                                       {"supported": SUPPORTED, "requested": hdr_pv}), 400)

        def ok(result, cache=False):
            if modern:
                result = {"resultType": "complete", **result}
                if cache:  # same for every account, so any cache may share it (2026-07-28 caching)
                    result.update(ttlMs=3_600_000, cacheScope="public")
            return jresp({"jsonrpc": "2.0", "id": mid, "result": result})

        def track(tool, good=True, t0=None):
            try:
                ci = params.get("clientInfo") if isinstance(params.get("clientInfo"), dict) else {}
                app = request.get("mcp_client")
                if kind == "key" and app == "API key" and ci.get("name"):
                    app = str(ci["name"])[:60]
                store.log_mcp_call(user["id"], cred_key, app, tool, good,
                                   int((time.monotonic() - t0) * 1000) if t0 else None)
            except Exception:
                log.exception("MCP usage log failed")

        caps = {"tools": {"listChanged": False}}
        if method in ("initialize", "server/discover"):
            track("(connect)")
        elif method == "tools/list":
            track("(list)")
        if method == "initialize":
            if modern:
                return jresp(rpc_error(mid, -32601, "initialize is not used in 2026-07-28; call server/discover"), 404)
            want = params.get("protocolVersion")
            return ok({"protocolVersion": want if want in LEGACY else LEGACY[0], "capabilities": caps,
                       "serverInfo": SERVER_INFO, "instructions": INSTRUCTIONS})
        if method == "server/discover":
            return ok({"supportedVersions": SUPPORTED, "capabilities": caps,
                       "_meta": {"io.modelcontextprotocol/serverInfo": SERVER_INFO}, "instructions": INSTRUCTIONS}, True)
        if method == "ping":
            return ok({})
        if method == "tools/list":
            return ok({"tools": public_tools()}, True)
        if method == "tools/call":
            name, args = params.get("name"), params.get("arguments") or {}
            if name not in HANDLERS:
                return jresp(rpc_error(mid, -32602, f"Unknown tool: {name}"), 200 if not modern else 400)
            if not isinstance(args, dict):
                return jresp(rpc_error(mid, -32602, "arguments must be an object"), 400)
            if TOOL_SCOPE[name] == "write" and "write" not in scopes:
                track(name, False)
                if kind == "oauth":
                    return jresp(rpc_error(mid, -32003, "This connection is read-only; reconnect and allow changes."),
                                 403, {"WWW-Authenticate": challenge("insufficient_scope",
                                                                     "Changing monitors needs the write scope")})
                return ok({"isError": True, "content": [{"type": "text", "text":
                           "This API key is read-only. Create a key with read & write access under "
                           f"{base_url()}/app/mcp to make changes."}]})
            t0 = time.monotonic()
            try:
                data = await HANDLERS[name](user, args)
            except ToolError as e:
                track(name, False, t0)
                return ok({"isError": True, "content": [{"type": "text", "text": str(e)}]})
            except Exception:
                log.exception("MCP tool %s failed", name)
                track(name, False, t0)
                return ok({"isError": True, "content": [{"type": "text", "text": "Internal error; please try again."}]})
            track(name, True, t0)
            log.info("MCP %s by user %s via %s", name, user["id"], kind)
            return ok({"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=1)}],
                       "structuredContent": data})
        if method in ("resources/list", "prompts/list"):
            return ok({method.split("/")[0]: []}, True)
        return jresp(rpc_error(mid, -32601, f"Method not found: {method}"), 404 if modern else 200)

    # ------------------------------------------------------------------ OAuth metadata
    async def protected_resource(request):
        return jresp({"resource": resource_url(), "authorization_servers": [base_url()],
                      "scopes_supported": list(SCOPES), "bearer_methods_supported": ["header"],
                      "resource_name": cfg.APP_NAME, "resource_documentation": base_url() + "/app/mcp"})

    async def auth_server(request):
        b = base_url()
        return jresp({
            "issuer": b, "authorization_endpoint": b + "/oauth/authorize", "token_endpoint": b + "/oauth/token",
            "registration_endpoint": b + "/oauth/register", "revocation_endpoint": b + "/oauth/revoke",
            "response_types_supported": ["code"], "response_modes_supported": ["query"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "code_challenge_methods_supported": ["S256"], "token_endpoint_auth_methods_supported": ["none"],
            "revocation_endpoint_auth_methods_supported": ["none"], "scopes_supported": list(SCOPES),
            "client_id_metadata_document_supported": True, "authorization_response_iss_parameter_supported": True,
            "service_documentation": b + "/app/mcp",
        })

    # ------------------------------------------------------------------ clients
    async def register(request):
        if not register_limit.hit(c.client_ip(request)):
            return jresp({"error": "slow_down", "error_description": "Too many registrations"}, 429)
        try:
            body = await request.json()
        except Exception:
            return jresp({"error": "invalid_client_metadata", "error_description": "Send JSON"}, 400)
        if not isinstance(body, dict):
            return jresp({"error": "invalid_client_metadata"}, 400)
        uris = body.get("redirect_uris")
        if not isinstance(uris, list) or not uris or len(uris) > 10 or not all(valid_redirect(u) for u in uris):
            return jresp({"error": "invalid_redirect_uri",
                          "error_description": "redirect_uris must be https, http://localhost or an app scheme"}, 400)
        name = str(body.get("client_name") or "").strip()[:80] or (urlparse(uris[0]).hostname or "AI agent")
        client_id = "dpc_" + secrets.token_urlsafe(24)
        store.save_oauth_client(client_id, name, uris, "dcr")
        return jresp({"client_id": client_id, "client_id_issued_at": int(time.time()), "client_name": name,
                      "redirect_uris": uris, "grant_types": ["authorization_code", "refresh_token"],
                      "response_types": ["code"], "token_endpoint_auth_method": "none"}, 201)

    async def fetch_cimd(client_id):
        """Client ID Metadata Document: the client_id is an https URL serving the client's metadata."""
        p = urlparse(client_id)
        if p.scheme != "https" or not p.hostname or p.fragment or len(client_id) > 300 or not p.path.strip("/"):
            return None, "client_id must be an https URL with a path"
        cached = store.oauth_client(client_id)
        if cached and cached["fetched"] and time.time() - cached["fetched"] < 86400:
            return cached, None
        if not await host_is_public(p.hostname):
            return None, "client_id host is not public"
        if cimd_session["s"] is None or cimd_session["s"].closed:
            cimd_session["s"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6))
        try:
            async with cimd_session["s"].get(client_id, allow_redirects=False, headers={"Accept": "application/json"}) as r:
                if r.status != 200:
                    return (cached, None) if cached else (None, f"metadata document returned HTTP {r.status}")
                raw = await r.content.read(65537)
                if len(raw) > 65536:
                    return None, "metadata document too large"
                doc = json.loads(raw)
        except Exception as e:
            return (cached, None) if cached else (None, f"could not fetch the metadata document ({type(e).__name__})")
        if not isinstance(doc, dict) or doc.get("client_id") != client_id:
            return None, "metadata document client_id does not match"
        uris = doc.get("redirect_uris")
        if not isinstance(uris, list) or not uris or not all(valid_redirect(u) for u in uris):
            return None, "metadata document has invalid redirect_uris"
        if doc.get("token_endpoint_auth_method", "none") not in ("none",):
            return None, "only public clients (token_endpoint_auth_method none) are supported"
        name = str(doc.get("client_name") or p.hostname).strip()[:80]
        store.save_oauth_client(client_id, name, uris, "cimd")
        return store.oauth_client(client_id), None

    async def load_client(client_id):
        if not client_id:
            return None, "client_id is missing"
        if client_id.startswith("https://"):
            return await fetch_cimd(client_id)
        cl = store.oauth_client(client_id)
        return (cl, None) if cl else (None, "unknown client_id; register the client first")

    # ------------------------------------------------------------------ authorize
    def auth_params(src):
        keys = ("response_type", "client_id", "redirect_uri", "scope", "state", "code_challenge",
                "code_challenge_method", "resource")
        return {k: (src.get(k) or "").strip() for k in keys}

    def error_page(request, text, status=400):
        return c.render(request, "oauth_consent.html", status, error=text, q={}, client=None)

    async def validate_authorize(request, q):
        """(client, redirect_uri) when the client and redirect are trustworthy, else an error page response.
        Errors found after that point are sent back to the client's redirect URI."""
        client, err = await load_client(q["client_id"])
        if not client:
            return None, error_page(request, t(c.lang_of(request), "oa_bad_client", detail=err))
        uris = json.loads(client["redirect_uris"])
        redirect = q["redirect_uri"] or (uris[0] if len(uris) == 1 else "")
        if not redirect or not redirect_matches(uris, redirect):
            return None, error_page(request, t(c.lang_of(request), "oa_bad_redirect"))
        return (client, redirect), None

    def back(redirect, state, **kw):
        raise web.HTTPSeeOther(with_query(redirect, state=state or None, iss=base_url(), **kw))

    def request_problem(q):
        if q["response_type"] != "code":
            return "unsupported_response_type", "response_type must be code"
        if not q["code_challenge"] or q["code_challenge_method"] != "S256" \
                or not re.fullmatch(r"[A-Za-z0-9_\-]{43,128}", q["code_challenge"]):
            return "invalid_request", "PKCE with code_challenge_method=S256 is required"
        if normalize_resource(q["resource"]) is None:
            return "invalid_target", f"resource must be {resource_url()}"
        return None

    def wanted_scopes(q):
        asked = [s for s in q["scope"].split() if s in SCOPES]
        return asked or list(SCOPES)

    async def authorize_get(request):
        q = auth_params(request.query)
        ok_, resp = await validate_authorize(request, q)
        if not ok_:
            return resp
        client, redirect = ok_
        prob = request_problem(q)
        if prob:
            back(redirect, q["state"], error=prob[0], error_description=prob[1])
        if not request.get("user"):
            raise web.HTTPSeeOther("/login?" + urlencode({"next": request.path_qs}))
        q["redirect_uri"] = redirect
        resp = c.render(request, "oauth_consent.html", client=client, q=q, wants=wanted_scopes(q),
                        redirect_host=urlparse(redirect).hostname or urlparse(redirect).scheme + ":",
                        verified_domain=urlparse(client["client_id"]).hostname if client["kind"] == "cimd" else None)
        rp = urlparse(redirect)
        target = f"{rp.scheme}://{rp.netloc}" if rp.scheme in ("http", "https") else f"{rp.scheme}:"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            f"form-action 'self' {target}; frame-ancestors 'none'")
        return resp

    async def authorize_post(request):
        if not request.get("user"):
            raise web.HTTPSeeOther("/login")
        data = await c.form(request)
        c.check_csrf(request, data)
        q = auth_params(data)
        ok_, resp = await validate_authorize(request, q)
        if not ok_:
            return resp
        client, redirect = ok_
        prob = request_problem(q)
        if prob:
            back(redirect, q["state"], error=prob[0], error_description=prob[1])
        if data.get("decision") != "allow":
            back(redirect, q["state"], error="access_denied", error_description="The user declined")
        wants = wanted_scopes(q)
        granted = ["read"] + (["write"] if "write" in wants and data.get("allow_write") == "1" else [])
        code = store.create_oauth_code(client["client_id"], request["user"]["id"], redirect, q["code_challenge"],
                                       " ".join(granted), normalize_resource(q["resource"]), CODE_TTL)
        log.info("OAuth consent: user %s -> %s (%s)", request["user"]["id"], client["name"], " ".join(granted))
        back(redirect, q["state"], code=code)

    # ------------------------------------------------------------------ token
    def token_error(error, desc, status=400):
        return jresp({"error": error, "error_description": desc}, status)

    async def token(request):
        if not token_limit.hit(c.client_ip(request)):
            return token_error("slow_down", "Too many requests", 429)
        ctype = request.headers.get("Content-Type", "")
        try:
            data = dict(await request.json()) if "json" in ctype else {k: str(v) for k, v in (await request.post()).items()}
        except Exception:
            return token_error("invalid_request", "Send application/x-www-form-urlencoded")
        gt, client_id = data.get("grant_type"), data.get("client_id", "")
        if gt == "authorization_code":
            code, verifier = data.get("code", ""), data.get("code_verifier", "")
            row = store.take_oauth_code(code) if code else None
            if not row or row["used"] or row["expires"] < time.time():
                return token_error("invalid_grant", "The code is invalid, expired or already used")
            if client_id and client_id != row["client_id"]:
                return token_error("invalid_grant", "The code was issued to another client")
            if data.get("redirect_uri") and data["redirect_uri"] != row["redirect_uri"]:
                return token_error("invalid_grant", "redirect_uri does not match")
            if not verifier or not hmac.compare_digest(b64url(hashlib.sha256(verifier.encode()).digest()), row["challenge"]):
                return token_error("invalid_grant", "PKCE verification failed")
            if data.get("resource") and normalize_resource(data["resource"]) != row["resource"]:
                return token_error("invalid_target", "resource does not match the authorization request")
            cl = store.oauth_client(row["client_id"])
            access, refresh = store.create_grant(row["user_id"], row["client_id"], cl["name"] if cl else "AI agent",
                                                 row["scope"], row["resource"], ACCESS_TTL, REFRESH_TTL)
            return jresp({"access_token": access, "token_type": "Bearer", "expires_in": ACCESS_TTL,
                          "refresh_token": refresh, "scope": row["scope"]})
        if gt == "refresh_token":
            grant, pair = store.rotate_grant(data.get("refresh_token", ""), client_id, ACCESS_TTL, REFRESH_TTL)
            if not grant:
                return token_error("invalid_grant", "The refresh token is invalid, expired or revoked")
            if data.get("resource") and normalize_resource(data["resource"]) != grant["resource"]:
                return token_error("invalid_target", "resource does not match")
            return jresp({"access_token": pair[0], "token_type": "Bearer", "expires_in": ACCESS_TTL,
                          "refresh_token": pair[1], "scope": grant["scope"]})
        return token_error("unsupported_grant_type", "Use authorization_code or refresh_token")

    async def revoke(request):
        try:
            data = await request.post()
            tok = str(data.get("token", ""))
        except Exception:
            tok = ""
        if tok:
            store.revoke_token(tok)
        return web.Response(status=200, headers=CORS)

    # ------------------------------------------------------------------ public page
    async def public_page(request):
        lang = c.lang_of(request)
        b = base_url()
        faq = [{"q": t(lang, f"mp_fq{n}"), "a": t(lang, f"mp_fa{n}")} for n in range(1, 7)]
        page_url = b + "/mcp-server" + ("?lang=en" if lang == "en" else "")
        m = site.meta(store, request.path, lang, page="mcp")
        schema = site.ld({"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "@id": page_url + "#page", "url": page_url, "name": m["title"],
             "description": m["description"], "inLanguage": "id-ID" if lang == "id" else "en",
             "isPartOf": {"@id": b + "/#website"}, "about": {"@id": b + "/#mcp"}},
            {"@type": "WebAPI", "@id": b + "/#mcp", "name": "diPantau MCP server", "url": resource_url(),
             "description": t(lang, "mp_lead"), "documentation": page_url,
             "provider": {"@type": "Organization", "@id": b + "/#org"},
             "termsOfService": b + "/privasi"},
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"],
                                                  "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]},
        ]})
        return c.render(request, "mcp_public.html", meta=m, schema=schema, mcp_url=resource_url(), faq=faq,
                        tool_list=[(x["name"], x["scope"]) for x in TOOLS])

    # ------------------------------------------------------------------ settings page
    def page(request, status=200, **extra):
        user = request["user"]
        keys = [dict(k) | {"created_fmt": c.fmt_date(k["created"], user["lang"]),
                           "used_fmt": c.ago(k["last_used"], user["lang"]) if k["last_used"] else None}
                for k in store.api_keys_for(user["id"])]
        grants = [dict(g) | {"created_fmt": c.fmt_date(g["created"], user["lang"]),
                             "used_fmt": c.ago(g["last_used"], user["lang"]) if g["last_used"] else None}
                  for g in store.grants_for(user["id"])]
        return c.render(request, "mcp.html", status, page="mcp", keys=keys, grants=grants, mcp_url=resource_url(),
                        tool_list=[(x["name"], x["title"], x["scope"]) for x in TOOLS], **extra)

    async def settings_get(request):
        return page(request)

    async def key_create(request):
        user = request["user"]
        data = await c.form(request)
        c.check_csrf(request, data)
        name = (data.get("name") or "").strip()[:60] or "AI agent"
        scope = "read write" if data.get("access") == "write" else "read"
        if store.count_api_keys(user["id"]) >= MAX_KEYS:
            return page(request, 400, error=t(user["lang"], "mcp_err_keys", n=MAX_KEYS))
        key = store.create_api_key(user["id"], name, scope)
        log.info("API key created for user %s (%s)", user["id"], scope)
        resp = page(request, new_key=key, new_key_name=name)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    async def key_revoke(request):
        user = request["user"]
        data = await c.form(request)
        c.check_csrf(request, data)
        store.revoke_api_key(int(request.match_info["id"]), user["id"])
        c.redirect("/app/mcp", msg="saved", ok="1")

    async def grant_revoke(request):
        user = request["user"]
        data = await c.form(request)
        c.check_csrf(request, data)
        store.revoke_grant(int(request.match_info["id"]), user["id"])
        c.redirect("/app/mcp", msg="saved", ok="1")

    return [
        web.get("/mcp-server", public_page),
        web.post("/mcp", mcp_post), web.get("/mcp", mcp_get), web.delete("/mcp", mcp_get),
        web.options("/mcp", preflight),
        web.get("/.well-known/oauth-protected-resource", protected_resource),
        web.get("/.well-known/oauth-protected-resource/mcp", protected_resource),
        web.get("/.well-known/oauth-authorization-server", auth_server),
        web.options("/.well-known/oauth-protected-resource", preflight),
        web.options("/.well-known/oauth-protected-resource/mcp", preflight),
        web.options("/.well-known/oauth-authorization-server", preflight),
        web.post("/oauth/register", register), web.options("/oauth/register", preflight),
        web.get("/oauth/authorize", authorize_get), web.post("/oauth/authorize", authorize_post),
        web.post("/oauth/token", token), web.options("/oauth/token", preflight),
        web.post("/oauth/revoke", revoke), web.options("/oauth/revoke", preflight),
        web.get("/app/mcp", settings_get),
        web.post("/app/mcp/keys", key_create),
        web.post(r"/app/mcp/keys/{id:\d+}/revoke", key_revoke),
        web.post(r"/app/mcp/grants/{id:\d+}/revoke", grant_revoke),
    ]
