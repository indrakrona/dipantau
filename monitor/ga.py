"""Google Analytics 4 conversion events, sent from the browser (no server secret needed).

Events (only for people who accepted analytics cookies; GA4 must be set in Admin -> Legal -> Tracking):
  sign_up          account created
  start_trial      trial of Basic or Business started   (value = monthly price, IDR)
  site_activated   first website answered a check
  purchase         invoice paid                          (value net of VAT and unique code, IDR; transaction_id = invoice number)

The server queues each event; it fires on the next dashboard page the person opens with analytics consent.
GA4 is otherwise off in the dashboard. Nothing personal is sent: no e-mail, name or account id.
"""

import json
import logging
import time

from . import legal

log = logging.getLogger(__name__)

# Google Ads "Sign-up" conversion (account 493-292-2666), fired in the browser with marketing consent
SEED_GOOGLE_ADS = "AW-18643221266/r-IYCOW90dQdEJL247lF"
GADS_SEED_KEY = "google_ads_seeded"

MAX_AGE = 30 * 86400


def measurement_id(store):
    return legal.get(store)["tracking"].get("ga4") or ""


def capture(store, user_id, request):
    """At sign-up: remember analytics consent."""
    c = legal.consent_value(request)
    if not (c and c["analytics"] and measurement_id(store)):
        return False
    store.db.execute("UPDATE users SET ga_consent=1 WHERE id=?", (user_id,))
    store.db.commit()
    return True


def track(store, user_id, name, **params):
    row = store._one("SELECT ga_consent FROM users WHERE id=?", (user_id,))
    if not row or not row[0] or not measurement_id(store):
        return False
    store.db.execute("INSERT INTO ga_events (user_id, name, params, created) VALUES (?,?,?,?)",
                     (user_id, name, json.dumps(params), time.time()))
    store.db.commit()
    return True


def browser_events(store, user_id):
    """Events to fire on this page view (each fires once)."""
    rows = store._all("SELECT id, name, params FROM ga_events WHERE user_id=? AND sent IS NULL AND created>? ORDER BY id",
                      (user_id, time.time() - MAX_AGE))
    if not rows:
        return []
    with store.db:
        store.db.execute(f"UPDATE ga_events SET sent=? WHERE id IN ({','.join('?' * len(rows))})",
                         (time.time(), *[r["id"] for r in rows]))
    return [{"name": r["name"], "params": json.loads(r["params"] or "{}")} for r in rows]


def check_activations(store):
    n = 0
    for (uid,) in store._all(
            "SELECT u.id FROM users u WHERE u.ga_consent=1 AND u.disabled=0 "
            "AND NOT EXISTS (SELECT 1 FROM ga_events e WHERE e.user_id=u.id AND e.name='site_activated') "
            "AND EXISTS (SELECT 1 FROM sites s JOIN checks c ON c.site_id=s.id WHERE s.user_id=u.id AND c.ok=1)"):
        if track(store, uid, "site_activated"):
            n += 1
    return n


def seed_google_ads(store):
    """Once: switch the Google Ads sign-up conversion on if none is set. A new marketing vendor asks everyone again."""
    if store.get_setting(GADS_SEED_KEY):
        return
    store.set_setting(GADS_SEED_KEY, "1")
    lg = legal.get(store)
    if lg["tracking"].get("google_ads"):
        return
    lg = json.loads(json.dumps(lg))
    lg["tracking"]["google_ads"] = SEED_GOOGLE_ADS
    lg["banner"]["version"] = int(lg["banner"].get("version") or 1) + 1
    lg["cookies"]["updated"] = time.time()
    legal.save(store, lg)
    log.info("Google Ads conversion %s switched on", SEED_GOOGLE_ADS)
