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
        recent = [{**dict(r), "when": c.fmt_date(r["created"], lang),
                   "status": "paid" if r["paid_at"] else "active" if r["activated_at"] else "joined"}
                  for r in store.recent_referrals()]
        for r in recent:
            r["status_label"] = t(lang, "ref_st_" + r["status"])
        return c.render(request, "admin_referrals.html", page="admin_referrals", conf=rf.conf(store), st=st,
                        credit_total=bl.rupiah(st["credit_awarded"]), top=store.top_referrers(), recent=recent,
                        rupiah=bl.rupiah)

    async def referrals_save(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)

        def num(key, lo, hi):
            try:
                return max(lo, min(hi, int(str(data.get(key, "0")).replace(".", "") or 0)))
            except ValueError:
                return rf.DEFAULTS[key]
        new = {"enabled": data.get("enabled") == "1", "referee_sites": num("referee_sites", 0, 15),
               "referee_trial_days": num("referee_trial_days", 0, 90), "referrer_sites": num("referrer_sites", 0, 15),
               "cap_sites": num("cap_sites", 0, bl.FREE_BONUS_CAP), "referrer_credit": num("referrer_credit", 0, 10_000_000)}
        rf.save_conf(store, new)
        store.log_admin(admin["id"], "referral_settings", None, ", ".join(f"{k}={v}" for k, v in new.items()))
        c.redirect("/app/admin/referrals", msg="adm_saved", ok="1")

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
        web.get("/app/admin/emails", emails),
        web.post("/app/admin/emails/{action:toggle|test}", emails_save),
        web.get(r"/app/admin/emails/{key:[a-z_]+}/preview", email_preview),
    ]
