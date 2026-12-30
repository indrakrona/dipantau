"""Midtrans online payments (Snap, hosted payment page).

Flow
- The customer presses "Pay online" on an unpaid invoice. We create a Snap transaction for the invoice total
  minus the unique code (Midtrans matches payments itself) and send the customer to Midtrans's hosted page.
- Midtrans calls /billing/midtrans/notify. A notification only counts if its SHA-512 signature matches, and even
  then we ask Midtrans's Status API for the real state before marking anything paid.
- When the customer comes back (finish redirect) we also ask the Status API, so a slow notification never
  leaves a paid customer waiting.
- Every attempt is a row in midtrans_tx with its own order_id, so a retry with another method is a new order.

Keys are kept in the settings table (cfg_midtrans) and the server key is never sent to any page.
"""

import base64
import hashlib
import hmac
import json
import logging
import secrets
import time

from . import settings as cfg

log = logging.getLogger("midtrans")

METHODS = ["other_qris", "gopay", "credit_card"]  # QRIS, GoPay and cards for now
PAID_STATES = ("settlement",)                     # "capture" counts only with fraud_status accept
FAILED_STATES = ("deny", "cancel", "expire", "failure")
SCHEMA = """
CREATE TABLE IF NOT EXISTS midtrans_tx (
    order_id TEXT PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL,
    mode TEXT NOT NULL,
    gross INTEGER NOT NULL,
    redirect_url TEXT,
    status TEXT NOT NULL DEFAULT 'created',  -- created | pending | settlement | capture | deny | cancel | expire | failure | refund
    payment_type TEXT,
    detail TEXT,                             -- last status JSON from Midtrans (no card data is ever in it)
    created REAL NOT NULL,
    updated REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mt_invoice ON midtrans_tx(invoice_id, created);
"""


def ensure_schema(store):
    store.db.executescript(SCHEMA)
    store.db.commit()


# settings -------------------------------------------------------------------
def config(store):
    try:
        c = json.loads(store.get_setting("cfg_midtrans") or "{}")
    except ValueError:
        c = {}
    mode = "production" if c.get("mode") == "production" else "sandbox"
    server, client = c.get("server", ""), c.get("client", "")
    return {"mode": mode, "server": server, "client": client, "show": c.get("show", True) is not False,
            "has_server": bool(server), "server_hint": mask(server), "tested": c.get("tested"),
            "on": bool(server and client)}


def public(store):
    """Everything a page may see: never the server key."""
    return {k: v for k, v in config(store).items() if k != "server"}


def enabled(store):
    c = config(store)
    return c["on"] and c["show"]


def mask(key):
    if not key:
        return ""
    head = key.rsplit("-", 1)[0] + "-" if "-" in key else ""
    return f"{head}••••{key[-4:]}"


def save(store, mode=None, server=None, client=None, show=None, tested=None, clear=False):
    old = {} if clear else json.loads(store.get_setting("cfg_midtrans") or "{}")
    if mode in ("sandbox", "production"):
        if mode != old.get("mode"):
            old.pop("tested", None)
        old["mode"] = mode
    if server:
        old["server"] = server.strip()[:120]
        old.pop("tested", None)
    if client is not None and client.strip():
        old["client"] = client.strip()[:120]
    if show is not None:
        old["show"] = bool(show)
    if tested is not None:
        old["tested"] = tested
    store.set_setting("cfg_midtrans", json.dumps(old))


def key_mode_mismatch(mode, server):
    """Sandbox keys start with SB-; production keys don't."""
    return bool(server) and (server.startswith("SB-") != (mode == "sandbox"))


# API --------------------------------------------------------------------------
def _hosts(mode):
    test = __import__("os").getenv("MIDTRANS_TEST_BASE")  # local tests only: a fake Midtrans
    if test:
        return test, test
    if mode == "production":
        return "https://app.midtrans.com", "https://api.midtrans.com"
    return "https://app.sandbox.midtrans.com", "https://api.sandbox.midtrans.com"


def _headers(server):
    tok = base64.b64encode(f"{server}:".encode()).decode()
    return {"Authorization": f"Basic {tok}", "Accept": "application/json", "Content-Type": "application/json"}


def gross_for(inv):
    """Online payments skip the unique code: Midtrans matches payments itself."""
    return max(int(inv["total"]) - int(inv["unique_code"] or 0), 0)


async def test(session, store):
    """Check the keys: asking for an unknown order returns 404 inside a 200 when the server key is right."""
    c = config(store)
    if not c["has_server"]:
        return False, "no_key"
    _, api = _hosts(c["mode"])
    try:
        async with session.get(f"{api}/v2/dipantau-key-check-{secrets.token_hex(4)}/status", headers=_headers(c["server"]),
                               timeout=15) as r:
            body = await r.json(content_type=None)
    except Exception as e:  # network trouble
        log.warning("Midtrans key test failed: %s", e)
        return False, "network"
    code = str(body.get("status_code", r.status))
    if r.status == 401 or code == "401":
        return False, "bad_key"
    return code in ("404", "200", "201", "407"), code


async def create(session, store, inv, owner, plan_name, item_label):
    """New Snap transaction for an invoice. Returns the hosted page URL. Cancels an older pending attempt first."""
    c = config(store)
    old = latest(store, inv["id"])
    if old and old["status"] in ("created", "pending"):
        await cancel(session, store, old["order_id"])
    gross = gross_for(inv)
    order_id = f"{inv['number']}-{secrets.token_hex(3)}"[:50]
    app, _ = _hosts(c["mode"])
    body = {
        "transaction_details": {"order_id": order_id, "gross_amount": gross},
        "item_details": [{"id": inv["plan"], "price": gross, "quantity": 1, "name": item_label[:50]}],
        "customer_details": {"first_name": (owner["name"] or owner["email"])[:50], "email": owner["email"]},
        "enabled_payments": METHODS,
        "credit_card": {"secure": True},
        "callbacks": {"finish": f"{cfg.BASE_URL}/app/billing/invoices/{inv['id']}?mt={order_id}"},
        "expiry": {"unit": "hours", "duration": 24},
        "custom_field1": inv["number"],
    }
    async with session.post(f"{app}/snap/v1/transactions", headers=_headers(c["server"]), json=body, timeout=20) as r:
        data = await r.json(content_type=None)
    if r.status >= 300 or not data.get("redirect_url"):
        log.warning("Midtrans create failed for %s: %s %s", inv["number"], r.status, str(data)[:300])
        raise RuntimeError("midtrans_create")
    now = time.time()
    store.db.execute("INSERT INTO midtrans_tx (order_id, invoice_id, user_id, mode, gross, redirect_url, status, created, updated) "
                     "VALUES (?,?,?,?,?,?,?,?,?)", (order_id, inv["id"], inv["user_id"], c["mode"], gross, data["redirect_url"],
                                                    "created", now, now))
    store.db.commit()
    log.info("Midtrans order %s for %s (%s, Rp %s)", order_id, inv["number"], c["mode"], gross)
    return data["redirect_url"]


async def cancel(session, store, order_id):
    c = config(store)
    _, api = _hosts(c["mode"])
    try:
        async with session.post(f"{api}/v2/{order_id}/cancel", headers=_headers(c["server"]), timeout=15) as r:
            await r.read()
    except Exception as e:
        log.warning("Midtrans cancel %s failed: %s", order_id, e)
    _update(store, order_id, status="cancel")


async def fetch_status(session, store, order_id):
    c = config(store)
    _, api = _hosts(c["mode"])
    async with session.get(f"{api}/v2/{order_id}/status", headers=_headers(c["server"]), timeout=15) as r:
        return await r.json(content_type=None)


def signature_ok(store, p):
    server = config(store)["server"]
    if not server:
        return False
    raw = f"{p.get('order_id', '')}{p.get('status_code', '')}{p.get('gross_amount', '')}{server}"
    return hmac.compare_digest(hashlib.sha512(raw.encode()).hexdigest(), str(p.get("signature_key", "")))


# local records ----------------------------------------------------------------
def tx(store, order_id):
    r = store.db.execute("SELECT * FROM midtrans_tx WHERE order_id=?", (order_id,)).fetchone()
    return dict(r) if r else None


def latest(store, invoice_id):
    r = store.db.execute("SELECT * FROM midtrans_tx WHERE invoice_id=? ORDER BY created DESC LIMIT 1", (invoice_id,)).fetchone()
    return dict(r) if r else None


def _update(store, order_id, **f):
    f["updated"] = time.time()
    cols = ", ".join(f"{k}=?" for k in f)
    store.db.execute(f"UPDATE midtrans_tx SET {cols} WHERE order_id=?", (*f.values(), order_id))
    store.db.commit()


def is_paid(st):
    s = st.get("transaction_status")
    return s in PAID_STATES or (s == "capture" and st.get("fraud_status", "accept") == "accept")


async def sync(session, store, order_id, on_paid):
    """Ask Midtrans for the real state of an order and act on it. Safe to call any number of times.
    on_paid(invoice, order_row, status_json) marks the invoice paid; it is called at most once per invoice."""
    row = tx(store, order_id)
    if not row:
        return None
    st = await fetch_status(session, store, order_id)
    code = str(st.get("status_code", ""))
    if code == "404":  # created but the customer never chose a method yet
        return row
    if st.get("order_id") != order_id:
        log.warning("Midtrans status for %s came back for another order", order_id)
        return row
    status = st.get("transaction_status") or row["status"]
    keep = {k: st.get(k) for k in ("transaction_status", "payment_type", "transaction_time", "settlement_time",
                                   "expiry_time", "fraud_status", "gross_amount", "issuer", "acquirer", "transaction_id")}
    _update(store, order_id, status=status, payment_type=st.get("payment_type"), detail=json.dumps(keep))
    row = tx(store, order_id)
    if is_paid(st):
        inv = store.invoice(row["invoice_id"])
        try:
            amount_ok = int(float(st.get("gross_amount", 0))) == int(row["gross"])
        except (TypeError, ValueError):
            amount_ok = False
        if not amount_ok:
            log.error("Midtrans %s paid amount %s does not match Rp %s: not applied", order_id, st.get("gross_amount"), row["gross"])
        elif inv and inv["status"] in ("open", "review", "rejected"):
            on_paid(inv, row, st)
        elif inv and inv["status"] == "void":
            log.error("Midtrans %s paid for voided invoice %s: refund or reopen by hand", order_id, inv["number"])
    return row


METHOD_NAMES = {"qris": "QRIS", "other_qris": "QRIS", "gopay": "GoPay", "credit_card": "Card", "shopeepay": "ShopeePay"}


def method_name(t):
    return METHOD_NAMES.get(t or "", (t or "").replace("_", " ").title())
