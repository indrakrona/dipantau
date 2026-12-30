"""Run the platform:  python -m monitor
Create a user (for invite-only mode):  python -m monitor create-user EMAIL NAME [--company C] [--admin]
"""

import argparse
import asyncio
import getpass
import logging
import signal

import aiohttp
from aiohttp import web

from . import perf, settings as cfg
from . import backup
from .billing import Billing
from .lifecycle import Lifecycle
from .db import Store
from .engine import Engine, Notifier, SafeResolver
from .web import build_app

log = logging.getLogger("main")


async def serve():
    store = Store(cfg.DB_PATH)
    store.set_admins(cfg.ADMIN_EMAILS)
    from . import billing as bl
    bl.apply_settings(store)
    from . import metapixel
    metapixel.seed(store)
    from . import ga
    ga.seed_google_ads(store)
    from . import site
    cfg.COMPANY_NAME = site.profile(store)["legal_name"]
    if not store.has_admin():
        # One-time link to make the first admin, printed only to the server log.
        import hashlib, secrets
        token = secrets.token_urlsafe(24)
        store.set_setting("admin_claim", hashlib.sha256(token.encode()).hexdigest())
        log.warning("No admin yet. Log in as the owner, then open %s/app/admin/claim?token=%s", cfg.BASE_URL, token)
    check_connector = aiohttp.TCPConnector(resolver=SafeResolver(), limit=cfg.MAX_CONCURRENT_CHECKS, ttl_dns_cache=60)
    async with aiohttp.ClientSession(connector=check_connector) as check_session, aiohttp.ClientSession() as api_session:
        notifier = Notifier(api_session, store)
        engine = Engine(store, check_session, notifier, api_session)
        billing = Billing(store, notifier)

        def on_cap(user, kind, cap):
            from .i18n import t as _t
            kw = dict(app=cfg.APP_NAME, user=user["name"], email=user["email"], n=cap, kind=kind,
                      link=f"{cfg.BASE_URL}/app/admin/users/{user['id']}")
            asyncio.create_task(billing.tell_admins(_t("id", "cap_admin_s", **kw), _t("id", "cap_admin_t", **kw)))
        engine.on_cap = on_cap
        lifecycle = Lifecycle(store, notifier)
        runner = web.AppRunner(build_app(store, engine, notifier, billing, lifecycle), access_log=None)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", cfg.PORT).start()
        channels = [c for c in ("whatsapp", "telegram", "email") if notifier.enabled(c)]
        log.info("%s running on :%d · alerts via %s · sign-up %s", cfg.APP_NAME, cfg.PORT,
                 ", ".join(channels) or "LOG ONLY (no channel configured)", "open" if cfg.ALLOW_SIGNUP else "closed")
        import json as _json
        from . import midtrans as _mt
        try:
            banks = len(_json.loads(store.get_setting("bank_accounts") or "null") or cfg.BANK_ACCOUNTS)
        except ValueError:
            banks = len(cfg.BANK_ACCOUNTS)
        admins = store.db.execute("SELECT COUNT(*) FROM users WHERE is_admin=1").fetchone()[0]
        mtc = _mt.config(store)
        log.info("Billing: bank transfer to %d account(s) · Midtrans %s · %d admin account(s)", banks,
                 (mtc["mode"] + (" on" if mtc["on"] and mtc["show"] else " keys saved, hidden" if mtc["on"] else " off")), admins)
        tasks = [asyncio.create_task(c) for c in (
            engine.scheduler(), engine.ssl_loop(), engine.prune_loop(), engine.telegram_listener(), billing.loop(), lifecycle.loop(), backup.loop(), perf.loop(store))]
        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop.set)
        await stop.wait()
        log.info("Shutting down")
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await runner.cleanup()


def create_user(args):
    store = Store(cfg.DB_PATH)
    if store.user_by_email(args.email):
        raise SystemExit(f"User {args.email} already exists")
    password = getpass.getpass("Password (min 10 characters): ")
    if len(password) < 10:
        raise SystemExit("Password too short")
    store.create_user(args.email, args.name, args.company, password, cfg.DEFAULT_LANG, is_admin=args.admin)
    print(f"Created {args.email}")


def main():
    parser = argparse.ArgumentParser(prog="monitor")
    sub = parser.add_subparsers(dest="cmd")
    cu = sub.add_parser("create-user")
    cu.add_argument("email")
    cu.add_argument("name")
    cu.add_argument("--company", default="")
    cu.add_argument("--admin", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=cfg.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if args.cmd == "create-user":
        create_user(args)
    else:
        asyncio.run(serve())


if __name__ == "__main__":
    main()
