"""Nightly database backups kept next to the database (data/backups), 14 days by default.

These guard against mistakes and a damaged database file; Hostinger's VPS backups (weekly, stored off the
server) guard against losing the server. Admins can download any copy from Admin -> Platform settings."""

import asyncio
import datetime as dt
import gzip
import logging
import os
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path

from . import settings as cfg

log = logging.getLogger("backup")
KEEP = int(os.environ.get("BACKUP_KEEP_DAYS", "14"))
HOUR = int(os.environ.get("BACKUP_HOUR", "2"))  # local time (WIB)
NAME = re.compile(r"^dipantau-\d{8}-\d{6}\.sqlite\.gz$")


def folder():
    return Path(cfg.DB_PATH).resolve().parent / "backups"


def _make(stamp):
    """Consistent copy through SQLite's backup API (safe while the app writes), then gzip."""
    d = folder()
    d.mkdir(parents=True, exist_ok=True)
    final = d / f"dipantau-{stamp}.sqlite.gz"
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        raw = Path(tmp) / "copy.sqlite"
        src = sqlite3.connect(cfg.DB_PATH, timeout=30)
        dst = sqlite3.connect(raw)
        try:
            src.backup(dst)
            ok = dst.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        finally:
            dst.close()
            src.close()
        if not ok:
            raise RuntimeError("integrity check failed on the copy")
        part = Path(tmp) / "copy.sqlite.gz"
        with open(raw, "rb") as f, gzip.open(part, "wb", compresslevel=6) as g:
            shutil.copyfileobj(f, g)
        os.replace(part, final)
    return final


def prune(keep=KEEP):
    files = sorted(listing(), key=lambda b: b["name"], reverse=True)
    for b in files[keep:]:
        try:
            (folder() / b["name"]).unlink()
        except OSError:
            pass


def listing():
    d = folder()
    if not d.is_dir():
        return []
    out = []
    for p in d.iterdir():
        if NAME.match(p.name):
            st = p.stat()
            out.append({"name": p.name, "size": st.st_size, "mtime": st.st_mtime})
    return sorted(out, key=lambda b: b["name"], reverse=True)


def path_of(name):
    """Only a real backup file name inside the folder; anything else is None."""
    if not NAME.match(name or ""):
        return None
    p = folder() / name
    return p if p.is_file() else None


async def run_now():
    stamp = dt.datetime.now(cfg.TZ).strftime("%Y%m%d-%H%M%S")
    path = await asyncio.to_thread(_make, stamp)
    await asyncio.to_thread(prune)
    log.info("Backup written: %s (%d KB)", path.name, path.stat().st_size // 1024)
    return path


async def loop():
    """Once a day after BACKUP_HOUR (local time); checks every 15 minutes, so a restart doesn't skip a day."""
    await asyncio.sleep(60)
    while True:
        try:
            now = dt.datetime.now(cfg.TZ)
            today = now.strftime("%Y%m%d")
            if now.hour >= HOUR and not any(b["name"].startswith(f"dipantau-{today}-") for b in listing()):
                await run_now()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Backup failed")
        await asyncio.sleep(900)
