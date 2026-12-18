"""Meta Pixel + Conversions API: conversion events for ads.

Events (only for people who accepted marketing cookies when they signed up):
  CompleteRegistration  account created                       (browser + server)
  StartTrial            trial of Basic or Business started     (browser + server)
  SiteActivated         first website answered a check (custom)(server; browser on the next dashboard visit)
  Subscribe             invoice paid, value in IDR             (server; browser on the next dashboard visit)

Each event has one event_id shared by the browser pixel and the Conversions API, so Meta counts it once.
The browser copy fires on the next dashboard page the person opens (the pixel is otherwise off in /app).
The server copy needs an access token (Admin -> Legal -> Tracking); without one only the browser copy is sent.
Personal data sent to Meta is hashed (e-mail, account id) as Meta requires; nothing is sent without consent.
"""

import asyncio
import hashlib
import json
import logging
import time
import urllib.request
import uuid

from . import legal
from . import settings as cfg

log = logging.getLogger("metapixel")

API = "https://graph.facebook.com/v21.0/{pixel}/events"
TOKEN_KEY, TEST_KEY, SEED_KEY = "meta_capi_token", "meta_capi_test_code", "meta_pixel_seeded"
SEED_PIXEL = "1666938045114049"  # diPantau.com dataset in the Dipantau business (public id, shown in page source anyway)
CUSTOM = {"SiteActivated"}


def pixel_id(store):
    return legal.get(store)["tracking"].get("meta_pixel") or ""


def seed(store):
    """Once: switch the diPantau pixel on if no pixel is set yet. A new cookie category asks everyone again."""
    if store.get_setting(SEED_KEY):
        return
    store.set_setting(SEED_KEY, "1")
    lg = legal.get(store)
    if lg["tracking"].get("meta_pixel"):
        return
    lg = json.loads(json.dumps(lg))
    lg["tracking"]["meta_pixel"] = SEED_PIXEL
    lg["banner"]["version"] = int(lg["banner"].get("version") or 1) + 1
    lg["cookies"]["updated"] = time.time()
    legal.save(store, lg)
    log.info("Meta Pixel %s switched on", SEED_PIXEL)


def _sha(v):
    return hashlib.sha256(str(v).strip().lower().encode()).hexdigest()


def capture(store, user_id, request):
    """At sign-up: remember marketing consent and the browser ids Meta matches on."""
    c = legal.consent_value(request)
    if not (c and c["marketing"] and pixel_id(store)):
        return False
    fbc = request.cookies.get("_fbc") or ""
    store.set_px_user(user_id, consent=1, fbp=request.cookies.get("_fbp") or "", fbc=fbc,
                      ip=request.headers.get("X-Forwarded-For", request.remote or "").split(",")[0].strip(),
                      ua=request.headers.get("User-Agent", "")[:400])
    return True


def track(store, user_id, name, value=None, url=None):
    """Record one conversion event (if the person consented). The server copy goes out on the next flush."""
    u = store.px_user(user_id)
    if not u or not u["px_consent"] or not pixel_id(store):
        return None
    eid = f"{name}-{user_id}-{uuid.uuid4().hex[:12]}"
    store.add_px_event(user_id, name, eid, value, url or cfg.BASE_URL + "/app")
    try:
        asyncio.get_running_loop().create_task(flush(store))
    except RuntimeError:
        pass  # no event loop here (e.g. a script): the next Lifecycle run sends it
    return eid


def browser_events(store, user_id):
    """Events to fire in the browser on this page view (each fires once)."""
    rows = store.take_px_browser(user_id)
    out = []
    for r in rows:
        params = {"currency": "IDR", "value": r["value"]} if r["value"] is not None else {}
        out.append({"name": r["name"], "id": r["event_id"], "custom": r["name"] in CUSTOM, "params": params})
    return out


def _payload(store, rows):
    data = []
    for r in rows:
        u = store.px_user(r["user_id"])
        if not u:
            continue
        ud = {"em": [_sha(u["email"])], "external_id": [_sha(u["id"])]}
        if u["px_ip"]:
            ud["client_ip_address"] = u["px_ip"]
        if u["px_ua"]:
            ud["client_user_agent"] = u["px_ua"]
        if u["px_fbp"]:
            ud["fbp"] = u["px_fbp"]
        if u["px_fbc"]:
            ud["fbc"] = u["px_fbc"]
        ev = {"event_name": r["name"], "event_time": int(r["created"]), "event_id": r["event_id"],
              "action_source": "website", "event_source_url": r["url"] or cfg.BASE_URL, "user_data": ud}
        if r["value"] is not None:
            ev["custom_data"] = {"currency": "IDR", "value": r["value"]}
        data.append(ev)
    return data


def _post(pixel, token, body):
    req = urllib.request.Request(API.format(pixel=pixel) + "?access_token=" + token,
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode() or "{}")


async def flush(store):
    """Send events not yet sent to the Conversions API (needs the access token). Returns how many were sent."""
    token, pixel = store.get_setting(TOKEN_KEY), pixel_id(store)
    if not token or not pixel:
        return 0
    rows = store.px_server_queue(limit=100)
    if not rows:
        return 0
    body = {"data": _payload(store, rows)}
    test = store.get_setting(TEST_KEY)
    if test:
        body["test_event_code"] = test
    try:
        res = await asyncio.to_thread(_post, pixel, token, body)
        store.mark_px_server([r["id"] for r in rows], ok=True)
        log.info("Conversions API: %s event(s) received", res.get("events_received"))
        return len(rows)
    except Exception as e:
        log.error("Conversions API send failed: %s", e)
        store.mark_px_server([r["id"] for r in rows], ok=False, error=str(e)[:300])
        return 0


def check_activations(store):
    """SiteActivated for consenting accounts whose first website has answered a check."""
    n = 0
    for uid in store.px_activation_candidates():
        if track(store, uid, "SiteActivated"):
            n += 1
    return n
