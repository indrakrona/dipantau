"""SQLite storage. One connection, used from the asyncio thread only."""

import hashlib
import hmac
import secrets
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    company TEXT,
    password_hash TEXT NOT NULL,
    lang TEXT NOT NULL DEFAULT 'en',
    is_admin INTEGER NOT NULL DEFAULT 0,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf TEXT NOT NULL,
    expires REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sites (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    keyword TEXT,
    interval INTEGER NOT NULL,
    paused INTEGER NOT NULL DEFAULT 0,
    next_check REAL NOT NULL DEFAULT 0,
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sites_due ON sites(paused, next_check);
CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel TEXT NOT NULL CHECK (channel IN ('email', 'telegram')),
    target TEXT NOT NULL,
    label TEXT,
    created REAL NOT NULL,
    UNIQUE (user_id, channel, target)
);
CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY,
    site_id INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    ts REAL NOT NULL,
    ok INTEGER NOT NULL,
    status_code INTEGER,
    response_ms REAL,
    error TEXT
);
CREATE INDEX IF NOT EXISTS idx_checks_site_ts ON checks(site_id, ts);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY,
    site_id INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    started REAL NOT NULL,
    ended REAL,
    reason TEXT
);
CREATE INDEX IF NOT EXISTS idx_incidents_site ON incidents(site_id, ended);
CREATE TABLE IF NOT EXISTS ssl_status (
    site_id INTEGER PRIMARY KEY REFERENCES sites(id) ON DELETE CASCADE,
    expires REAL,
    error TEXT,
    checked REAL,
    last_warned TEXT
);
"""


# --------------------------------------------------------------------------- passwords

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


# --------------------------------------------------------------------------- store

class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        self.db.commit()

    def _one(self, sql, args=()):
        return self.db.execute(sql, args).fetchone()

    def _all(self, sql, args=()):
        return self.db.execute(sql, args).fetchall()

    def _run(self, sql, args=()):
        cur = self.db.execute(sql, args)
        self.db.commit()
        return cur

    # users -----------------------------------------------------------------
    def create_user(self, email, name, company, password, lang, is_admin=False):
        cur = self._run(
            "INSERT INTO users (email, name, company, password_hash, lang, is_admin, created) VALUES (?,?,?,?,?,?,?)",
            (email.lower(), name, company, hash_password(password), lang, int(is_admin), time.time()),
        )
        return cur.lastrowid

    def user_by_email(self, email):
        return self._one("SELECT * FROM users WHERE email=?", (email.lower(),))

    def user(self, user_id):
        return self._one("SELECT * FROM users WHERE id=?", (user_id,))

    def set_user_lang(self, user_id, lang):
        self._run("UPDATE users SET lang=? WHERE id=?", (lang, user_id))

    def update_profile(self, user_id, name, company):
        self._run("UPDATE users SET name=?, company=? WHERE id=?", (name, company, user_id))

    def set_password(self, user_id, password):
        self._run("UPDATE users SET password_hash=? WHERE id=?", (hash_password(password), user_id))
        self._run("DELETE FROM sessions WHERE user_id=?", (user_id,))

    # sessions --------------------------------------------------------------
    def create_session(self, user_id, days):
        token = secrets.token_urlsafe(32)
        self._run(
            "INSERT INTO sessions (token_hash, user_id, csrf, expires) VALUES (?,?,?,?)",
            (_token_hash(token), user_id, secrets.token_urlsafe(24), time.time() + days * 86400),
        )
        return token

    def session(self, token):
        if not token:
            return None
        return self._one(
            "SELECT s.csrf, u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>?",
            (_token_hash(token), time.time()),
        )

    def delete_session(self, token):
        self._run("DELETE FROM sessions WHERE token_hash=?", (_token_hash(token),))

    # sites -----------------------------------------------------------------
    def add_site(self, user_id, name, url, keyword, interval):
        cur = self._run(
            "INSERT INTO sites (user_id, name, url, keyword, interval, next_check, created) VALUES (?,?,?,?,?,?,?)",
            (user_id, name, url, keyword, interval, 0, time.time()),
        )
        return cur.lastrowid

    def site(self, site_id, user_id=None):
        if user_id is None:
            return self._one("SELECT * FROM sites WHERE id=?", (site_id,))
        return self._one("SELECT * FROM sites WHERE id=? AND user_id=?", (site_id, user_id))

    def sites_for(self, user_id):
        return self._all("SELECT * FROM sites WHERE user_id=? ORDER BY name COLLATE NOCASE", (user_id,))

    def count_sites(self, user_id):
        return self._one("SELECT COUNT(*) n FROM sites WHERE user_id=?", (user_id,))["n"]

    def delete_site(self, site_id, user_id):
        self._run("DELETE FROM sites WHERE id=? AND user_id=?", (site_id, user_id))

    def set_paused(self, site_id, user_id, paused):
        self._run("UPDATE sites SET paused=?, next_check=0 WHERE id=? AND user_id=?", (int(paused), site_id, user_id))
        if paused:  # a paused site should not stay "down"
            self._run("UPDATE incidents SET ended=? WHERE site_id=? AND ended IS NULL", (time.time(), site_id))

    def due_sites(self, now):
        return self._all("SELECT * FROM sites WHERE paused=0 AND next_check<=? ORDER BY next_check", (now,))

    def schedule(self, site_id, next_check):
        self._run("UPDATE sites SET next_check=? WHERE id=?", (next_check, site_id))

    def https_sites(self):
        return self._all("SELECT * FROM sites WHERE paused=0 AND url LIKE 'https://%'")

    # contacts --------------------------------------------------------------
    def add_contact(self, user_id, channel, target, label):
        self._run(
            "INSERT OR IGNORE INTO contacts (user_id, channel, target, label, created) VALUES (?,?,?,?,?)",
            (user_id, channel, target, label, time.time()),
        )

    def contacts_for(self, user_id):
        return self._all("SELECT * FROM contacts WHERE user_id=? ORDER BY channel, created", (user_id,))

    def contact(self, contact_id, user_id):
        return self._one("SELECT * FROM contacts WHERE id=? AND user_id=?", (contact_id, user_id))

    def delete_contact(self, contact_id, user_id):
        self._run("DELETE FROM contacts WHERE id=? AND user_id=?", (contact_id, user_id))

    # checks and incidents --------------------------------------------------
    def record_check(self, site_id, res):
        self._run(
            "INSERT INTO checks (site_id, ts, ok, status_code, response_ms, error) VALUES (?,?,?,?,?,?)",
            (site_id, res.ts, int(res.ok), res.status_code, res.response_ms, res.error),
        )

    def last_check(self, site_id):
        return self._one("SELECT * FROM checks WHERE site_id=? ORDER BY ts DESC LIMIT 1", (site_id,))

    def open_incident(self, site_id):
        return self._one(
            "SELECT * FROM incidents WHERE site_id=? AND ended IS NULL ORDER BY started DESC LIMIT 1", (site_id,)
        )

    def start_incident(self, site_id, ts, reason):
        self._run("INSERT INTO incidents (site_id, started, reason) VALUES (?,?,?)", (site_id, ts, reason))

    def end_incident(self, incident_id, ts):
        self._run("UPDATE incidents SET ended=? WHERE id=?", (ts, incident_id))

    def uptime(self, site_id, since):
        row = self._one(
            "SELECT COUNT(*) n, SUM(ok) up, AVG(CASE WHEN ok THEN response_ms END) ms "
            "FROM checks WHERE site_id=? AND ts>=?", (site_id, since)
        )
        if not row["n"]:
            return None, None
        return 100.0 * row["up"] / row["n"], row["ms"]

    def response_series(self, site_ids, since, buckets=24):
        """Average response time per bucket across the given sites (for the chart)."""
        if not site_ids:
            return []
        now = time.time()
        width = (now - since) / buckets
        marks = ",".join("?" * len(site_ids))
        rows = self._all(
            f"SELECT CAST((ts-?)/? AS INTEGER) b, AVG(response_ms) ms FROM checks "
            f"WHERE ok=1 AND ts>=? AND site_id IN ({marks}) GROUP BY b ORDER BY b",
            (since, width, since, *site_ids),
        )
        by = {r["b"]: r["ms"] for r in rows}
        return [by.get(i) for i in range(buckets)]

    def incidents_for(self, user_id, limit=20):
        return self._all(
            "SELECT i.*, s.name site_name, s.url site_url FROM incidents i JOIN sites s ON s.id=i.site_id "
            "WHERE s.user_id=? ORDER BY i.started DESC LIMIT ?", (user_id, limit)
        )

    def ssl_status(self, site_id):
        return self._one("SELECT * FROM ssl_status WHERE site_id=?", (site_id,))

    def set_ssl(self, site_id, expires, error, last_warned=None):
        prev = self.ssl_status(site_id)
        warned = last_warned or (prev["last_warned"] if prev else None)
        self._run(
            "INSERT INTO ssl_status (site_id, expires, error, checked, last_warned) VALUES (?,?,?,?,?) "
            "ON CONFLICT(site_id) DO UPDATE SET expires=excluded.expires, error=excluded.error, "
            "checked=excluded.checked, last_warned=excluded.last_warned",
            (site_id, expires, error, time.time(), warned),
        )

    def prune(self, keep_days):
        cur = self._run("DELETE FROM checks WHERE ts<?", (time.time() - keep_days * 86400,))
        self._run("DELETE FROM sessions WHERE expires<?", (time.time(),))
        return cur.rowcount
