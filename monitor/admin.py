"""Admin dashboard: overview, user management, payments, platform settings, activity log.

Every handler requires an admin session (404 otherwise) and every change is written to admin_log.
"""
from pathlib import Path

import datetime as dt
import re
from urllib.parse import urlencode
import secrets
import time

from aiohttp import web

from . import backup as bk
from . import billing as bl
from . import ga_report as gr
from . import escalation as esc
from . import pricing as pr
from . import settings as cfg
from .i18n import t

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
FILTERS = ("all", "trialing", "active", "past_due", "paused", "disabled", "admin")


def routes(c):
    """c: namespace of helpers from web.build_app (store, render, form, check_csrf, redirect, ...)."""
    store = c.store

    def need_admin(request):
        if not request["user"]["is_admin"]:
            raise web.HTTPNotFound()
        return request["user"]

    def log(request, action, target=None, detail=None):
        store.log_admin(request["user"]["id"], action, target, detail)

    def date(ts, lang):
        return c.fmt_date(ts, lang) if ts else "–"

    def user_row(u, lang, now):
        sub = {"plan": u["plan"], "period_end": u["period_end"], "on_trial": u["on_trial"]} if u["plan"] else None
        st = "disabled" if u["disabled"] else bl.state(sub, now)
        return {**dict(u), "st": st, "st_label": t(lang, "st_" + st),
                "plan_name": bl.PLAN_NAMES.get(u["plan"], "–"), "end_fmt": date(u["period_end"], lang),
                "cycle_name": t(lang, "cyc_" + (u["cycle"] or "monthly")),
                "created_fmt": date(u["created"], lang), "login_fmt": c.ago(u["last_login"], lang) if u["last_login"] else "–",
                "paid_fmt": bl.rupiah(u["paid_total"]),
                "end_iso": dt.datetime.fromtimestamp(u["period_end"], cfg.TZ).date().isoformat() if u["period_end"] else ""}

    def target_user(request):
        u = store.user(int(request.match_info["id"]))
        if not u:
            raise web.HTTPNotFound()
        return u

    # overview ----------------------------------------------------------------
    async def overview(request):
        need_admin(request)
        lang = request["user"]["lang"]
        now = time.time()
        m = store.metrics(now)
        users = [user_row(u, lang, now) for u in store.users_overview()]
        counts = {k: sum(1 for u in users if u["st"] == k) for k in ("trialing", "active", "past_due", "paused", "disabled")}
        paying = [u for u in users if u["plan"] in bl.PAID and u["st"] in ("active", "past_due")]
        # Monthly recurring revenue: yearly plans count as a twelfth of their yearly price.
        mrr = sum(bl.price(u["plan"], u["cycle"] or "monthly") / (12 if u["cycle"] == "yearly" else 1) for u in paying)
        mrr += sum((u["custom_price"] or 0) for u in users if u["plan"] == "managed" and not u["is_admin"] and u["st"] != "disabled")
        trials_ending = sorted([u for u in users if u["st"] == "trialing" and u["period_end"] - now <= 3 * bl.DAY],
                               key=lambda u: u["period_end"])
        months = list(reversed(store.revenue_by_month(6)))
        top = max([r["total"] for r in months] or [1])
        try:
            ga_days = int(request.query.get("ga", "28"))
        except ValueError:
            ga_days = 28
        ga_days = ga_days if ga_days in gr.PERIODS else 28
        ga = await gr.report(c.notifier.session, store, ga_days, fresh=request.query.get("refresh") == "1")
        ga_view = None
        if ga and not ga.get("error"):
            k = {x["key"]: x for x in ga["kpis"]}
            conv = ga["conv"]
            funnel_top = max([conv[n]["cur"] for n in gr.CONVERSIONS] + [1])
            ch_top = max([x["sessions"] for x in ga["channels"]] + [1])
            co_top = max([x["users"] for x in ga["countries"]] + [1])
            dev_total = sum(x["users"] for x in ga["devices"]) or 1
            ga_view = {
                "kpis": [
                    {"key": "users", "v": gr.compact(k["activeUsers"]["v"]), "delta": k["activeUsers"]["delta"], "icon": "users"},
                    {"key": "new", "v": gr.compact(k["newUsers"]["v"]), "delta": k["newUsers"]["delta"], "icon": "plus"},
                    {"key": "sessions", "v": gr.compact(k["sessions"]["v"]), "delta": k["sessions"]["delta"], "icon": "pulse"},
                    {"key": "views", "v": gr.compact(k["screenPageViews"]["v"]), "delta": k["screenPageViews"]["delta"], "icon": "eye"},
                    {"key": "duration", "v": gr.duration(k["averageSessionDuration"]["v"]), "delta": k["averageSessionDuration"]["delta"], "icon": "clock"},
                    {"key": "engaged", "v": f"{k['engagementRate']['v'] * 100:.0f}%", "delta": k["engagementRate"]["delta"], "icon": "check-circle"},
                ],
                "chart": gr.chart(ga["daily"]),
                "funnel": [{"name": n, "cur": conv[n]["cur"], "prev": conv[n]["prev"],
                            "pct": max(2, int(conv[n]["cur"] * 100 / funnel_top)) if conv[n]["cur"] else 0} for n in gr.CONVERSIONS],
                "pages": ga["pages"],
                "channels": [x | {"pct": max(2, int(x["sessions"] * 100 / ch_top))} for x in ga["channels"]],
                "countries": [x | {"pct": max(2, int(x["users"] * 100 / co_top))} for x in ga["countries"]],
                "devices": [x | {"pct": round(x["users"] * 100 / dev_total)} for x in ga["devices"]],
                "sources": ga["sources"], "live": ga["live"],
                "fetched": c.fmt_time(ga["fetched"], lang),
                "total_users": int(k["activeUsers"]["v"]),
            }
        return c.render(
            request, "admin_overview.html", page="admin_overview", m=m, counts=counts, mrr=bl.rupiah(mrr),
            paying=len(paying), rp=bl.rupiah, trials_ending=trials_ending[:6], recent_users=users[:6],
            payments=[c.invoice_view(i, lang) for i in store.recent_payments()],
            months=[{"m": r["m"], "total": bl.rupiah(r["total"]), "n": r["n"], "pct": max(4, int(r["total"] * 100 / top))}
                    for r in months],
            channels={ch: c.notifier.enabled(ch) for ch in ("whatsapp", "telegram", "email")},
            banks=len(c.bank_accounts()),
            ga=ga_view, ga_error=(ga or {}).get("error"), ga_connected=gr.connected(store), ga_days=ga_days,
            ga_periods=gr.PERIODS,
        )

    # users -------------------------------------------------------------------
    USER_SORTS = {
        "name": lambda r: (r["company"] or r["name"] or r["email"]).lower(),
        "plan": lambda r: list(bl.PLANS).index(r["plan"]) if r["plan"] in bl.PLANS else -1,
        "status": lambda r: FILTERS.index(r["st"]) if r["st"] in FILTERS else 99,
        "end": lambda r: r["period_end"] or 0,
        "sites": lambda r: r["sites"] or 0,
        "paid": lambda r: r["paid_total"] or 0,
        "login": lambda r: r["last_login"] or 0,
        "joined": lambda r: r["created"] or 0,
    }
    USER_PICKS = {  # extra filters: name -> {value: test}
        "plan": {p: (lambda p: lambda r: r["plan"] == p)(p) for p in bl.PLANS},
        "email": {"yes": lambda r: bool(r["email_verified_at"]), "no": lambda r: not r["email_verified_at"]},
        "agents": {"yes": lambda r: (r["agents"] or 0) > 0, "no": lambda r: not r["agents"]},
        "joined": {d: (lambda d: lambda r: (r["created"] or 0) >= time.time() - int(d) * 86400)(d) for d in ("7", "30", "90")},
        "login": {"7": lambda r: (r["last_login"] or 0) >= time.time() - 7 * 86400,
                  "30plus": lambda r: bool(r["last_login"]) and r["last_login"] < time.time() - 30 * 86400,
                  "never": lambda r: not r["last_login"]},
        "paid": {"yes": lambda r: (r["paid_total"] or 0) > 0, "no": lambda r: not r["paid_total"]},
    }

    def users_query(request):
        """Search, status tab, extra filters and sort from the URL; the list page and every row action keep them."""
        qy = request.query
        f = qy.get("f", "all")
        picks = {k: qy.get(k) for k in USER_PICKS if qy.get(k) in USER_PICKS[k]}
        sort = qy.get("sort") if qy.get("sort") in USER_SORTS else "joined"
        return {"q": qy.get("q", "")[:100], "f": f if f in FILTERS else "all", "picks": picks,
                "sort": sort, "dir": "asc" if qy.get("dir") == "asc" else "desc"}

    def users_url(v, **change):
        p = {"q": v["q"], "f": v["f"], **v["picks"], "sort": v["sort"], "dir": v["dir"], **change}
        p = {k: val for k, val in p.items() if val and not (k == "f" and val == "all") and not (k == "sort" and val == "joined" and p.get("dir") == "desc")
             and not (k == "dir" and val == "desc" and p.get("sort") == "joined")}
        return "/app/admin/users" + ("?" + urlencode(p) if p else "")

    async def users(request, created=None):
        admin = need_admin(request)
        lang = admin["lang"]
        now = time.time()
        v = users_query(request)
        rows = [user_row(u, lang, now) for u in store.users_overview(v["q"])]
        for k, val in v["picks"].items():
            rows = [r for r in rows if USER_PICKS[k][val](r)]
        counts = {k: (len(rows) if k == "all" else sum(1 for r in rows if (r["is_admin"] if k == "admin" else r["st"] == k)))
                  for k in FILTERS}
        if v["f"] == "admin":
            rows = [r for r in rows if r["is_admin"]]
        elif v["f"] != "all":
            rows = [r for r in rows if r["st"] == v["f"]]
        rows.sort(key=USER_SORTS[v["sort"]], reverse=v["dir"] == "desc")
        return c.render(request, "admin_users.html", page="admin_users", rows=rows, v=v, q=v["q"], f=v["f"], filters=FILTERS,
                        counts=counts, created=created, plans=list(bl.PLANS), plan_names=bl.PLAN_NAMES, cycles=list(bl.CYCLES),
                        url=lambda **kw: users_url(v, **kw), here=users_url(v), clear_url=users_url({**v, "q": "", "picks": {}}), self_id=admin["id"],
                        admin_count=store.admin_count())

    async def user_create(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        lang = admin["lang"]
        email, name = data.get("email", "").lower()[:200], data.get("name", "")[:100]
        plan = data.get("plan") if data.get("plan") in bl.PLANS else "business"
        cycle = data.get("cycle") if data.get("cycle") in bl.CYCLES else "monthly"
        if not name or not EMAIL_RE.match(email):
            c.redirect("/app/admin/users", notice=t(lang, "err_email") if name else t(lang, "err_name"))
        if store.user_by_email(email):
            c.redirect("/app/admin/users", notice=t(lang, "err_exists"))
        password = secrets.token_urlsafe(9)
        uid = store.create_user(email, name, data.get("company", "")[:100], password, data.get("lang") or cfg.DEFAULT_LANG,
                                plan=plan if plan in bl.PAID else "business", cycle=cycle)
        if plan == "managed":
            store.update_subscription(uid, plan="managed", on_trial=0, period_end=None)
        log(request, "user_create", email, f"plan={plan} {cycle}")
        return await users(request, created={"email": email, "password": password, "id": uid})

    async def user_detail(request, temp_password=None, error=None):
        admin = need_admin(request)
        lang = admin["lang"]
        u = target_user(request)
        now = time.time()
        row = next((r for r in store.users_overview(u["email"]) if r["id"] == u["id"]), None)
        sites = []
        for s in store.sites_for(u["id"]):
            inc = store.open_incident(s["id"])
            last = store.last_check(s["id"])
            sites.append({"name": s["name"], "url": s["url"], "every": s["interval"] // 60,
                          "state": "paused" if s["paused"] else "down" if inc else "pending" if not last else "up",
                          "last": c.ago(last["ts"], lang) if last else "–"})
        return c.render(
            request, "admin_user.html", page="admin_users", u=user_row(row, lang, now), sites=sites,
            contacts=store.contacts_for(u["id"]), invoices=[c.invoice_view(i, lang) for i in store.invoices_for(u["id"])],
            plans=list(bl.PLANS), plan_names=bl.PLAN_NAMES, cycles=list(bl.CYCLES), temp_password=temp_password, error=error,
            limits=bl.limits(store.subscription(u["id"])),
            is_self=u["id"] == admin["id"],
        )

    async def user_action(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        u = target_user(request)
        lang = admin["lang"]
        action = request.match_info["action"]
        back = f"/app/admin/users/{u['id']}"
        if (data.get("back") or "").startswith("/app/admin/users") and "//" not in data.get("back", "") and "\n" not in data.get("back", ""):
            back = data["back"]  # row menu on the list: return to the same filtered, sorted list
        self_ = u["id"] == admin["id"]
        if action == "send-reset":
            if u["disabled"]:
                c.redirect(back, notice=t(lang, "um_err_disabled"))
            await c.send_reset(u, "admin")
            log(request, "password_reset_link", u["email"])
            c.redirect(back, msg="um_reset_sent", ok="1")
        if action == "send-verify":
            from . import abuse
            if abuse.is_verified(u):
                c.redirect(back, msg="adm_saved", ok="1")
            await c.send_verify(u)
            log(request, "verify_link", u["email"])
            c.redirect(back, msg="um_verify_sent", ok="1")
        if action == "verify":
            from . import abuse
            abuse.mark_verified(store, u["id"])
            log(request, "email_verified_by_admin", u["email"])
            c.redirect(back, msg="um_verified", ok="1")
        if action == "reset":
            password = secrets.token_urlsafe(9)
            store.set_password(u["id"], password)  # also signs the user out everywhere
            log(request, "password_reset", u["email"])
            return await user_detail(request, temp_password=password)
        if action == "profile":
            email = data.get("email", "").lower()[:200]
            if not EMAIL_RE.match(email):
                return await user_detail(request, error=t(lang, "err_email"))
            other = store.user_by_email(email)
            if other and other["id"] != u["id"]:
                return await user_detail(request, error=t(lang, "err_exists"))
            store.admin_update_user(u["id"], email, data.get("name", "")[:100] or u["name"], data.get("company", "")[:100],
                                    data.get("lang") if data.get("lang") in ("en", "id") else u["lang"])
            log(request, "user_edit", email, f"was {u['email']}" if email != u["email"] else None)
            c.redirect(back, msg="adm_saved", ok="1")
        if action in ("disable", "enable"):
            if self_:
                c.redirect(back, notice=t(lang, "adm_not_self"))
            store.set_disabled(u["id"], action == "disable")
            log(request, "user_" + action, u["email"])
            c.redirect(back, msg="adm_saved", ok="1")
        if action in ("make-admin", "remove-admin"):
            if action == "remove-admin" and (self_ or store.admin_count() <= 1):
                c.redirect(back, notice=t(lang, "adm_last_admin"))
            store.set_admin(u["id"], action == "make-admin")
            log(request, action.replace("-", "_"), u["email"])
            c.redirect(back, msg="adm_saved", ok="1")
        if action == "delete":
            if self_ or u["is_admin"]:
                c.redirect(back, notice=t(lang, "adm_not_self"))
            if data.get("confirm", "").lower() != u["email"]:
                return await user_detail(request, error=t(lang, "adm_delete_confirm_err"))
            store.delete_user(u["id"])
            log(request, "user_delete", u["email"])
            c.redirect("/app/admin/users", msg="adm_deleted", ok="1")
        if action == "invoice":
            plan = data.get("plan")
            if plan not in bl.PLANS:
                raise web.HTTPBadRequest()
            amount = int(re.sub(r"\D", "", data.get("amount", "")) or 0)
            months = max(1, min(12, int(data.get("months") or 1)))
            if amount <= 0:
                return await user_detail(request, error=t(lang, "adm_amount_err"))
            old = store.unpaid_invoice(u["id"])
            if old and old["status"] != "review":
                store.set_invoice(old["id"], status="void")
            inv_id = store.create_invoice(u["id"], plan, "new", amount, 0, time.time() + 3 * bl.DAY, months=months)
            log(request, "invoice_create", u["email"], f"{plan} x{months} {bl.rupiah(amount)}")
            c.redirect(f"/app/billing/invoices/{inv_id}", msg="adm_saved", ok="1")
        raise web.HTTPNotFound()

    # payments ----------------------------------------------------------------
    async def invoice_void(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        inv = store.invoice(int(request.match_info["id"]))
        if not inv or inv["status"] not in ("open", "rejected", "review"):
            raise web.HTTPNotFound()
        store.set_invoice(inv["id"], status="void")
        log(request, "invoice_void", inv["number"])
        c.redirect(c.safe_next(data.get("back"), "/app/admin/billing"), msg="adm_saved", ok="1")

    # launch clean-up ------------------------------------------------------------
    async def billing_reset(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        if data.get("confirm", "").strip() != "RESET":
            c.redirect("/app/admin/settings#reset", notice=t(request["user"]["lang"], "rst_err"))
        before = store.billing_reset_counts()
        to_free, proofs = store.reset_billing_history()
        for uid in to_free:
            bl.downgrade_to_free(store, uid)
        proof_dir = Path(cfg.DB_PATH).parent / "proofs"
        for name in proofs:
            try:
                p = (proof_dir / name).resolve()
                if p.parent == proof_dir.resolve():
                    p.unlink(missing_ok=True)
            except OSError:
                pass
        log(request, "billing_reset", None,
            f"invoices {before['invoices']} (paid {before['paid']}), earnings {before['earnings']}, payouts {before['payouts']}, "
            f"promo uses {before['redemptions']}, to Free {len(to_free)}")
        c.redirect("/app/admin/settings#reset", msg="rst_done", ok="1")

    # Google Analytics connection ----------------------------------------------------
    async def ga_connect(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        lang = admin["lang"]
        if data.get("disconnect") == "1":
            gr.save(store, clear=True)
            log(request, "ga_disconnect")
            c.redirect("/app/admin/settings#ga", msg="ga_disconnected", ok="1")
        prop = re.sub(r"\D", "", str(data.get("property") or ""))
        if not prop:
            c.redirect("/app/admin/settings#ga", notice=t(lang, "ga_err_prop_id"))
        key_text = ""
        f = data.get("key_file")
        if f is not None and hasattr(f, "file"):
            key_text = f.file.read(20000).decode("utf-8", "replace")
        key_text = key_text or str(data.get("key_json") or "")
        sa = None
        if key_text.strip():
            try:
                sa = gr.parse_key(key_text)
            except ValueError as e:
                c.redirect("/app/admin/settings#ga", notice=t(lang, str(e)))
        elif not gr.conf(store).get("sa"):
            c.redirect("/app/admin/settings#ga", notice=t(lang, "ga_err_json"))
        gr.save(store, prop=prop, sa=sa)
        log(request, "ga_connect", None, f"property {prop}")
        res = await gr.report(c.notifier.session, store, 7, fresh=True)
        if res and res.get("error"):
            c.redirect("/app/admin/settings#ga", notice=t(lang, res["error"], email=gr.public_info(store)["email"]))
        c.redirect("/app/admin/settings#ga", msg="ga_connected", ok="1")

    # database backups ------------------------------------------------------------
    async def backup_now(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        try:
            path = await bk.run_now()
            log(request, "backup_now", path.name)
            c.redirect("/app/admin/settings#backups", msg="bk_done", ok="1")
        except web.HTTPException:
            raise
        except Exception:
            c.redirect("/app/admin/settings#backups", notice=t(request["user"]["lang"], "bk_err"))

    async def backup_download(request):
        need_admin(request)
        p = bk.path_of(request.match_info["name"])
        if not p:
            raise web.HTTPNotFound()
        log(request, "backup_download", p.name)
        return web.FileResponse(p, headers={"Content-Disposition": f'attachment; filename="{p.name}"',
                                            "Content-Type": "application/gzip", "Cache-Control": "no-store"})

    async def turnstile_save(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        from . import abuse
        if data.get("clear"):
            abuse.save_turnstile(store, clear=True)
            log(request, "turnstile", "removed")
        else:
            site = (data.get("site") or "").strip()
            if not re.fullmatch(r"[0-9A-Za-z_\-]{10,100}", site):
                c.redirect("/app/admin/settings#turnstile", notice=t(request["user"]["lang"], "ts_bad_site"))
            abuse.save_turnstile(store, site=site, secret=data.get("secret") or None)
            log(request, "turnstile", "keys saved" if abuse.turnstile(store)["on"] else "site key saved, secret missing")
        c.redirect("/app/admin/settings#turnstile", ok="1", notice=t(request["user"]["lang"], "ts_saved"))

    async def midtrans_save(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        from . import midtrans as mt
        lang = request["user"]["lang"]
        back = "/app/admin/settings#midtrans"
        if data.get("clear"):
            mt.save(store, clear=True)
            log(request, "midtrans", "keys removed")
            c.redirect(back, msg="mt_cleared", ok="1")
        mode = data.get("mode") if data.get("mode") in ("sandbox", "production") else mt.config(store)["mode"]
        server = (data.get("server") or "").strip()
        client = (data.get("client") or "").strip()
        for k in (server, client):
            if k and not re.fullmatch(r"[A-Za-z0-9_\-]{10,120}", k):
                c.redirect(back, msg="mt_mismatch")
        if mt.key_mode_mismatch(mode, server or mt.config(store)["server"]) or (client and client.startswith("SB-") != (mode == "sandbox")):
            c.redirect(back, msg="mt_mismatch")
        mt.save(store, mode=mode, server=server or None, client=client, show=data.get("show") == "1")
        log(request, "midtrans", f"saved ({mode}{', server key replaced' if server else ''})")
        ok, why = await mt.test(c.notifier.session, store)
        mt.save(store, tested=time.time() if ok else None)
        if ok:
            c.redirect(back, msg="mt_test_ok", ok="1")
        c.redirect(back, msg="mt_test_net" if why == "network" else "mt_test_bad")

    # settings ----------------------------------------------------------------
    async def settings_page(request):
        need_admin(request)
        return c.render(
            request, "admin_settings.html", page="admin_settings", s=bl.current_settings(), esc_defaults=esc.defaults(store),
            geo_lang=store.get_setting("cfg_geo_lang", "1") == "1", wa_en="en" in cfg.WA_TEMPLATE_LANGS,
            banks=(c.bank_accounts() + [{}, {}, {}])[:3],
            qris=c.qris_info(), qris_enabled=store.get_setting("qris_enabled", "1") == "1",
            qris_custom=bool(store.get_setting("qris_file")),
            channels={ch: c.notifier.enabled(ch) for ch in ("whatsapp", "telegram", "email")},
            wa_number=cfg.WHATSAPP_NUMBER, tg_bot=cfg.TELEGRAM_BOT_USERNAME, smtp_from=cfg.SMTP_FROM,
            rev=cfg.DEPLOY_REV if hasattr(cfg, "DEPLOY_REV") else "", base_url=cfg.BASE_URL,
            notice=request.query.get("notice"), reset=store.billing_reset_counts(), backups=[b | {'when': c.fmt_time(b['mtime']), 'kb': max(1, b['size'] // 1024)} for b in bk.listing()[:14]], backup_keep=bk.KEEP, backup_hour=bk.HOUR, ga_api=gr.public_info(store), caps=__import__('monitor.abuse', fromlist=['caps']).caps(store), ts={k: v for k, v in __import__('monitor.abuse', fromlist=['turnstile']).turnstile(store).items() if k != 'secret'}, ga_tag=__import__('monitor.legal', fromlist=['get']).get(store)['tracking'].get('ga4', ''),
            mtc=__import__('monitor.midtrans', fromlist=['public']).public(store),
        )

    async def settings_save(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        lang = admin["lang"]
        which = request.match_info["which"]
        back = "/app/admin/pricing" if data.get("back") == "pricing" else "/app/admin/settings"
        if which == "billing":
            vals = {}
            for key, lo, hi in (("price_basic", 1000, 100_000_000), ("price_business", 1000, 100_000_000),
                                ("price_basic_yearly", 1000, 1_000_000_000), ("price_business_yearly", 1000, 1_000_000_000),
                                ("trial_days", 0, 90), ("grace_days", 0, 30)):
                if key not in data:  # the prices live on the pricing page, trial and grace on settings
                    continue
                raw = re.sub(r"\D", "", data.get(key, ""))
                if not raw or not lo <= int(raw) <= hi:
                    c.redirect(back, notice=t(lang, "adm_bad_value", field=t(lang, "set_" + key)))
                vals[key] = raw
            changed = [k for k, v in vals.items() if int(v) != bl.current_settings()[k]]
            for k, v in vals.items():
                store.set_setting("cfg_" + k, v)
            bl.apply_settings(store)
            log(request, "settings_billing", ", ".join(f"{k}={vals[k]}" for k in changed) or "no change")
        elif which == "platform":
            store.set_setting("cfg_allow_signup", "1" if data.get("allow_signup") else "0")
            store.set_setting("cfg_geo_lang", "1" if data.get("geo_lang") else "0")
            store.set_setting("cfg_wa_en_approved", "1" if data.get("wa_en") else "0")
            for key in ("wa_daily_cap", "test_daily_cap"):
                if key in data:
                    raw = re.sub(r"\D", "", data.get(key, ""))
                    if not raw or not 0 <= int(raw) <= 1000:
                        c.redirect(back, notice=t(lang, "adm_bad_value", field=t(lang, "set_" + key)))
                    store.set_setting("cfg_" + key, str(int(raw)))
            store.set_setting("cfg_contact_email", data.get("contact_email", "")[:200])
            store.set_setting("cfg_contact_whatsapp", re.sub(r"[^0-9+ \-]", "", data.get("contact_whatsapp", ""))[:30])
            bl.apply_settings(store)
            log(request, "settings_platform", f"signup={'open' if cfg.ALLOW_SIGNUP else 'closed'}, "
                                              f"auto-language={'on' if data.get('geo_lang') else 'off'}")
        elif which == "escalation":
            import json
            vals = {}
            for key, mult, lo, hi in (("telegram", 60, 0, 60), ("email", 60, 0, 60), ("whatsapp", 60, 0, 60),
                                      ("call", 60, 1, 120), ("reminder", 60, 0, 1440), ("recheck", 1, 15, 300),
                                      ("flap", 60, 0, 60)):
                raw = re.sub(r"\D", "", data.get(key, ""))
                if not raw or not lo <= int(raw) <= hi:
                    c.redirect("/app/admin/settings#escalation", notice=t(lang, "esc_err_minutes"))
                vals[key] = int(raw) * mult
            store.set_setting("cfg_escalation", json.dumps(vals))
            log(request, "settings_escalation", ", ".join(f"{k}={v}s" for k, v in vals.items()))
        else:
            raise web.HTTPNotFound()
        c.redirect(back, msg="adm_saved", ok="1")

    # design system reference ----------------------------------------------------
    DS_COLORS = (
        ("brand", (("pulse", "#3DD68C", "Brand, primary buttons, live line"), ("pulse-strong", "#0D7A4F", "Links, text on light"),
                   ("pulse-soft", "#DCF6E9", "Tints, success"), ("night", "#0E1726", "Sidebar, dark surfaces, ink"),
                   ("night-raised", "#1C2A40", "Cards on night"))),
        ("surface", (("surface", "#F5F8F6", "Page background"), ("surface-raised", "#FFFFFF", "Cards"),
                     ("surface-sunken", "#EAF0EC", "Inputs, table heads"), ("line", "#DCE3DF", "Borders"),
                     ("ink-muted", "#4A5568", "Secondary text"))),
        ("status", (("up", "#0D7A4F", "Up, delivered"), ("down", "#B42318", "Down, unpaid, errors"),
                    ("warn", "#8A4B00", "Warnings, DNS/SSL"), ("info", "#1F55C8", "Info, notes"), ("paused", "#556070", "Paused, scheduled"))),
    )
    DS_GRAPHICS = (
        {"key": "pulse", "file": "pulse-band.svg", "cls": "wide night"},
        {"key": "bars", "file": "uptime-bars.svg", "cls": "wide night"},
        {"key": "radar", "file": "radar-rings.svg", "cls": "night"},
        {"key": "dots", "file": "dot-grid.svg", "cls": "night"},
        {"key": "phone", "file": "phone-alert.svg", "cls": "light"},
        {"key": "empty", "file": "empty-state-sites.svg", "cls": "light"},
    )

    async def design_page(request):
        need_admin(request)
        return c.render(request, "admin_design.html", page="admin_design", colors=DS_COLORS, graphics=DS_GRAPHICS,
                        spaces=[(1, 4), (2, 8), (3, 12), (4, 16), (5, 24), (6, 32), (7, 48), (8, 64), (9, 96)],
                        radii=[("sm", "6px"), ("md", "10px"), ("lg", "14px"), ("xl", "22px"), ("pill", "999px")])

    # pricing: list prices, plan sales, promo codes -----------------------------
    def parse_date(raw, end=False):
        raw = (raw or "").strip()
        if not raw:
            return None
        try:
            d = dt.datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=cfg.TZ)
        except ValueError:
            return False
        return (d + dt.timedelta(days=1, seconds=-1)).timestamp() if end else d.timestamp()

    def date_str(ts):
        return dt.datetime.fromtimestamp(ts, cfg.TZ).strftime("%Y-%m-%d") if ts else ""

    async def pricing_page(request):
        admin = need_admin(request)
        lang = admin["lang"]
        now = time.time()
        sales = pr.sales(store)
        sale_rows = []
        for plan in bl.PAID:
            s = sales[plan]
            row = {"plan": plan, "name": bl.PLAN_NAMES[plan], "pct": s["pct"], "label": s["label"],
                   "ends": date_str(s["ends"]), "live": bool(pr.sale(store, plan, now)), "prices": []}
            for cyc in bl.CYCLES:
                full, after, _ = pr.sale_price(store, plan, cyc, now)
                row["prices"].append({"cycle": cyc, "full": bl.rupiah(full), "after": bl.rupiah(after)})
            sale_rows.append(row)
        promos = []
        for p in store.promos():
            if not p["active"]:
                st = "off"
            elif p["ends"] and now > p["ends"]:
                st = "expired"
            elif p["starts"] and now < p["starts"]:
                st = "scheduled"
            elif p["max_uses"] and p["uses"] >= p["max_uses"]:
                st = "used_up"
            else:
                st = "live"
            promos.append({**dict(p), "state": st,
                           "value_fmt": f"{p['value']}%" if p["kind"] == "percent" else bl.rupiah(p["value"]),
                           "plans_fmt": ", ".join(bl.PLAN_NAMES[x] for x in p["plans"].split(",") if x) or t(lang, "promo_all_plans"),
                           "cycles_fmt": ", ".join(t(lang, "cyc_" + x) for x in p["cycles"].split(",") if x) or t(lang, "promo_all_cycles"),
                           "period": " – ".join(x for x in (date_str(p["starts"]), date_str(p["ends"])) if x) or t(lang, "promo_no_end"),
                           "link": f"{cfg.BASE_URL}/daftar?promo={p['code']}"})
        return c.render(request, "admin_pricing.html", page="admin_pricing", s=bl.current_settings(), vat=store.vat_config(),
                        sales=sale_rows, promos=promos, plans=bl.PAID, plan_names=bl.PLAN_NAMES, cycles=list(bl.CYCLES),
                        notice=request.query.get("notice"), form=dict(request.query))

    async def pricing_save(request):
        admin = need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        lang = admin["lang"]
        action = request.match_info["action"]
        if action == "sale":
            out = {}
            for plan in bl.PAID:
                raw = re.sub(r"\D", "", data.get(f"pct_{plan}", "") or "0")
                if not 0 <= int(raw or 0) <= 90:
                    c.redirect("/app/admin/pricing#sale", notice=t(lang, "sale_err_pct"))
                ends = parse_date(data.get(f"ends_{plan}"), end=True)
                if ends is False:
                    c.redirect("/app/admin/pricing#sale", notice=t(lang, "promo_err_date"))
                out[plan] = {"pct": int(raw or 0), "ends": ends, "label": data.get(f"label_{plan}", "").strip()[:60]}
            pr.save_sales(store, out)
            log(request, "pricing_sale", ", ".join(f"{p}={v['pct']}%" for p, v in out.items()))
            c.redirect("/app/admin/pricing#sale", msg="adm_saved", ok="1")
        if action == "vat":
            import json
            raw = (data.get("rate") or "").replace(",", ".").strip()
            try:
                rate = float(raw)
            except ValueError:
                rate = -1
            if not 0 < rate <= 30:
                c.redirect("/app/admin/pricing#vat", notice=t(lang, "vat_err_rate"))
            cfgv = {"enabled": bool(data.get("enabled")), "rate": rate, "dpp": "11/12" if data.get("dpp") else "full"}
            store.set_setting("cfg_vat", json.dumps(cfgv))
            log(request, "pricing_vat", f"{'on' if cfgv['enabled'] else 'off'} {rate:g}% dpp={cfgv['dpp']}")
            c.redirect("/app/admin/pricing#vat", msg="adm_saved", ok="1")
        if action == "promo":
            code = re.sub(r"[^A-Z0-9_-]", "", data.get("code", "").strip().upper())[:32]
            kind = data.get("kind") if data.get("kind") in ("percent", "fixed") else "percent"
            value = int(re.sub(r"\D", "", data.get("value", "")) or 0)
            raw_post = await request.post()
            plans = [p for p in raw_post.getall("plans", []) if p in bl.PAID]
            cycles = [x for x in raw_post.getall("cycles", []) if x in bl.CYCLES]
            starts, ends = parse_date(data.get("starts")), parse_date(data.get("ends"), end=True)
            max_uses = int(re.sub(r"\D", "", data.get("max_uses", "")) or 0)
            duration = int(re.sub(r"\D", "", data.get("duration", "")) or 0)
            err = None
            if len(code) < 3:
                err = "promo_err_code"
            elif store.promo_by_code(code):
                err = "promo_err_taken"
            elif (kind == "percent" and not 1 <= value <= 100) or (kind == "fixed" and not 1000 <= value <= 100_000_000):
                err = "promo_err_value"
            elif starts is False or ends is False or (starts and ends and ends < starts):
                err = "promo_err_date"
            elif duration > 24 or max_uses > 1_000_000:
                err = "promo_err_value"
            if err:
                keep = {k: data.get(k, "") for k in ("code", "value", "kind", "starts", "ends", "max_uses", "duration", "note")}
                c.redirect("/app/admin/pricing#promos", notice=t(lang, err), **keep)
            store.create_promo(code=code, kind=kind, value=value, plans=",".join(plans), cycles=",".join(cycles),
                               starts=starts, ends=ends, max_uses=max_uses, duration=duration, active=1,
                               note=data.get("note", "").strip()[:200])
            log(request, "promo_create", f"{code} {value}{'%' if kind == 'percent' else ' IDR'}")
            c.redirect("/app/admin/pricing#promos", msg="promo_created", ok="1")
        pid = int(data.get("id", "0") or 0)
        p = store.promo(pid)
        if not p:
            raise web.HTTPNotFound()
        if action in ("pause", "resume"):
            store.set_promo_active(pid, action == "resume")
        elif action == "delete":
            store.delete_promo(pid)
        log(request, "promo_" + action, p["code"])
        c.redirect("/app/admin/pricing#promos", msg="adm_saved", ok="1")

    # AI agents (MCP) ---------------------------------------------------------
    async def agents_page(request):
        admin = need_admin(request)
        lang = admin["lang"]
        u = store.mcp_usage()
        days = [0] * 30
        users = [0] * 30
        for r in u["daily"]:
            if 0 <= r["d"] < 30:
                days[r["d"]], users[r["d"]] = r["calls"] or 0, r["users"] or 0
        top = max(days) or 1
        start = time.time() - 30 * 86400
        u["bars"] = [{"h": round(v / top * 100) if v else 0, "n": v, "u": users[i],
                      "day": c.fmt_date(start + (i + 1) * 86400, lang)} for i, v in enumerate(days)]
        for x in u["connections"]:
            x["used_fmt"] = c.ago(x["last_used"], lang) if x["last_used"] else None
            x["created_fmt"] = c.fmt_date(x["created"], lang)
        for x in u["recent"]:
            x["when"] = c.ago(x["ts"], lang)
        amax = max([a["accounts"] for a in u["apps"]] or [1])
        for a in u["apps"]:
            a["w"] = round(a["accounts"] / amax * 100)
        tmax = max([t_["calls"] for t_ in u["tools"]] or [1])
        for t_ in u["tools"]:
            t_["w"] = round(t_["calls"] / tmax * 100)
        show = request.query.get("show", "live")
        if show != "all":
            u["connections"] = [x for x in u["connections"] if not x["revoked"]]
        return c.render(request, "admin_agents.html", page="admin_agents", u=u, show=show)

    # activity log -------------------------------------------------------------
    async def activity(request):
        need_admin(request)
        lang = request["user"]["lang"]
        rows = [{**dict(r), "when": c.fmt_time(r["ts"], lang)} for r in store.admin_log()]
        return c.render(request, "admin_log.html", page="admin_log", rows=rows)

    return [
        web.get("/app/admin", overview),
        web.get("/app/admin/users", users),
        web.post("/app/admin/users/new", user_create),
        web.get(r"/app/admin/users/{id:\d+}", user_detail),
        web.post(r"/app/admin/users/{id:\d+}/{action:reset|profile|disable|enable|make-admin|remove-admin|delete|invoice|send-reset|send-verify|verify}",
                 user_action),
        web.post(r"/app/admin/invoices/{id:\d+}/void", invoice_void),
        web.get("/app/admin/settings", settings_page),
        web.post("/app/admin/billing/reset", billing_reset),
        web.post("/app/admin/backups/now", backup_now),
        web.post("/app/admin/ga", ga_connect),
        web.post("/app/admin/turnstile", turnstile_save),
        web.post("/app/admin/midtrans", midtrans_save),
        web.get("/app/admin/backups/{name}", backup_download),
        web.post("/app/admin/settings/{which:billing|platform|escalation}", settings_save),
        web.get("/app/admin/log", activity),
        web.get("/app/admin/agents", agents_page),
        web.get("/app/admin/pricing", pricing_page),
        web.get("/app/admin/design", design_page),
        web.post("/app/admin/pricing/{action:sale|promo|pause|resume|delete|vat}", pricing_save),
    ]
