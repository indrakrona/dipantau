"""Alert escalation: how long a site must be down before each channel is alerted.

Default ladder (seconds of downtime, counted from the first failed check):
  dashboard at once · Telegram 60 · e-mail 180 · WhatsApp 300 · AI phone call 600 (coming soon)
Business and Managed may set their own minutes, mark sites critical (every channel at once) and get
"still down" reminders; Managed also routes channels per person. Admins tune the defaults.
While a site is down it is re-checked every `recheck` seconds so the steps fire on time, on every plan.
"""

import json

CHANNELS = ("telegram", "email", "whatsapp")
STEPS = CHANNELS + ("call",)
DEFAULTS = {"telegram": 60, "email": 180, "whatsapp": 300, "call": 600, "reminder": 1800, "recheck": 30, "flap": 300}
LIMITS = {"telegram": (0, 3600), "email": (0, 3600), "whatsapp": (0, 3600), "call": (60, 7200),
          "reminder": (0, 86400), "recheck": (15, 300), "flap": (0, 3600)}
REMINDER_CHOICES = (0, 900, 1800, 3600, 7200)


def _clean(raw):
    out = {}
    for k, (lo, hi) in LIMITS.items():
        v = raw.get(k) if isinstance(raw, dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
            out[k] = int(v)
    return out


def defaults(store):
    """Platform ladder: built-in defaults with the admin's overrides."""
    try:
        saved = json.loads(store.get_setting("cfg_escalation") or "{}")
    except ValueError:
        saved = {}
    return DEFAULTS | _clean(saved)


def user_prefs(user):
    try:
        return _clean(json.loads(user["alert_prefs"] or "{}")) if user and user["alert_prefs"] else {}
    except (ValueError, KeyError, IndexError):
        return {}


def ladder(store, user, lim, site=None):
    """Effective thresholds for one account (and site): {telegram, email, whatsapp, call, reminder, ...} seconds.
    reminder 0 = no reminders; call None = not on this plan."""
    d = defaults(store)
    lad = dict(d)
    if lim.get("custom_ladder"):
        prefs = user_prefs(user)
        for k in CHANNELS + ("reminder",):
            if k in prefs:
                lad[k] = prefs[k]
    else:
        lad["reminder"] = 0
    if not lim.get("reminders"):
        lad["reminder"] = 0
    if site is not None and lim.get("critical") and site["critical"]:
        for ch in CHANNELS:
            lad[ch] = 0
    lad["call"] = d["call"] if lim.get("call") == "included" else None
    return lad


def sent_of(incident):
    return {c for c in (incident["sent"] or "").split(",") if c}


def due(lad, elapsed, sent):
    """Channels whose step has been reached and that were not alerted yet, in ladder order."""
    return [ch for ch in sorted(CHANNELS, key=lambda c: lad[c]) if lad[ch] <= elapsed and ch not in sent]


def view(lad, lang_t):
    """Rows for showing a ladder: (step key, minutes or None)."""
    return [(k, None if lad.get(k) is None else round(lad[k] / 60, 1)) for k in STEPS]
