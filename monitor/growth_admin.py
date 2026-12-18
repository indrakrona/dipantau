"""Admin pages for growth: the referral programme and the onboarding e-mail series."""

import time

from aiohttp import web

from . import billing as bl
from . import lifecycle as lc
from . import referral as rf
from .i18n import t


def routes(c):
    store = c.store

    def need_admin(request):
        if not request["user"]["is_admin"]:
            raise web.HTTPNotFound()
        return request["user"]

    # referrals -----------------------------------------------------------------
    async def referrals(request):
        admin = need_admin(request)
        lang = admin["lang"]
        st = store.referral_stats()
        sh = store.share_stats()
        recent = [{**dict(r), "when": c.fmt_date(r["created"], lang),
                   "status": "paid" if r["paid_at"] else "active" if r["activated_at"] else "joined"}
                  for r in store.recent_referrals()]
        for r in recent:
            r["status_label"] = t(lang, "ref_st_" + r["status"])

        def pview(p):
            return {**dict(p), "when": c.fmt_date(p["created"], lang), "gross_fmt": bl.rupiah(p["gross"]),
                    "tax_fmt": bl.rupiah(p["tax"]), "net_fmt": bl.rupiah(p["net"]),
                    "decided": c.fmt_date(p["decided_at"], lang) if p["decided_at"] else ""}
        return c.render(request, "admin_referrals.html", page="admin_referrals", conf=rf.conf(store), st=st,
                        sh={k: (bl.rupiah(v) if k != "requested" else v) for k, v in sh.items()},
                        requests=[pview(p) for p in store.payouts("requested")],
                        history=[pview(p) for p in store.payouts() if p["status"] != "requested"][:50],
                        top=store.top_referrers(), recent=recent, rupiah=bl.rupiah,
                        partners=[{**dict(p), "joined_fmt": c.fmt_date(p["joined"], lang),
                                   "earned_fmt": bl.rupiah(p["earned"]),
                                   "outdated": p["terms_version"] < rf.terms_version(store)} for p in store.partners()],
                        terms_v=rf.terms_version(store),
                        notice=request.query.get("notice"))

    async def referrals_save(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)

        def num(key, lo, hi, kind=int):
            try:
                return max(lo, min(hi, kind(str(data.get(key, "0")).replace(",", ".").strip() or 0)))
            except ValueError:
                return rf.DEFAULTS[key]
        new = {"enabled": data.get("enabled") == "1", "share_pct": num("share_pct", 0, 50, float),
               "share_months": num("share_months", 0, 120), "hold_days": num("hold_days", 0, 120),
               "min_payout": num("min_payout", 10000, 100_000_000), "tax_pct": num("tax_pct", 0, 30, float)}
        rf.save_conf(store, new)
        store.log_admin(admin["id"], "referral_settings", None, ", ".join(f"{k}={v}" for k, v in new.items()))
        c.redirect("/app/admin/referrals", msg="adm_saved", ok="1")

    async def partner_status(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        uid = int(data.get("user_id", "0") or 0)
        if not store.partner(uid):
            raise web.HTTPNotFound()
        status = "suspended" if request.match_info["action"] == "suspend" else "active"
        store.set_partner_status(uid, status, (data.get("note") or "").strip()[:300] or None)
        u = store.user(uid)
        if u:
            store.add_notification(uid, None, "referral", t(u["lang"], "rj_nt_" + status))
        store.log_admin(admin["id"], "partner_" + status, uid, data.get("note") or "")
        c.redirect("/app/admin/referrals#partners", msg="adm_saved", ok="1")

    async def payout_decide(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        pid = int(data.get("id", "0") or 0)
        paid = request.match_info["action"] == "paid"
        ref = (data.get("reference") or "").strip()[:80]
        note = (data.get("note") or "").strip()[:300]
        if not paid and not note:
            c.redirect("/app/admin/referrals#payouts", notice=t(admin["lang"], "adm_payout_need_note"))
        p = store.decide_payout(pid, paid, admin["email"], reference=ref or None, note=note or None)
        if not p:
            raise web.HTTPNotFound()
        u = store.user(p["user_id"])
        if u:
            key = "ref_nt_payout_paid" if paid else "ref_nt_payout_rejected"
            store.add_notification(u["id"], None, "referral", t(u["lang"], key, amount=bl.rupiah(p["net"]), note=note))
        store.log_admin(admin["id"], "payout_" + ("paid" if paid else "rejected"), p["user_id"],
                        f"#{pid} {bl.rupiah(p['net'])} {ref or note}")
        c.redirect("/app/admin/referrals#payouts", msg="adm_saved", ok="1")

    # onboarding e-mails ----------------------------------------------------------
    async def emails(request):
        admin = need_admin(request)
        lang = admin["lang"]
        rows = lc.series_rows(store, lang)
        for r in rows:
            r["cond_label"] = t(lang, "lc_cond_" + r["cond"])
        optouts = store.db.execute("SELECT COUNT(*) FROM users WHERE email_optout=1").fetchone()[0]
        return c.render(request, "admin_emails.html", page="admin_emails", rows=rows, on=lc.enabled(store),
                        mail_ok=c.notifier.enabled("email"),
                        since=c.fmt_date(lc.started(store), lang) if lc.enabled_before(store) else "–",
                        optouts=optouts, preview_key=request.query.get("preview"),
                        preview_lang=request.query.get("lang") if request.query.get("lang") in ("en", "id") else lang)

    async def emails_save(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        action = request.match_info["action"]
        if action == "toggle":
            store.set_setting(lc.ENABLED_KEY, "1" if data.get("on") == "1" else "0")
            if data.get("on") == "1" and not lc.enabled_before(store):
                store.set_setting(lc.START_KEY, str(time.time()))
            store.log_admin(admin["id"], "lifecycle_" + ("on" if data.get("on") == "1" else "off"))
            off = [k for k in lc.KEYS if data.get("k_" + k) != "1"]
            store.set_setting(lc.OFF_KEY, ",".join(off))
            c.redirect("/app/admin/emails", msg="adm_saved", ok="1")
        key = data.get("key")
        if key not in lc.KEYS:
            raise web.HTTPBadRequest()
        lang = data.get("lang") if data.get("lang") in ("en", "id") else admin["lang"]
        ok, err = await lc.send(store, c.notifier, key, admin, lang=lang, track=False)
        store.log_admin(admin["id"], "lifecycle_test", key, "ok" if ok else (err or "")[:200])
        c.redirect("/app/admin/emails", msg="lc_test_sent" if ok else "lc_test_failed", ok="1" if ok else "0")

    async def email_preview(request):
        """The e-mail exactly as sent, for the admin's own account (links not tracked)."""
        admin = need_admin(request)
        key = request.match_info["key"]
        if key not in lc.KEYS:
            raise web.HTTPNotFound()
        lang = request.query.get("lang") if request.query.get("lang") in ("en", "id") else admin["lang"]
        subject, html, text = lc.render(store, key, {k: admin[k] for k in ("id", "email", "name", "lang", "created")}, lang)
        if request.query.get("fmt") == "text":
            return web.Response(text=f"Subject: {subject}\n\n{text}", content_type="text/plain")
        return web.Response(text=html, content_type="text/html", headers={
            "Content-Security-Policy": "default-src 'none'; img-src 'self' https: data:; style-src 'unsafe-inline'; frame-ancestors 'self'",
            "X-Frame-Options": "SAMEORIGIN"})

    return [
        web.get("/app/admin/referrals", referrals),
        web.post("/app/admin/referrals", referrals_save),
        web.post("/app/admin/referrals/payout/{action:paid|reject}", payout_decide),
        web.post("/app/admin/referrals/partner/{action:suspend|activate}", partner_status),
        web.get("/app/admin/emails", emails),
        web.post("/app/admin/emails/{action:toggle|test}", emails_save),
        web.get(r"/app/admin/emails/{key:[a-z_]+}/preview", email_preview),
    ]
