"""Downloadable incident reports: a branded PDF and CSV exports.

The PDF uses fpdf2's built-in Helvetica/Courier, so text is mapped to Latin-1 (Indonesian and English fit;
rarer characters become '?').
"""

import csv
import datetime as dt
import io

from fpdf import FPDF

from . import settings as cfg
from .i18n import t

NIGHT = (14, 23, 38)
NIGHT_RAISED = (28, 42, 64)
PULSE = (61, 214, 140)
PULSE_STRONG = (13, 122, 79)
PULSE_SOFT = (220, 246, 233)
INK = (14, 23, 38)
MUTED = (74, 85, 104)
LINE = (220, 227, 223)
SUNKEN = (234, 240, 236)
DOWN = (180, 35, 24)
DOWN_SOFT = (253, 231, 228)
WARN = (138, 75, 0)
INFO = (31, 85, 200)

_MAP = str.maketrans({"–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "…": "...",
                      "•": "·", "→": "->", "×": "x", "≥": ">=", "≤": "<=", "\u00a0": " "})


def L(s):
    """Text safe for the core PDF fonts."""
    return str(s if s is not None else "").translate(_MAP).encode("latin-1", "replace").decode("latin-1")


def event_text(e, lang):
    k, ch = e["kind"], (t(lang, "esc_ch_" + e["channel"]) if e.get("channel") else "")
    if k == "down":
        return f"{t(lang, 'tl_down')}: {e.get('detail') or ''}"
    if k == "flap":
        return f"{t(lang, 'tl_flap')}: {e.get('detail') or ''}"
    if k == "check":
        ms = f" · {e['ms']} ms" if e.get("ms") else ""
        return f"{t(lang, 'tl_check')}: {e.get('detail') or ''}{ms}"
    if k == "alert":
        base = t(lang, "tl_alert_up" if e.get("detail") == "up" else "tl_alert", ch=ch)
        if e.get("ok") or e.get("failed"):
            base += f" ({t(lang, 'inc_delivered', n=e.get('ok') or 0)}"
            base += f", {t(lang, 'inc_failed', n=e['failed'])})" if e.get("failed") else ")"
        else:
            base += f" ({t(lang, 'inc_no_contact')})"
        return base
    if k == "reminder":
        return t(lang, "tl_reminder", ch=ch)
    if k == "ack":
        return t(lang, "tl_ack", who=e.get("detail") or "")
    if k == "note":
        return t(lang, "tl_note", who=e.get("detail") or "")
    if k == "up":
        return t(lang, "tl_up")
    return k


# ------------------------------------------------------------------ CSV
def incident_csv(v, events, lang):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow([t(lang, "rep_c_time"), t(lang, "rep_c_after_min"), t(lang, "rep_c_event"), t(lang, "inc_channel"),
                t(lang, "rep_c_detail"), t(lang, "rep_c_http"), t(lang, "rep_c_ms"), t(lang, "rep_c_ok"), t(lang, "rep_c_failed")])
    for e in events:
        w.writerow([
            dt.datetime.fromtimestamp(e["ts"], cfg.TZ).strftime("%Y-%m-%d %H:%M:%S"),
            round((e["ts"] - v["started_ts"]) / 60, 1),
            e["kind"], e.get("channel") or "", e.get("detail") or "", e.get("code") or "",
            e.get("ms") or "", e.get("ok") or "", e.get("failed") or "",
        ])
    return out.getvalue()


def incidents_csv(rows, lang):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["id", t(lang, "col_site"), "URL", t(lang, "col_status"), t(lang, "started"), t(lang, "inc_ended"),
                t(lang, "rep_c_minutes"), t(lang, "inc_cause"), t(lang, "rep_c_detail"), t(lang, "inc_alerted"),
                t(lang, "inc_acked_short")])
    for r in rows:
        w.writerow([r["id"], r["site"], r["url"], "ongoing" if r["ongoing"] else "resolved", r["started"],
                    r.get("ended") or "", round(r["seconds"] / 60, 1), r["cause"], r["reason"] or "",
                    "+".join(r["sent"]), "yes" if r["acked"] else ""])
    return out.getvalue()


# ------------------------------------------------------------------ PDF
class _PDF(FPDF):
    footer_text = ""

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*LINE)
        self.line(15, self.get_y(), 195, self.get_y())
        self.set_y(-11)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*MUTED)
        self.cell(150, 5, L(self.footer_text))
        self.cell(30, 5, f"{self.page_no()} / {{nb}}", align="R")


def _pulse(pdf, x, y, w, h, color=PULSE, width=0.6):
    """The diPantau heartbeat line, repeated across w."""
    beat = [(0, .5), (.18, .5), (.22, .44), (.26, .5), (.32, .5), (.35, .6), (.40, -.05), (.45, 1.0), (.49, .48),
            (.53, .5), (.62, .5), (.67, .38), (.72, .5), (1, .5)]
    seg = 46.0
    pdf.set_draw_color(*color)
    pdf.set_line_width(width)
    pts, ox = [], 0.0
    while ox < w:
        for px, py in beat:
            xx = ox + px * seg
            if xx > w:
                break
            pts.append((x + xx, y + py * h))
        ox += seg
    pdf.polyline(pts)
    pdf.set_line_width(0.2)


def _mark(pdf, x, y, s):
    pdf.set_fill_color(*NIGHT_RAISED)
    pdf.rect(x, y, s, s, style="F", round_corners=True, corner_radius=s * .25)
    pts = [(6, 15), (10, 15), (12, 10), (16, 19), (18, 15), (22, 15)]
    pdf.set_draw_color(*PULSE)
    pdf.set_line_width(s / 28 * 2)
    pdf.polyline([(x + px * s / 28, y + py * s / 28) for px, py in pts])
    pdf.set_line_width(0.2)


def _h2(pdf, text):
    if pdf.get_y() + 30 > pdf.h - 20:  # don't strand a heading at the bottom of a page
        pdf.add_page()
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12.5)
    pdf.set_text_color(*INK)
    pdf.cell(0, 7, L(text), new_x="LMARGIN", new_y="NEXT")
    y = pdf.get_y()
    pdf.set_fill_color(*PULSE)
    pdf.rect(15, y, 10, 0.9, style="F")
    pdf.ln(3)


def _kv(pdf, rows, mono=()):
    for i, (k, val) in enumerate(rows):
        y0 = pdf.get_y()
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*MUTED)
        pdf.set_xy(15, y0 + 1.5)
        pdf.cell(55, 5, L(k))
        pdf.set_xy(72, y0 + 1.5)
        pdf.set_text_color(*INK)
        pdf.set_font("Courier" if k in mono else "Helvetica", "", 8.8 if k in mono else 9.5)
        pdf.multi_cell(123, 5, L(val), new_x="LMARGIN", new_y="NEXT")
        y1 = max(pdf.get_y(), y0 + 8) + 1.5
        pdf.set_draw_color(*LINE)
        if i < len(rows) - 1:
            pdf.line(15, y1, 195, y1)
        pdf.set_y(y1)


def _pill(pdf, x, y, text, fg, bg):
    pdf.set_font("Helvetica", "B", 8)
    w = pdf.get_string_width(L(text)) + 8
    pdf.set_fill_color(*bg)
    pdf.rect(x, y, w, 6, style="F", round_corners=True, corner_radius=3)
    pdf.set_text_color(*fg)
    pdf.set_xy(x, y)
    pdf.cell(w, 6, L(text), align="C")
    return w


def incident_pdf(v, events, channels, lang, location, user, company):
    pdf = _PDF(format="A4", unit="mm")
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(15, 15, 15)
    pdf.set_title(L(f"{t(lang, 'rep_title')} #{v['id']} - {v['site']}"))
    pdf.set_author("diPantau.com")
    pdf.set_creator("diPantau.com")
    now = dt.datetime.now(cfg.TZ)
    pdf.footer_text = t(lang, "rep_footer", time=now.strftime("%d %b %Y %H:%M") + " WIB",
                        who=user["name"] or user["email"], company=company.get("legal_name") or "PT Krona Digital Jaya Inti")
    pdf.add_page()

    # header band
    pdf.set_fill_color(*NIGHT)
    pdf.rect(0, 0, 210, 44, style="F")
    pdf.set_draw_color(*PULSE)
    _pulse(pdf, 0, 28, 210, 14, color=(38, 110, 82), width=0.5)
    _mark(pdf, 15, 12, 10)
    pdf.set_xy(28, 12.5)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*PULSE)
    pdf.cell(pdf.get_string_width("di"), 9, "di")
    pdf.set_text_color(255, 255, 255)
    pdf.cell(40, 9, "Pantau")
    pdf.set_xy(120, 11)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*PULSE)
    pdf.cell(75, 5, L(t(lang, "rep_title").upper()), align="R")
    pdf.set_xy(120, 16.5)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(75, 7, f"#{v['id']}", align="R")

    # title
    pdf.set_xy(15, 52)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*INK)
    pdf.multi_cell(140, 9, L(v["site"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Courier", "", 9)
    pdf.set_text_color(*PULSE_STRONG)
    pdf.cell(0, 5, L(v["url"]), new_x="LMARGIN", new_y="NEXT", link=v["url"])
    ongoing = v["ongoing"]
    _pill(pdf, 195 - 30, 54, t(lang, "ongoing" if ongoing else "resolved").upper(),
          DOWN if ongoing else PULSE_STRONG, DOWN_SOFT if ongoing else PULSE_SOFT)
    pdf.set_y(pdf.get_y() + 5)

    # stat boxes
    stats = [(t(lang, "started"), v["started_full"]), (t(lang, "inc_ended"), v["ended_full"] or t(lang, "ongoing")),
             (t(lang, "duration"), v["duration"]), (t(lang, "inc_failed_checks"), f"{v['checks_failed']} / {v['checks_total']}")]
    y = pdf.get_y()
    bw = (180 - 3 * 4) / 4
    for i, (k, val) in enumerate(stats):
        x = 15 + i * (bw + 4)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(*LINE)
        pdf.rect(x, y, bw, 21, style="DF", round_corners=True, corner_radius=2.5)
        pdf.set_xy(x + 4, y + 3)
        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(*MUTED)
        pdf.cell(bw - 8, 4, L(k))
        pdf.set_xy(x + 4, y + 9)
        big = i in (2, 3)
        pdf.set_font("Helvetica", "B", 14 if big else 9.5)
        pdf.set_text_color(*(DOWN if (i == 2 and ongoing) else INK))
        pdf.multi_cell(bw - 8, 6 if big else 4.6, L(val))
    pdf.set_y(y + 25)

    # cause
    _h2(pdf, t(lang, "inc_cause_h"))
    codes = ", ".join(f"{(k if k.isdigit() else t(lang, 'cause_' + k))} x {n}" for k, n in v["codes"]) or "-"
    rows = [(t(lang, "inc_cause"), t(lang, "cause_" + v["cause"])), (t(lang, "inc_first_err"), v["first_error"] or "-")]
    if v["last_error"] != v["first_error"]:
        rows.append((t(lang, "inc_last_err"), v["last_error"] or "-"))
    rows += [(t(lang, "inc_codes"), codes), (t(lang, "inc_where"), location),
             (t(lang, "inc_every", n=v["every"]).capitalize(), "")]
    rows = [r for r in rows if r[1] != ""]
    _kv(pdf, rows, mono=(t(lang, "inc_first_err"), t(lang, "inc_last_err")))
    # advice
    pdf.ln(2)
    pdf.set_fill_color(*PULSE_SOFT)
    y = pdf.get_y()
    pdf.set_font("Helvetica", "", 9)
    txt = L(t(lang, "advice_" + v["cause"]))
    lines = len(pdf.multi_cell(168, 5, txt, dry_run=True, output="LINES"))
    h = lines * 5 + 7
    pdf.rect(15, y, 180, h, style="F", round_corners=True, corner_radius=2.5)
    pdf.set_fill_color(*PULSE)
    pdf.rect(15, y, 1.4, h, style="F")
    pdf.set_xy(21, y + 3.5)
    pdf.set_text_color(*INK)
    pdf.multi_cell(168, 5, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(y + h + 1)

    # impact
    _h2(pdf, t(lang, "inc_impact_h"))
    _kv(pdf, [(t(lang, "inc_month_down"), v["month_downtime"]), (t(lang, "inc_uptime30"), v["uptime30"]),
              (t(lang, "inc_resp_before"), f"{v['before_ms']} ms" if v["before_ms"] else "-"),
              (t(lang, "inc_resp_after"), f"{v['after_ms']} ms" if v["after_ms"] else ("-" if not ongoing else t(lang, "ongoing")))])

    # alerts
    _h2(pdf, t(lang, "inc_alerts_h"))
    if channels:
        _table(pdf, [t(lang, "inc_channel"), t(lang, "inc_first_alert"), t(lang, "inc_messages"), t(lang, "inc_delivery")],
               [[t(lang, "esc_ch_" + ch), (c["first"] or "-") + (f"  (+{c['after']})" if c["after"] else ""), str(c["sent"]),
                 (t(lang, "inc_delivered", n=c["ok"]) + (f", {t(lang, 'inc_failed', n=c['failed'])}" if c["failed"] else ""))
                 if (c["ok"] or c["failed"]) else t(lang, "inc_no_contact")] for ch, c in channels.items()],
               (30, 70, 25, 55))
    else:
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*MUTED)
        pdf.multi_cell(180, 5, L(t(lang, "inc_no_alerts")), new_x="LMARGIN", new_y="NEXT")

    # acknowledgement + notes
    if v["acked_at"] or v["note"]:
        _h2(pdf, t(lang, "inc_note_h"))
        if v["acked_at"]:
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(*INFO)
            pdf.multi_cell(180, 5, L(t(lang, "rep_acked", who=v["acked_by"], time=v["acked_at"])), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        if v["note"]:
            pdf.set_font("Helvetica", "", 9.5)
            pdf.set_text_color(*INK)
            pdf.multi_cell(180, 5, L(v["note"]), new_x="LMARGIN", new_y="NEXT")

    # timeline
    _h2(pdf, t(lang, "inc_timeline_h"))
    rows = []
    for e in events:
        rows.append([dt.datetime.fromtimestamp(e["ts"], cfg.TZ).strftime("%d %b %H:%M:%S"), "+" + e["after"], event_text(e, lang)])
    if rows:
        _table(pdf, [t(lang, "rep_c_time") + " (WIB)", "+", t(lang, "rep_c_event")], rows, (32, 18, 130), zebra=True,
               kinds=[e["kind"] for e in events])
    else:
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(0, 5, L(t(lang, "tl_empty")))
    return bytes(pdf.output())


def _table(pdf, head, rows, widths, zebra=False, kinds=None):
    colors = {"down": DOWN, "flap": DOWN, "up": PULSE_STRONG, "alert": WARN, "reminder": WARN, "ack": INFO, "note": INFO}

    def header():
        pdf.set_fill_color(*SUNKEN)
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_text_color(*MUTED)
        x = 15
        y = pdf.get_y()
        pdf.rect(15, y, sum(widths), 7, style="F")
        for h, w in zip(head, widths):
            pdf.set_xy(x + 2, y)
            pdf.cell(w - 4, 7, L(h).upper())
            x += w
        pdf.set_y(y + 7)

    if pdf.get_y() + 20 > pdf.h - 20:  # keep the header with at least one row
        pdf.add_page()
    header()
    for i, r in enumerate(rows):
        pdf.set_font("Helvetica", "", 8.5)
        heights = [len(pdf.multi_cell(w - 4, 4.4, L(c), dry_run=True, output="LINES")) * 4.4 for c, w in zip(r, widths)]
        h = max(heights) + 3
        if pdf.get_y() + h > pdf.h - 20:
            pdf.add_page()
            header()
        y = pdf.get_y()
        if zebra and i % 2:
            pdf.set_fill_color(248, 250, 249)
            pdf.rect(15, y, sum(widths), h, style="F")
        kind = kinds[i] if kinds else None
        if kind in colors:
            pdf.set_fill_color(*colors[kind])
            pdf.ellipse(15 + widths[0] + widths[1] - 3.5, y + 2.4, 1.8, 1.8, style="F")
        x = 15
        for j, (c, w) in enumerate(zip(r, widths)):
            pdf.set_xy(x + 2, y + 1.5)
            mono = j < 2 and zebra
            pdf.set_font("Courier" if mono else "Helvetica", "B" if (kind in ("down", "up") and j == 2) else "", 8 if mono else 8.5)
            pdf.set_text_color(*(MUTED if (kind == "check" or mono) else INK))
            pdf.multi_cell(w - 4, 4.4, L(c))
            x += w
        pdf.set_draw_color(*LINE)
        pdf.line(15, y + h, 15 + sum(widths), y + h)
        pdf.set_y(y + h)
