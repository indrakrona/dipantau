"""Website performance reports: daily, weekly, monthly, quarterly and yearly.

Only completed periods can be downloaded (Jakarta time): a day after midnight, a week (Monday to Sunday) from
Monday, a month from the 1st of the next month, a quarter from the 1st of the next quarter, a year from 1 January.

Raw checks are pruned after KEEP_DAYS, so every day is rolled up into `site_daily` (one row per website per day)
by a nightly job; reports are built from those rows, with the raw checks used for hourly detail and exact
percentiles where they still exist.
"""

import asyncio
import csv
import datetime as dt
import io
import logging
import math
import time

from . import report as rp
from . import settings as cfg
from .i18n import fmt_duration, t

log = logging.getLogger("dipantau.perf")

KINDS = ("daily", "weekly", "monthly", "quarterly", "yearly")
MAX_CUSTOM_DAYS = 366
LIST_LIMIT = {"daily": 31, "weekly": 26, "monthly": 36, "quarterly": 12, "yearly": 10}
MORE_LIMIT = {"daily": 366, "weekly": 104, "monthly": 120, "quarterly": 40, "yearly": 20}
SLA = 99.9

MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                 "November", "December"],
          "id": ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
                 "November", "Desember"]}


# ------------------------------------------------------------------ calendar
def today():
    return dt.datetime.now(cfg.TZ).date()


def day_start(d):
    """Epoch seconds of 00:00 Jakarta time on date d."""
    return dt.datetime(d.year, d.month, d.day, tzinfo=cfg.TZ).timestamp()


def to_date(ts):
    return dt.datetime.fromtimestamp(ts, cfg.TZ).date()


def _add_months(d, n):
    m = d.month - 1 + n
    return dt.date(d.year + m // 12, m % 12 + 1, 1)


def period_start(kind, d):
    """First day of the period of this kind that contains date d."""
    if kind == "daily":
        return d
    if kind == "weekly":
        return d - dt.timedelta(days=d.weekday())
    if kind == "monthly":
        return d.replace(day=1)
    if kind == "quarterly":
        return dt.date(d.year, (d.month - 1) // 3 * 3 + 1, 1)
    return dt.date(d.year, 1, 1)


def period_end(kind, start):
    """First day after the period (exclusive end)."""
    if kind == "daily":
        return start + dt.timedelta(days=1)
    if kind == "weekly":
        return start + dt.timedelta(days=7)
    if kind == "monthly":
        return _add_months(start, 1)
    if kind == "quarterly":
        return _add_months(start, 3)
    return dt.date(start.year + 1, 1, 1)


def key_of(kind, start):
    if kind == "daily":
        return start.isoformat()
    if kind == "weekly":
        y, w, _ = start.isocalendar()
        return f"{y}-W{w:02d}"
    if kind == "monthly":
        return start.strftime("%Y-%m")
    if kind == "quarterly":
        return f"{start.year}-Q{(start.month - 1) // 3 + 1}"
    return str(start.year)


def parse_key(kind, key):
    """Period start for a key, or None if the key is not valid for that kind."""
    try:
        if kind == "daily":
            return dt.date.fromisoformat(key)
        if kind == "weekly":
            y, w = key.split("-W")
            return dt.date.fromisocalendar(int(y), int(w), 1)
        if kind == "monthly":
            y, m = key.split("-")
            return dt.date(int(y), int(m), 1)
        if kind == "quarterly":
            y, q = key.split("-Q")
            q = int(q)
            return dt.date(int(y), (q - 1) * 3 + 1, 1) if 1 <= q <= 4 else None
        if kind == "yearly":
            return dt.date(int(key), 1, 1)
    except (ValueError, TypeError, AttributeError):
        return None
    return None


def fmt_day(d, lang, year=True):
    m = MONTHS[lang if lang in MONTHS else "en"][d.month - 1]
    m = m if lang == "id" else m[:3]
    return f"{d.day} {m} {d.year}" if year else f"{d.day} {m}"


def compact_range(a, b, lang):
    """'14 – 20 Dec 2026', '28 Dec 2026 – 3 Jan 2027'."""
    if a.year != b.year:
        return f"{fmt_day(a, lang)} – {fmt_day(b, lang)}"
    if a.month != b.month:
        return f"{fmt_day(a, lang, year=False)} – {fmt_day(b, lang)}"
    return f"{a.day} – {fmt_day(b, lang)}"


def label(kind, start, lang):
    lang = lang if lang in MONTHS else "en"
    end = period_end(kind, start) - dt.timedelta(days=1)
    if kind == "daily":
        wd = (["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] if lang == "en"
              else ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])[start.weekday()]
        return f"{wd}, {fmt_day(start, lang)}"
    if kind == "weekly":
        y, w, _ = start.isocalendar()
        return f"{t(lang, 'pr_week', n=w)}, {y}"
    if kind == "monthly":
        return f"{MONTHS[lang][start.month - 1]} {start.year}"
    if kind == "quarterly":
        q = (start.month - 1) // 3 + 1
        return f"Q{q} {start.year} · {MONTHS[lang][start.month - 1][:3]} – {MONTHS[lang][end.month - 1][:3]}"
    return str(start.year)


def range_text(kind, start, lang):
    end = period_end(kind, start) - dt.timedelta(days=1)
    return fmt_day(start, lang) if start == end else f"{fmt_day(start, lang)} – {fmt_day(end, lang)}"


def first_day_for(store, user_id):
    """The first day the account watched a website, or None."""
    sites = store.sites_for(user_id)
    if not sites:
        return None
    return to_date(min(s["created"] for s in sites))


def periods(kind, first, now_day=None, more=False):
    """Completed periods (newest first) that overlap the account's monitoring, plus the one in progress."""
    now_day = now_day or today()
    current = period_start(kind, now_day)
    out = []
    if first is None:
        return out, current
    start = current
    limit = (MORE_LIMIT if more else LIST_LIMIT)[kind]
    while len(out) < limit:
        start = period_start(kind, start - dt.timedelta(days=1))
        if period_end(kind, start) <= first:
            break
        out.append(start)
    return out, current


def is_available(kind, start, first, now_day=None):
    now_day = now_day or today()
    return first is not None and period_end(kind, start) <= now_day and period_end(kind, start) > first


def unlock_day(kind, start):
    """The date a period's report becomes available."""
    return period_end(kind, start)


# ------------------------------------------------------------------ daily roll-up
def _p95(values):
    if not values:
        return None
    v = sorted(values)
    return v[min(len(v) - 1, int(math.ceil(0.95 * len(v))) - 1)]


def compute_day(store, sites, day):
    """One `site_daily` row per website for a completed day."""
    start, end = day_start(day), day_start(day + dt.timedelta(days=1))
    ids = [s["id"] for s in sites if s["created"] < end]
    if not ids:
        return []
    checks = {}
    for c in store.day_checks(ids, start, end):
        checks.setdefault(c["site_id"], []).append(c)
    incs = {}
    for i in store.incidents_overlapping(ids, start, end):
        incs.setdefault(i["site_id"], []).append(i)
    now = time.time()
    rows = []
    for s in sites:
        if s["id"] not in ids:
            continue
        cs = checks.get(s["id"], [])
        down, started = 0.0, 0
        for i in incs.get(s["id"], []):
            a, b = max(i["started"], start), min(i["ended"] or now, end)
            down += max(0.0, b - a)
            started += start <= i["started"] < end
        watched = max(0.0, min(end, now) - max(start, s["created"]))
        if not cs and not down:
            watched = 0.0  # paused all day or not checked yet: not part of the uptime figure
        ms = [c["response_ms"] for c in cs if c["ok"] and c["response_ms"] is not None]
        rows.append({"site_id": s["id"], "day": day.isoformat(), "monitored_s": int(watched), "down_s": int(min(down, watched or down)),
                     "incidents": started, "checks": len(cs), "failed": sum(1 for c in cs if not c["ok"]),
                     "ms_avg": (sum(ms) / len(ms)) if ms else None, "ms_p95": _p95(ms), "ms_max": max(ms) if ms else None,
                     "ms_n": len(ms), "computed": now})
    return rows


def ensure_days(store, sites, days):
    """Roll up any completed day that is missing for these websites (old days without raw checks stay empty)."""
    ids = [s["id"] for s in sites]
    todo = [dt.date.fromisoformat(d) for d in store.daily_missing(ids, [d.isoformat() for d in days if d < today()])]
    for d in todo:
        store.save_daily(compute_day(store, sites, d))
    return len(todo)


def rollup(store, back_days=None):
    """Nightly: recompute the last two days (late incident ends) and fill any gap within raw-check retention."""
    sites = store.all_sites()
    if not sites:
        return 0
    y = today() - dt.timedelta(days=1)
    for d in (y - dt.timedelta(days=1), y):
        store.save_daily(compute_day(store, sites, d))
    back = back_days if back_days is not None else cfg.KEEP_DAYS
    first = max(to_date(min(s["created"] for s in sites)), today() - dt.timedelta(days=back))
    days = [first + dt.timedelta(days=i) for i in range((y - first).days + 1)]
    return 2 + ensure_days(store, sites, days)


async def loop(store):
    """Roll up yesterday shortly after midnight (Jakarta time); also catches up after a restart."""
    await asyncio.sleep(90)
    done = None
    while True:
        try:
            now = dt.datetime.now(cfg.TZ)
            if done != now.date() and (now.hour, now.minute) >= (0, 10):
                n = rollup(store)  # same thread as the single SQLite connection; takes well under a second
                log.info("Performance roll-up: %d day(s) computed", n)
                done = now.date()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Performance roll-up failed")
        await asyncio.sleep(600)


# ------------------------------------------------------------------ report data
def bucket_mode(kind, start, end):
    if kind != "custom":
        return {"daily": "hour", "yearly": "month", "quarterly": "week"}.get(kind, "day")
    n = (end - start).days
    return "hour" if n <= 1 else "day" if n <= 62 else "week" if n <= 200 else "month"


def build(store, user, kind, start, site_ids=None, end=None):
    """Everything a report shows, for one completed period (all the account's websites, or the ones listed).
    kind "custom" takes an explicit exclusive `end`."""
    lang = user["lang"]
    end = end or period_end(kind, start)
    mode = bucket_mode(kind, start, end)
    sites = store.sites_for(user["id"])
    if site_ids:
        sites = [s for s in sites if s["id"] in site_ids]
    t0, t1 = day_start(start), day_start(end)
    sites = [s for s in sites if s["created"] < t1]
    days = [start + dt.timedelta(days=i) for i in range((end - start).days)]
    ensure_days(store, sites, days)
    ids = [s["id"] for s in sites]
    rows = store.daily_rows(ids, start.isoformat(), (end - dt.timedelta(days=1)).isoformat())
    raw_ok = start >= today() - dt.timedelta(days=cfg.KEEP_DAYS - 1)
    raw = store.day_checks(ids, t0, t1) if raw_ok and mode == "hour" else []  # hourly detail; longer periods use the roll-ups
    raw_by_site = {}
    for c in raw:
        raw_by_site.setdefault(c["site_id"], []).append(c)
    incs = store.incidents_overlapping(ids, t0, t1)
    names = {s["id"]: s for s in sites}

    def agg(rs):
        mon = sum(r["monitored_s"] for r in rs)
        down = sum(r["down_s"] for r in rs)
        n = sum(r["ms_n"] for r in rs)
        avg = (sum((r["ms_avg"] or 0) * r["ms_n"] for r in rs) / n) if n else None
        p95s = [(r["ms_p95"], r["ms_n"]) for r in rs if r["ms_p95"] is not None]
        p95 = (sum(p * w for p, w in p95s) / sum(w for _, w in p95s)) if p95s else None
        return {"monitored": mon, "down": down, "uptime": (100.0 * (1 - down / mon)) if mon else None,
                "checks": sum(r["checks"] for r in rs), "failed": sum(r["failed"] for r in rs),
                "incidents": sum(r["incidents"] for r in rs), "avg": avg, "p95": p95,
                "max": max([r["ms_max"] for r in rs if r["ms_max"] is not None] or [None]) if rs else None}

    per_site = []
    for s in sites:
        rs = [r for r in rows if r["site_id"] == s["id"]]
        a = agg(rs)
        if raw_by_site.get(s["id"]):  # exact percentile while raw checks still exist
            ms = [c["response_ms"] for c in raw_by_site[s["id"]] if c["ok"] and c["response_ms"] is not None]
            a["p95"] = _p95(ms) if ms else a["p95"]
        longest = max([min(i["ended"] or time.time(), t1) - max(i["started"], t0) for i in incs if i["site_id"] == s["id"]] or [0])
        ssl = store.ssl_status(s["id"])
        a.update(site=s, longest=longest, ssl=ssl["expires"] if ssl else None,
                 sla_ok=(a["uptime"] is None or a["uptime"] >= SLA))
        per_site.append(a)
    total = agg(rows)

    # chart buckets
    buckets = []
    if mode == "hour":
        for h in range(24):
            a, b = t0 + h * 3600, t0 + (h + 1) * 3600
            cs = [c for c in raw if a <= c["ts"] < b]
            down = 0.0
            for i in incs:
                down += max(0.0, min(i["ended"] or time.time(), b) - max(i["started"], a))
            mon = 3600.0 * len([s for s in sites if s["created"] < b]) if cs or down else 0.0
            ms = [c["response_ms"] for c in cs if c["ok"] and c["response_ms"] is not None]
            buckets.append({"label": f"{h:02d}", "uptime": (100.0 * (1 - min(down, mon) / mon)) if mon else None,
                            "avg": (sum(ms) / len(ms)) if ms else None})
    elif mode == "month":
        m0 = start.replace(day=1)
        while m0 < end:
            a = agg([r for r in rows if r["day"].startswith(m0.isoformat()[:7])])
            lab = MONTHS[lang if lang in MONTHS else "en"][m0.month - 1][:3] + ("" if kind == "yearly" else f" {str(m0.year)[2:]}")
            buckets.append({"label": lab, "uptime": a["uptime"], "avg": a["avg"]})
            m0 = _add_months(m0, 1)
    elif mode == "week":  # one bar per week (Monday to Sunday, clipped to the period)
        ws = start
        while ws < end:
            we = min(period_end("weekly", period_start("weekly", ws)), end)
            span = {(ws + dt.timedelta(days=i)).isoformat() for i in range((we - ws).days)}
            a = agg([r for r in rows if r["day"] in span])
            buckets.append({"label": fmt_day(ws, lang, year=False), "uptime": a["uptime"], "avg": a["avg"]})
            ws = we
    else:
        for d in days:
            a = agg([r for r in rows if r["day"] == d.isoformat()])
            buckets.append({"label": str(d.day), "uptime": a["uptime"], "avg": a["avg"]})

    incidents = []
    for i in incs:
        if not (t0 <= i["started"] < t1):
            continue
        s = names.get(i["site_id"])
        dur = (i["ended"] or time.time()) - i["started"]
        incidents.append({"id": i["id"], "site": s["name"] if s else "?", "started": i["started"], "ended": i["ended"],
                          "seconds": dur, "reason": i["reason"] or ""})
    worst = min([p for p in per_site if p["uptime"] is not None], key=lambda p: p["uptime"], default=None)
    last = end - dt.timedelta(days=1)
    custom_label = fmt_day(start, lang) if start == last else f"{fmt_day(start, lang)} – {fmt_day(last, lang)}"
    return {"kind": kind, "start": start, "end": end, "mode": mode,
            "key": custom_key(start, end) if kind == "custom" else key_of(kind, start),
            "label": custom_label if kind == "custom" else label(kind, start, lang),
            "range": custom_label if kind == "custom" else range_text(kind, start, lang), "sites": per_site, "total": total, "buckets": buckets,
            "incidents": incidents, "worst": worst, "single": len(sites) == 1 and bool(site_ids), "partial_from": (
                to_date(min(s["created"] for s in sites)) if sites and min(s["created"] for s in sites) > t0 else None)}


def pct(v, lang=None):
    if v is None:
        return "–"
    if v >= 100:
        return "100%"
    s = f"{math.floor(v * 1000) / 1000:.3f}".rstrip("0").rstrip(".") if v >= 99 else f"{v:.2f}"
    return s.replace(".", ",") + "%" if lang == "id" else s + "%"


def ms(v):
    return "–" if v is None else f"{v:,.0f} ms".replace(",", ".")


# ------------------------------------------------------------------ CSV
def to_csv(store, user, kind, start, site_ids=None, end=None):
    lang = user["lang"]
    d = build(store, user, kind, start, site_ids, end)
    rows = store.daily_rows([p["site"]["id"] for p in d["sites"]], start.isoformat(),
                            (d["end"] - dt.timedelta(days=1)).isoformat())
    names = {p["site"]["id"]: p["site"] for p in d["sites"]}
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow([t(lang, "pr_c_date"), t(lang, "col_site"), "URL", t(lang, "pr_c_uptime"), t(lang, "pr_c_down_min"),
                t(lang, "pr_c_incidents"), t(lang, "pr_c_checks"), t(lang, "pr_c_failed"), t(lang, "pr_c_avg"),
                t(lang, "pr_c_p95"), t(lang, "pr_c_max")])
    for r in rows:
        s = names.get(r["site_id"])
        up = (100.0 * (1 - r["down_s"] / r["monitored_s"])) if r["monitored_s"] else None
        w.writerow([r["day"], s["name"] if s else "", s["url"] if s else "", "" if up is None else round(up, 4),
                    round(r["down_s"] / 60, 1), r["incidents"], r["checks"], r["failed"],
                    "" if r["ms_avg"] is None else round(r["ms_avg"]), "" if r["ms_p95"] is None else round(r["ms_p95"]),
                    "" if r["ms_max"] is None else round(r["ms_max"])])
    return out.getvalue()


# ------------------------------------------------------------------ PDF
L = rp.L


def _bars(pdf, x, y, w, h, buckets, field, lang, title, fmt, floor=None, good=None):
    """A labelled bar chart. For uptime, the scale starts at `floor` so small dips are visible."""
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*rp.INK)
    pdf.set_xy(x, y)
    pdf.cell(w, 5, L(title))
    top = y + 8
    ch = h - 16
    vals = [b[field] for b in buckets if b[field] is not None]
    if not vals:
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(*rp.MUTED)
        pdf.set_xy(x, top + ch / 2 - 3)
        pdf.cell(w, 6, L(t(lang, "pr_no_data")), align="C")
        return
    lo = floor if floor is not None else 0.0
    if floor is not None:
        lo = min(floor, math.floor(min(vals)) if min(vals) < floor else floor)
    hi = 100.0 if floor is not None else max(vals) * 1.15 or 1
    # grid
    pdf.set_draw_color(*rp.LINE)
    pdf.set_font("Helvetica", "", 6.5)
    pdf.set_text_color(*rp.MUTED)
    for i in range(3):
        v = lo + (hi - lo) * i / 2
        yy = top + ch - ch * i / 2
        pdf.line(x + 14, yy, x + w, yy)
        pdf.set_xy(x, yy - 2)
        pdf.cell(13, 4, L(fmt(v)), align="R")
    n = len(buckets)
    bw = (w - 16) / n
    for i, b in enumerate(buckets):
        bx = x + 15 + i * bw
        v = b[field]
        if v is not None:
            frac = max(0.02, (v - lo) / (hi - lo)) if hi > lo else 1
            bh = ch * min(1, frac)
            if field != "uptime":
                col = (94, 129, 196)  # response time: neutral blue, it isn't good or bad by itself
            else:
                col = rp.PULSE if good(v) else ((214, 69, 54) if v < 99 else (236, 164, 52))
            pdf.set_fill_color(*col)
            pdf.rect(bx + bw * .15, top + ch - bh, bw * .7, bh, style="F")
        if b["label"] and (n <= 31 or i % 2 == 0):
            pdf.set_font("Helvetica", "", 6 if n > 24 else 6.5)
            pdf.set_xy(bx - 2, top + ch + 1)
            pdf.cell(bw + 4, 4, L(b["label"]), align="C")


def to_pdf(store, user, kind, start, company, site_ids=None, end=None):
    lang = user["lang"]
    d = build(store, user, kind, start, site_ids, end)
    pdf = rp._PDF(format="A4", unit="mm")
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(15, 15, 15)
    title = t(lang, "pr_title_" + kind)
    pdf.set_title(L(f"{title} - {d['label']}"))
    head_label = d["label"] if kind != "custom" else t(lang, "pr_n_days", n=(d["end"] - d["start"]).days)
    pdf.set_author("diPantau.com")
    pdf.set_creator("diPantau.com")
    now = dt.datetime.now(cfg.TZ)
    pdf.footer_text = t(lang, "rep_footer", time=now.strftime("%d %b %Y %H:%M") + " WIB",
                        who=user["name"] or user["email"], company=company.get("legal_name") or "PT Krona Digital Jaya Inti")
    pdf.add_page()

    # header band
    pdf.set_fill_color(*rp.NIGHT)
    pdf.rect(0, 0, 210, 44, style="F")
    rp._pulse(pdf, 0, 28, 210, 14, color=(38, 110, 82), width=0.5)
    rp._mark(pdf, 15, 12, 10)
    pdf.set_xy(28, 12.5)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*rp.PULSE)
    pdf.cell(pdf.get_string_width("di"), 9, "di")
    pdf.set_text_color(255, 255, 255)
    pdf.cell(40, 9, "Pantau")
    pdf.set_xy(100, 11)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*rp.PULSE)
    pdf.cell(95, 5, L(title.upper()), align="R")
    pdf.set_xy(100, 16.5)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(95, 7, L(head_label), align="R")

    # title block
    pdf.set_xy(15, 52)
    pdf.set_font("Helvetica", "B", 19)
    pdf.set_text_color(*rp.INK)
    who = (user["company"] if "company" in user.keys() and user["company"] else None) or user["name"] or user["email"]
    head = d["sites"][0]["site"]["name"] if d["single"] and d["sites"] else who
    pdf.multi_cell(180, 9, L(head), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*rp.MUTED)
    sub = d["range"] + " · " + t(lang, "pr_tz")
    if d["single"] and d["sites"]:
        sub = d["sites"][0]["site"]["url"] + " · " + sub
    else:
        sub = t(lang, "pr_n_sites", n=len(d["sites"])) + " · " + sub
    pdf.multi_cell(180, 5, L(sub), new_x="LMARGIN", new_y="NEXT")
    if d["partial_from"]:
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.multi_cell(180, 5, L(t(lang, "pr_partial", date=fmt_day(d["partial_from"], lang))), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    if not d["sites"]:
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(*rp.MUTED)
        pdf.multi_cell(180, 6, L(t(lang, "pr_no_sites_period")), new_x="LMARGIN", new_y="NEXT")
        return bytes(pdf.output())

    # KPI boxes
    tot = d["total"]
    up = tot["uptime"]
    stats = [(t(lang, "pr_k_uptime"), pct(up, lang), up is not None and up < SLA),
             (t(lang, "pr_k_down"), fmt_duration(tot["down"], lang), tot["down"] > 0),
             (t(lang, "pr_k_incidents"), str(tot["incidents"]), tot["incidents"] > 0),
             (t(lang, "pr_k_avg"), ms(tot["avg"]), False)]
    y = pdf.get_y()
    bw = (180 - 3 * 4) / 4
    for i, (k, val, bad) in enumerate(stats):
        x = 15 + i * (bw + 4)
        pdf.set_fill_color(*(rp.NIGHT if i == 0 else (255, 255, 255)))
        pdf.set_draw_color(*(rp.NIGHT if i == 0 else rp.LINE))
        pdf.rect(x, y, bw, 22, style="DF", round_corners=True, corner_radius=2.5)
        pdf.set_xy(x + 4, y + 3.5)
        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(*((180, 196, 210) if i == 0 else rp.MUTED))
        pdf.cell(bw - 8, 4, L(k))
        pdf.set_xy(x + 4, y + 10)
        pdf.set_font("Helvetica", "B", 15)
        col = (rp.PULSE if i == 0 and not bad else ((255, 170, 160) if i == 0 else (rp.DOWN if bad and i in (1, 2) else rp.INK)))
        pdf.set_text_color(*col)
        pdf.cell(bw - 8, 8, L(val))
    pdf.set_y(y + 26)

    # verdict line
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*rp.INK)
    if up is None:
        verdict = t(lang, "pr_v_none")
    elif up >= SLA and tot["incidents"] == 0:
        verdict = t(lang, "pr_v_clean", sla=pct(SLA, lang))
    elif up >= SLA:
        verdict = t(lang, "pr_v_met", sla=pct(SLA, lang), n=tot["incidents"])
    else:
        verdict = t(lang, "pr_v_missed", sla=pct(SLA, lang), site=d["worst"]["site"]["name"] if d["worst"] else "-")
    yv = pdf.get_y()
    lines = len(pdf.multi_cell(168, 5, L(verdict), dry_run=True, output="LINES"))
    hv = lines * 5 + 7
    good = up is None or up >= SLA
    pdf.set_fill_color(*(rp.PULSE_SOFT if good else rp.DOWN_SOFT))
    pdf.rect(15, yv, 180, hv, style="F", round_corners=True, corner_radius=2.5)
    pdf.set_fill_color(*(rp.PULSE if good else rp.DOWN))
    pdf.rect(15, yv, 1.4, hv, style="F")
    pdf.set_xy(21, yv + 3.5)
    pdf.multi_cell(168, 5, L(verdict), new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(yv + hv + 2)

    # charts
    rp._h2(pdf, t(lang, "pr_trend_h_" + d["mode"]))
    y = pdf.get_y()
    _bars(pdf, 15, y, 180, 46, d["buckets"], "uptime", lang, t(lang, "pr_k_uptime"),
          lambda v: (f"{v:.1f}%" if v < 100 else "100%"), floor=99.0, good=lambda v: v >= SLA)
    _bars(pdf, 15, y + 50, 180, 46, d["buckets"], "avg", lang, t(lang, "pr_k_avg"), lambda v: f"{v:,.0f}".replace(",", "."))
    pdf.set_y(y + 100)

    # per website
    rp._h2(pdf, t(lang, "pr_sites_h"))
    head = [t(lang, "col_site"), t(lang, "pr_k_uptime"), t(lang, "pr_k_down"), t(lang, "pr_c_incidents"),
            t(lang, "pr_c_avg"), t(lang, "pr_c_p95"), "SSL"]
    widths = (52, 22, 26, 18, 22, 22, 18)
    srows = []
    for p in sorted(d["sites"], key=lambda p: (p["uptime"] if p["uptime"] is not None else 101)):
        ssl = "–"
        if p["ssl"]:
            days_left = int((p["ssl"] - time.time()) // 86400)
            ssl = t(lang, "pr_ssl_days", n=days_left) if days_left >= 0 else t(lang, "pr_ssl_expired")
        srows.append([p["site"]["name"], pct(p["uptime"], lang), fmt_duration(p["down"], lang) if p["down"] else "0",
                      str(p["incidents"]), ms(p["avg"]), ms(p["p95"]), ssl])
    _table(pdf, head, srows, widths, bad_col=1, bad=lambda v: v not in ("–", "100%") and _num(v) < SLA)

    # incidents
    rp._h2(pdf, t(lang, "pr_inc_h", n=len(d["incidents"])))
    if d["incidents"]:
        irows = []
        for i in d["incidents"][:300]:
            st = dt.datetime.fromtimestamp(i["started"], cfg.TZ)
            en = dt.datetime.fromtimestamp(i["ended"], cfg.TZ).strftime("%d %b %H:%M") if i["ended"] else t(lang, "ongoing")
            irows.append([st.strftime("%d %b %H:%M"), en, i["site"], fmt_duration(i["seconds"], lang), i["reason"][:70]])
        _table(pdf, [t(lang, "started"), t(lang, "inc_ended"), t(lang, "col_site"), t(lang, "duration"), t(lang, "inc_cause")],
               irows, (24, 24, 44, 22, 66))
        if len(d["incidents"]) > 300:
            pdf.set_font("Helvetica", "I", 8)
            pdf.cell(0, 6, L(t(lang, "pr_inc_more", n=len(d["incidents"]) - 300)), new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(*rp.MUTED)
        pdf.multi_cell(180, 5, L(t(lang, "pr_inc_none")), new_x="LMARGIN", new_y="NEXT")

    # how it is measured
    rp._h2(pdf, t(lang, "pr_method_h"))
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(*rp.MUTED)
    pdf.multi_cell(180, 4.6, L(t(lang, "pr_method", sla=pct(SLA, lang), checks=f"{tot['checks']:,}".replace(",", "."))),
                   new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def _num(s):
    try:
        return float(s.rstrip("%").replace(",", "."))
    except ValueError:
        return 100.0


def _table(pdf, head, rows, widths, bad_col=None, bad=None):
    def header():
        pdf.set_fill_color(*rp.SUNKEN)
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_text_color(*rp.MUTED)
        y = pdf.get_y()
        pdf.rect(15, y, sum(widths), 7, style="F")
        x = 15
        for h, w in zip(head, widths):
            pdf.set_xy(x + 2, y + 1.2)
            pdf.cell(w - 4, 4.6, L(h))
            x += w
        pdf.set_y(y + 7)

    header()
    for n, r in enumerate(rows):
        if pdf.get_y() + 8 > pdf.h - 20:
            pdf.add_page()
            header()
        y = pdf.get_y()
        if n % 2:
            pdf.set_fill_color(248, 250, 249)
            pdf.rect(15, y, sum(widths), 7, style="F")
        x = 15
        for c, (val, w) in enumerate(zip(r, widths)):
            pdf.set_xy(x + 2, y + 1.2)
            pdf.set_font("Helvetica", "B" if c == 0 else "", 8.3)
            pdf.set_text_color(*(rp.DOWN if (bad_col == c and bad and bad(val)) else rp.INK))
            txt = L(val)
            if pdf.get_string_width(txt) > w - 4:
                while pdf.get_string_width(txt + "...") > w - 4 and len(txt) > 1:
                    txt = txt[:-1]
                txt += "..."
            pdf.cell(w - 4, 4.6, txt)
            x += w
        pdf.set_draw_color(*rp.LINE)
        pdf.line(15, y + 7, 15 + sum(widths), y + 7)
        pdf.set_y(y + 7)


def custom_key(start, end):
    return f"{start.isoformat()}_{(end - dt.timedelta(days=1)).isoformat()}"


def parse_custom(key):
    """(start, exclusive end) from 'YYYY-MM-DD_YYYY-MM-DD', or None."""
    try:
        a, b = key.split("_")
        start, last = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    except (ValueError, AttributeError):
        return None
    return (start, last + dt.timedelta(days=1)) if start <= last else None


def filename(kind, start, sites=None, end=None):
    base = f"dipantau-{kind}-{custom_key(start, end) if kind == 'custom' else key_of(kind, start)}"
    if sites and len(sites) == 1:
        slug = "".join(ch if ch.isalnum() else "-" for ch in sites[0]["name"].lower()).strip("-")[:40] or f"site-{sites[0]['id']}"
        base += "-" + slug
    elif sites:
        base += f"-{len(sites)}-websites"
    return base


def menu(lang, now_day=None):
    """For each kind: the latest completed period (offered for download) and the one still running."""
    out = []
    for k in KINDS:
        cur = period_start(k, now_day or today())
        last = period_start(k, cur - dt.timedelta(days=1))
        short = compact_range(last, period_end(k, last) - dt.timedelta(days=1), lang) if k == "weekly" else label(k, last, lang)
        out.append({"kind": k, "key": key_of(k, last), "label": short, "range": "",
                    "end": cur.isoformat(),  # a website watched before this date has data for the period
                    "cur": label(k, cur, lang), "unlock": fmt_day(period_end(k, cur), lang)})
    return out


__all__ = ["KINDS", "periods", "is_available", "parse_key", "label", "range_text", "to_pdf", "to_csv", "loop",
           "rollup", "first_day_for", "unlock_day", "key_of", "period_end", "period_start", "fmt_day"]
