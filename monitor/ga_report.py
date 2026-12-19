"""Website analytics for the admin Overview, read from the Google Analytics 4 Data API.

Connection (Admin -> Platform settings -> Google Analytics): the GA4 property ID and a Google Cloud service
account key (JSON). The service account's e-mail must be added to the GA4 property as a Viewer. The key is kept
in app settings, never shown again, and used only to sign short-lived read-only tokens (analytics.readonly).

Reports are cached for 15 minutes per period so the Overview stays fast and well inside the API quota.
"""

import asyncio
import base64
import json
import logging
import time

import os

import aiohttp

log = logging.getLogger("ga_report")

KEY = "ga_api"
SCOPE = "https://www.googleapis.com/auth/analytics.readonly"
TOKEN_URL = os.environ.get("GA_TOKEN_URL", "https://oauth2.googleapis.com/token")  # overridable for tests
API = os.environ.get("GA_API_BASE", "https://analyticsdata.googleapis.com") + "/v1beta/properties/{prop}:{method}"
PERIODS = (7, 28, 90)
CACHE_TTL = 900
CONVERSIONS = ("sign_up", "start_trial", "site_activated", "purchase")

_token = {"v": None, "exp": 0, "who": None}
_cache = {}


# connection ----------------------------------------------------------------------
def conf(store):
    try:
        return json.loads(store.get_setting(KEY) or "{}")
    except ValueError:
        return {}


def connected(store):
    c = conf(store)
    return bool(c.get("property") and c.get("sa"))


def public_info(store):
    """What the settings page may show: never the key itself."""
    c = conf(store)
    sa = c.get("sa") or {}
    return {"property": c.get("property", ""), "email": sa.get("client_email", ""), "connected": connected(store),
            "error": c.get("error", ""), "checked": c.get("checked")}


def parse_key(text):
    """Validate a service account key (JSON text). Returns the dict or raises ValueError with a reason key."""
    try:
        sa = json.loads(text)
    except ValueError:
        raise ValueError("ga_err_json")
    if not isinstance(sa, dict) or sa.get("type") != "service_account" or not sa.get("private_key") or not sa.get("client_email"):
        raise ValueError("ga_err_json")
    from cryptography.hazmat.primitives import serialization
    try:
        serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    except Exception:
        raise ValueError("ga_err_json")
    return {k: sa[k] for k in ("client_email", "private_key", "private_key_id", "token_uri") if k in sa}


def save(store, prop=None, sa=None, clear=False):
    c = {} if clear else conf(store)
    if prop is not None:
        c["property"] = prop
    if sa is not None:
        c["sa"] = sa
    c.pop("error", None)
    store.set_setting(KEY, json.dumps(c))
    _token.update(v=None, exp=0, who=None)
    _cache.clear()


def _set_status(store, error=""):
    c = conf(store)
    if not c:
        return
    c["error"], c["checked"] = error, time.time()
    store.set_setting(KEY, json.dumps(c))


# auth -----------------------------------------------------------------------------
def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _assertion(sa):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now = int(time.time())
    head = {"alg": "RS256", "typ": "JWT"}
    if sa.get("private_key_id"):
        head["kid"] = sa["private_key_id"]
    claims = {"iss": sa["client_email"], "scope": SCOPE, "aud": TOKEN_URL, "iat": now, "exp": now + 3600}
    signing = _b64(json.dumps(head, separators=(",", ":")).encode()) + "." + _b64(json.dumps(claims, separators=(",", ":")).encode())
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = key.sign(signing.encode(), padding.PKCS1v15(), hashes.SHA256())
    return signing + "." + _b64(sig)


async def _access_token(session, sa):
    if _token["v"] and _token["who"] == sa["client_email"] and _token["exp"] > time.time() + 60:
        return _token["v"]
    data = {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": _assertion(sa)}
    async with session.post(TOKEN_URL, data=data, timeout=aiohttp.ClientTimeout(total=15)) as r:
        body = await r.json(content_type=None)
        if r.status != 200:
            raise GAError("ga_err_auth", body.get("error_description") or body.get("error") or str(r.status))
    _token.update(v=body["access_token"], exp=time.time() + int(body.get("expires_in", 3600)), who=sa["client_email"])
    return _token["v"]


class GAError(Exception):
    def __init__(self, key, detail=""):
        super().__init__(detail or key)
        self.key, self.detail = key, detail


async def _call(session, store, method, body):
    c = conf(store)
    token = await _access_token(session, c["sa"])
    url = API.format(prop=c["property"], method=method)
    async with session.post(url, json=body, headers={"Authorization": f"Bearer {token}"},
                            timeout=aiohttp.ClientTimeout(total=20)) as r:
        data = await r.json(content_type=None)
        if r.status == 403:
            raise GAError("ga_err_access", (data.get("error") or {}).get("message", ""))
        if r.status == 404:
            raise GAError("ga_err_property", (data.get("error") or {}).get("message", ""))
        if r.status != 200:
            raise GAError("ga_err_api", (data.get("error") or {}).get("message", "") or str(r.status))
        return data


# reports ---------------------------------------------------------------------------
def _ranges(days):
    return [{"startDate": f"{days}daysAgo", "endDate": "today", "name": "cur"},
            {"startDate": f"{days * 2}daysAgo", "endDate": f"{days + 1}daysAgo", "name": "prev"}]


def _m(names):
    return [{"name": n} for n in names]


def _rows(rep):
    out = []
    for r in rep.get("rows") or []:
        out.append(([d.get("value", "") for d in r.get("dimensionValues") or []],
                    [float(m.get("value") or 0) for m in r.get("metricValues") or []]))
    return out


async def fetch(session, store, days):
    cur = {"startDate": f"{days}daysAgo", "endDate": "today"}
    totals_m = ["activeUsers", "newUsers", "sessions", "screenPageViews", "averageSessionDuration", "engagementRate"]
    batch1 = {"requests": [
        {"dateRanges": _ranges(days), "metrics": _m(totals_m)},
        {"dateRanges": [cur], "dimensions": [{"name": "date"}], "metrics": _m(["activeUsers", "sessions"]),
         "orderBys": [{"dimension": {"dimensionName": "date"}}], "limit": 400},
        {"dateRanges": [cur], "dimensions": [{"name": "pagePath"}], "metrics": _m(["screenPageViews", "activeUsers"]),
         "orderBys": [{"metric": {"metricName": "screenPageViews"}, "desc": True}], "limit": 8},
        {"dateRanges": [cur], "dimensions": [{"name": "sessionDefaultChannelGroup"}], "metrics": _m(["sessions"]),
         "orderBys": [{"metric": {"metricName": "sessions"}, "desc": True}], "limit": 8},
        {"dateRanges": [cur], "dimensions": [{"name": "country"}], "metrics": _m(["activeUsers"]),
         "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}], "limit": 8},
    ]}
    batch2 = {"requests": [
        {"dateRanges": [cur], "dimensions": [{"name": "deviceCategory"}], "metrics": _m(["activeUsers"])},
        {"dateRanges": _ranges(days), "dimensions": [{"name": "eventName"}], "metrics": _m(["eventCount"]),
         "dimensionFilter": {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(CONVERSIONS)}}}},
        {"dateRanges": [cur], "dimensions": [{"name": "sessionSource"}], "metrics": _m(["sessions"]),
         "orderBys": [{"metric": {"metricName": "sessions"}, "desc": True}], "limit": 6},
    ]}
    (b1, b2, rt) = await asyncio.gather(
        _call(session, store, "batchRunReports", batch1),
        _call(session, store, "batchRunReports", batch2),
        _call(session, store, "runRealtimeReport", {"metrics": [{"name": "activeUsers"}]}),
    )
    r = b1.get("reports") or []
    s = b2.get("reports") or []

    # totals: rows carry a dateRange dimension when two ranges are asked
    tot = {"cur": [0.0] * len(totals_m), "prev": [0.0] * len(totals_m)}
    for dims, vals in _rows(r[0]):
        tot[dims[-1] if dims else "cur"] = vals
    kpis = []
    for i, name in enumerate(totals_m):
        a, b = tot["cur"][i], tot["prev"][i]
        delta = None if not b else (a - b) / b * 100
        kpis.append({"key": name, "v": a, "prev": b, "delta": delta})

    daily = [{"d": d[0], "users": int(v[0]), "sessions": int(v[1])} for d, v in _rows(r[1])]
    pages = [{"path": d[0], "views": int(v[0]), "users": int(v[1])} for d, v in _rows(r[2])]
    channels = [{"name": d[0] or "(not set)", "sessions": int(v[0])} for d, v in _rows(r[3])]
    countries = [{"name": d[0] or "(not set)", "users": int(v[0])} for d, v in _rows(r[4])]
    devices = [{"name": d[0], "users": int(v[0])} for d, v in _rows(s[0])]
    conv = {n: {"cur": 0, "prev": 0} for n in CONVERSIONS}
    for d, v in _rows(s[1]):
        if d and d[0] in conv:
            conv[d[0]][d[-1] if len(d) > 1 else "cur"] = int(v[0])
    sources = [{"name": d[0] or "(direct)", "sessions": int(v[0])} for d, v in _rows(s[2])]
    live = int(sum(v[0] for _, v in _rows(rt)))
    return {"days": days, "kpis": kpis, "daily": _fill_days(daily, days), "pages": pages, "channels": channels,
            "countries": countries, "devices": devices, "conv": conv, "sources": sources, "live": live,
            "fetched": time.time()}


def _fill_days(daily, days):
    """Every day in the period, zeros where GA has no row, oldest first."""
    import datetime as dt
    have = {r["d"]: r for r in daily}
    today = dt.date.today()
    out = []
    for i in range(days, -1, -1):
        d = (today - dt.timedelta(days=i)).strftime("%Y%m%d")
        out.append(have.get(d, {"d": d, "users": 0, "sessions": 0}))
    return out


async def report(session, store, days, fresh=False):
    """Cached report, or {"error": key} when GA can't be read. Never raises."""
    if not connected(store):
        return None
    days = days if days in PERIODS else 28
    hit = _cache.get(days)
    if hit and not fresh and time.time() - hit["fetched"] < CACHE_TTL:
        return hit
    try:
        data = await fetch(session, store, days)
        _cache[days] = data
        if conf(store).get("error"):
            _set_status(store, "")
        return data
    except GAError as e:
        log.warning("GA report failed: %s %s", e.key, e.detail)
        _set_status(store, e.key)
        return {"error": e.key, "detail": e.detail[:200]}
    except (aiohttp.ClientError, asyncio.TimeoutError) as e:
        log.warning("GA report failed: %s", e)
        return {"error": "ga_err_network"}
    except Exception:
        log.exception("GA report failed")
        return {"error": "ga_err_api"}


# view helpers ------------------------------------------------------------------------
def chart(daily, w=720, h=200, pad=28):
    """Server-drawn SVG geometry for users (area + line) and sessions (line). No scripts, CSP-safe."""
    n = len(daily)
    if n < 2:
        return None
    top = max([r["sessions"] for r in daily] + [r["users"] for r in daily] + [1])
    # round the axis maximum up to a friendly number
    step = 10 ** max(0, len(str(int(top))) - 1)
    ymax = max(step, ((int(top) + step - 1) // step) * step)
    iw, ih = w - pad - 8, h - pad - 10
    def xy(i, v):
        return round(pad + iw * i / (n - 1), 1), round(10 + ih - ih * v / ymax, 1)
    u = [xy(i, r["users"]) for i, r in enumerate(daily)]
    s = [xy(i, r["sessions"]) for i, r in enumerate(daily)]
    line = lambda pts: "M" + " L".join(f"{x},{y}" for x, y in pts)
    area = line(u) + f" L{u[-1][0]},{10 + ih} L{u[0][0]},{10 + ih} Z"
    grid = [{"y": round(10 + ih - ih * k / 4, 1), "v": int(ymax * k / 4)} for k in range(5)]
    every = max(1, n // 6)
    ticks = [{"x": u[i][0], "label": f"{daily[i]['d'][6:8]}/{daily[i]['d'][4:6]}"} for i in range(0, n, every)]
    dots = [{"x": u[i][0], "y": u[i][1], "s": s[i][1], "d": f"{daily[i]['d'][6:8]}/{daily[i]['d'][4:6]}",
             "users": daily[i]["users"], "sessions": daily[i]["sessions"]} for i in range(n)]
    return {"w": w, "h": h, "users": line(u), "sessions": line(s), "area": area, "grid": grid, "ticks": ticks,
            "pad": pad, "bottom": 10 + ih, "right": w - 8, "dots": dots, "colw": round(iw / (n - 1), 1)}


def duration(sec):
    sec = int(sec or 0)
    return f"{sec // 60}m {sec % 60:02d}s" if sec >= 60 else f"{sec}s"


def compact(n):
    n = float(n or 0)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 10_000:
        return f"{n / 1000:.0f}K"
    if n >= 1000:
        return f"{n / 1000:.1f}K".replace(".0K", "K")
    return f"{int(n):,}".replace(",", ".")
