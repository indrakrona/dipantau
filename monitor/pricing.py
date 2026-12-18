"""Discounts on top of list prices: a plan-wide sale set by the admin, and promo codes.

Only one discount applies to an invoice: the larger of the plan sale and the account's promo code.
A promo code is attached to an account once (at sign-up or on the billing page) and then applies to the next
`duration` invoices (0 = every invoice) for the plans and cycles it allows. Upgrade credit is separate.
"""

import json
import time

from . import billing as bl

SALE_KEY = "cfg_sale"


def rp(n):
    return bl.rupiah(n)


# ---------------------------------------------------------------- plan sale
def sales(store):
    try:
        data = json.loads(store.get_setting(SALE_KEY) or "{}")
    except ValueError:
        data = {}
    out = {}
    for plan in bl.PAID:
        s = data.get(plan) or {}
        pct = int(s.get("pct") or 0)
        out[plan] = {"pct": max(0, min(pct, 90)), "ends": s.get("ends"), "label": (s.get("label") or "")[:60]}
    return out


def save_sales(store, data):
    store.set_setting(SALE_KEY, json.dumps(data))


def sale(store, plan, now=None):
    """The active sale for a plan: {pct, ends, label} or None."""
    now = now or time.time()
    s = sales(store).get(plan)
    if not s or not s["pct"] or (s["ends"] and now > s["ends"]):
        return None
    return s


def sale_price(store, plan, cycle, now=None):
    """(list price, price after an active sale, sale) for display."""
    full = bl.price(plan, cycle)
    s = sale(store, plan, now)
    return full, (full - full * s["pct"] // 100) if s else full, s


# ---------------------------------------------------------------- promo codes
def promo_off(promo, amount):
    if promo["kind"] == "percent":
        return amount * max(0, min(promo["value"], 100)) // 100
    return min(max(promo["value"], 0), amount)


def promo_label(promo, lang):
    v = f"{promo['value']}%" if promo["kind"] == "percent" else rp(promo["value"])
    return f"{promo['code']} ({v})"


def check(store, code, plan=None, cycle=None, user_id=None, now=None):
    """(promo row, None) if the code can be used, else (None, i18n error key)."""
    now = now or time.time()
    p = store.promo_by_code(code)
    if not p or not p["active"]:
        return None, "promo_err_unknown"
    if p["starts"] and now < p["starts"]:
        return None, "promo_err_not_yet"
    if p["ends"] and now > p["ends"]:
        return None, "promo_err_expired"
    if p["max_uses"] and p["uses"] >= p["max_uses"] and not (user_id and store.has_redeemed(p["id"], user_id)):
        return None, "promo_err_used_up"
    if user_id and store.has_redeemed(p["id"], user_id):
        return None, "promo_err_already"
    if plan and p["plans"] and plan not in p["plans"].split(","):
        return None, "promo_err_plan"
    if cycle and p["cycles"] and cycle not in p["cycles"].split(","):
        return None, "promo_err_cycle"
    return p, None


def attach(store, user_id, promo):
    """Link a promo to the account and count the use."""
    store.redeem_promo(promo["id"], user_id)
    store.update_subscription(user_id, promo_code=promo["code"], promo_left=promo["duration"] or -1)


def _account_promo(store, sub, plan, cycle, now):
    if not sub or not sub["promo_code"] or sub["promo_left"] == 0:
        return None
    p = store.promo_by_code(sub["promo_code"])
    if not p or not p["active"] or (p["ends"] and now > p["ends"]):
        return None
    if (p["plans"] and plan not in p["plans"].split(",")) or (p["cycles"] and cycle not in p["cycles"].split(",")):
        return None
    return p


def best(store, sub, plan, cycle, amount, lang="id", now=None):
    """(amount off, label, promo code or None) for one invoice: the larger of the plan sale and the account promo."""
    now = now or time.time()
    options = [(0, None, None)]
    s = sale(store, plan, now)
    if s and amount:
        options.append((amount * s["pct"] // 100, s["label"] or f"{s['pct']}%", None))
    p = _account_promo(store, sub, plan, cycle, now)
    if p and amount:
        options.append((promo_off(p, amount), promo_label(p, lang), p["code"]))
    return max(options, key=lambda o: o[0])


def for_new_invoice(store, user_id, plan, cycle, amount, lang="id", now=None):
    """Discount for an invoice about to be created; uses up one invoice of the account's promo."""
    sub = store.subscription(user_id)
    off, label, code = best(store, sub, plan, cycle, amount, lang, now)
    if code and sub["promo_left"] > 0:
        store.update_subscription(user_id, promo_left=sub["promo_left"] - 1)
    return off, label, code
