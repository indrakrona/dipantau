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
    channel TEXT NOT NULL CHECK (channel IN ('email', 'telegram', 'whatsapp')),
    target TEXT NOT NULL,
    label TEXT,
    created REAL NOT NULL,
    last_status TEXT,
    last_error TEXT,
    last_status_at REAL,
    UNIQUE (user_id, channel, target)
);
CREATE TABLE IF NOT EXISTS wa_messages (
    message_id TEXT PRIMARY KEY,
    contact_id INTEGER REFERENCES contacts(id) ON DELETE CASCADE,
    created REAL NOT NULL,
    status TEXT NOT NULL,
    error TEXT,
    updated REAL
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
-- One row per website per day (Jakarta time), kept after raw checks are pruned, for performance reports.
CREATE TABLE IF NOT EXISTS site_daily (
    site_id INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    day TEXT NOT NULL,                      -- YYYY-MM-DD, Asia/Jakarta
    monitored_s INTEGER NOT NULL,           -- seconds the website was being watched that day
    down_s INTEGER NOT NULL,                -- seconds inside an incident
    incidents INTEGER NOT NULL,             -- incidents that started that day
    checks INTEGER NOT NULL,
    failed INTEGER NOT NULL,
    ms_avg REAL, ms_p95 REAL, ms_max REAL,  -- response time of successful checks
    ms_n INTEGER NOT NULL DEFAULT 0,
    computed REAL NOT NULL,
    PRIMARY KEY (site_id, day)
);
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
CREATE TABLE IF NOT EXISTS subscriptions (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    plan TEXT NOT NULL,                 -- trial | basic | business | managed
    period_end REAL,                    -- end of trial or paid period; NULL = no expiry (managed/free)
    next_plan TEXT,                     -- plan to use for the next renewal invoice (scheduled downgrade)
    custom_price INTEGER,               -- managed plans: monthly price in Rupiah
    updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY,
    number TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan TEXT NOT NULL,
    kind TEXT NOT NULL,                 -- new | renewal | upgrade
    months INTEGER NOT NULL DEFAULT 1,
    amount INTEGER NOT NULL,            -- list price for the period
    discount INTEGER NOT NULL DEFAULT 0,-- credit for unused days on an upgrade
    unique_code INTEGER NOT NULL,       -- added to the total so a transfer can be matched
    total INTEGER NOT NULL,
    method TEXT NOT NULL DEFAULT 'bank_transfer',
    status TEXT NOT NULL,               -- open | review | paid | rejected | void
    created REAL NOT NULL,
    due REAL NOT NULL,
    proof_file TEXT, proof_sender TEXT, proof_bank TEXT, proof_note TEXT, proof_at REAL,
    review_note TEXT, reviewed_by INTEGER, paid_at REAL,
    period_start REAL, period_end REAL,
    gateway_ref TEXT                    -- reserved for Midtrans order/transaction id
);
CREATE INDEX IF NOT EXISTS idx_invoices_user ON invoices(user_id, created);
CREATE TABLE IF NOT EXISTS notices (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    sent REAL NOT NULL,
    PRIMARY KEY (user_id, key)
);
CREATE TABLE IF NOT EXISTS referrals (
    id INTEGER PRIMARY KEY,
    referrer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    referee_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    created REAL NOT NULL,
    activated_at REAL,                  -- referee's first website answered a check
    paid_at REAL,                       -- referee paid a first invoice
    sites_awarded INTEGER NOT NULL DEFAULT 0,
    credit_awarded INTEGER NOT NULL DEFAULT 0,
    source TEXT                         -- link | code
);
CREATE INDEX IF NOT EXISTS idx_referrals_referrer ON referrals(referrer_id, created);
-- revenue share: one row per paid invoice of a referred account
CREATE TABLE IF NOT EXISTS referral_earnings (
    id INTEGER PRIMARY KEY,
    referrer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    referee_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    invoice_id INTEGER NOT NULL UNIQUE REFERENCES invoices(id) ON DELETE CASCADE,
    base INTEGER NOT NULL,              -- what the customer paid, without PPN and the unique code
    pct REAL NOT NULL,
    amount INTEGER NOT NULL,
    created REAL NOT NULL,
    available_at REAL NOT NULL,         -- end of the hold period
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | requested | paid | void
    payout_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_earnings_referrer ON referral_earnings(referrer_id, status);
CREATE TABLE IF NOT EXISTS referral_payouts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    gross INTEGER NOT NULL,
    tax INTEGER NOT NULL DEFAULT 0,
    net INTEGER NOT NULL,
    bank TEXT NOT NULL, holder TEXT NOT NULL, account TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'requested',  -- requested | paid | rejected
    created REAL NOT NULL,
    decided_at REAL, decided_by TEXT, reference TEXT, note TEXT
);
CREATE INDEX IF NOT EXISTS idx_payouts_status ON referral_payouts(status, created);
-- people who registered for the referral programme and accepted its terms
CREATE TABLE IF NOT EXISTS referral_partners (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'active',   -- active | suspended
    joined REAL NOT NULL,
    terms_version INTEGER NOT NULL,
    accepted_at REAL NOT NULL,
    accepted_ip TEXT,                         -- hashed
    kind TEXT NOT NULL DEFAULT 'individual',  -- individual | company
    full_name TEXT NOT NULL, phone TEXT NOT NULL, city TEXT, company TEXT, npwp TEXT,
    channels TEXT, website TEXT, note TEXT
);
CREATE TABLE IF NOT EXISTS email_sends (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key TEXT NOT NULL,                  -- lifecycle e-mail id, e.g. welcome
    lang TEXT,
    sent REAL NOT NULL,
    ok INTEGER NOT NULL DEFAULT 1,
    error TEXT,
    clicked_at REAL,
    clicks INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_email_sends ON email_sends(key, sent);
CREATE TABLE IF NOT EXISTS px_events (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,                 -- CompleteRegistration, StartTrial, SiteActivated, Subscribe
    event_id TEXT NOT NULL UNIQUE,      -- shared by browser pixel and Conversions API (deduplication)
    value INTEGER,                      -- IDR, for StartTrial / Subscribe
    url TEXT,
    created REAL NOT NULL,
    browser_sent REAL,
    server_sent REAL,
    server_tries INTEGER NOT NULL DEFAULT 0,
    server_error TEXT
);
CREATE INDEX IF NOT EXISTS idx_px_user ON px_events(user_id, name);
-- MCP usage log for the admin "AI agents" page: which account, which app, which tool. Arguments are never stored.
CREATE TABLE IF NOT EXISTS mcp_calls (
    id INTEGER PRIMARY KEY,
    ts REAL NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    cred TEXT NOT NULL,                     -- 'oauth:<grant id>' | 'key:<key id>'
    client TEXT NOT NULL,                   -- app name: OAuth client name, or guessed from the request for API keys
    tool TEXT NOT NULL,                     -- tool name, or '(connect)' / '(list)'
    ok INTEGER NOT NULL DEFAULT 1,
    ms INTEGER
);
CREATE INDEX IF NOT EXISTS idx_mcp_calls_ts ON mcp_calls(ts);
CREATE INDEX IF NOT EXISTS idx_mcp_calls_user ON mcp_calls(user_id, ts);
CREATE TABLE IF NOT EXISTS ga_events (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,                 -- sign_up, start_trial, site_activated, purchase
    params TEXT,
    created REAL NOT NULL,
    sent REAL
);
CREATE INDEX IF NOT EXISTS idx_ga_user ON ga_events(user_id, sent);
CREATE TABLE IF NOT EXISTS send_counts (
    user_id INTEGER NOT NULL,
    day TEXT NOT NULL,                  -- Jakarta date
    kind TEXT NOT NULL,                 -- wa, test, hit:wa, hit:test
    n INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day, kind)
);
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS consent_log (
    id INTEGER PRIMARY KEY,
    ts REAL NOT NULL,
    choice TEXT NOT NULL,
    analytics INTEGER NOT NULL DEFAULT 0,
    marketing INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 1,
    ip_hash TEXT,
    user_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_consent_ts ON consent_log(ts);
CREATE TABLE IF NOT EXISTS admin_log (
    id INTEGER PRIMARY KEY,
    admin_id INTEGER,
    action TEXT NOT NULL,
    target TEXT,
    detail TEXT,
    ts REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_admin_log_ts ON admin_log(ts);
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    lang TEXT NOT NULL DEFAULT 'id',
    title TEXT NOT NULL,
    excerpt TEXT,
    key_points TEXT,
    body TEXT NOT NULL DEFAULT '',
    cover TEXT, cover_alt TEXT,
    category TEXT, tags TEXT, author TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    featured INTEGER NOT NULL DEFAULT 0,
    seo_title TEXT, seo_desc TEXT,
    views INTEGER NOT NULL DEFAULT 0,
    published_at REAL, created REAL NOT NULL, updated REAL
);
CREATE INDEX IF NOT EXISTS idx_articles_pub ON articles(status, published_at);
CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    title TEXT, alt_id TEXT, alt_en TEXT,
    width INTEGER, height INTEGER, bytes INTEGER, mime TEXT,
    user_id INTEGER, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS contact_messages (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT, company TEXT, topic TEXT,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',      -- new | read | done
    ip TEXT, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS people (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    created REAL NOT NULL
);
-- promo codes the admin hands out, and which account used which (one use per account)
CREATE TABLE IF NOT EXISTS promo_codes (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,                     -- percent | fixed (Rupiah off)
    value INTEGER NOT NULL,
    plans TEXT NOT NULL DEFAULT '',         -- comma list; empty = every paid plan
    cycles TEXT NOT NULL DEFAULT '',        -- comma list; empty = monthly and yearly
    starts REAL, ends REAL,
    max_uses INTEGER NOT NULL DEFAULT 0,    -- accounts that may use it; 0 = unlimited
    uses INTEGER NOT NULL DEFAULT 0,
    duration INTEGER NOT NULL DEFAULT 1,    -- invoices it applies to per account; 0 = every invoice
    active INTEGER NOT NULL DEFAULT 1,
    note TEXT,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS promo_redemptions (
    promo_id INTEGER NOT NULL REFERENCES promo_codes(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ts REAL NOT NULL,
    PRIMARY KEY (promo_id, user_id)
);
-- what happened during an incident: detection, each alert per channel (with delivery counts), reminders, recovery
CREATE TABLE IF NOT EXISTS incident_events (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
    ts REAL NOT NULL,
    kind TEXT NOT NULL,                     -- down | flap | alert | reminder | up | ack | note
    channel TEXT,
    detail TEXT,
    ok INTEGER NOT NULL DEFAULT 0,
    failed INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_incident_events ON incident_events(incident_id, ts);
-- in-app (dashboard) notifications: every outage, recovery and SSL warning, read or unread
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    site_id INTEGER REFERENCES sites(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,                     -- down | up | ssl | still_down
    text TEXT NOT NULL,
    created REAL NOT NULL,
    read REAL
);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, read, created);
-- MCP access for AI agents: personal API keys and OAuth (clients, one-time codes, grants with tokens)
CREATE TABLE IF NOT EXISTS api_keys (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    prefix TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    scope TEXT NOT NULL,                    -- 'read' | 'read write'
    created REAL NOT NULL,
    last_used REAL,
    revoked REAL
);
CREATE TABLE IF NOT EXISTS oauth_clients (
    client_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    redirect_uris TEXT NOT NULL,            -- JSON list
    kind TEXT NOT NULL,                     -- 'dcr' (registered here) | 'cimd' (metadata document URL)
    created REAL NOT NULL,
    fetched REAL
);
CREATE TABLE IF NOT EXISTS oauth_codes (
    code_hash TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    redirect_uri TEXT NOT NULL,
    challenge TEXT NOT NULL,
    scope TEXT NOT NULL,
    resource TEXT NOT NULL,
    expires REAL NOT NULL,
    used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS oauth_grants (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_id TEXT NOT NULL,
    client_name TEXT NOT NULL,
    scope TEXT NOT NULL,
    resource TEXT NOT NULL,
    access_hash TEXT UNIQUE,
    access_expires REAL,
    refresh_hash TEXT UNIQUE,
    refresh_expires REAL,
    prev_refresh_hash TEXT,
    created REAL NOT NULL,
    last_used REAL,
    revoked REAL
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
        self._migrate_contacts()
        self.db.executescript(SCHEMA)
        cols = {r["name"] for r in self.db.execute("PRAGMA table_info(users)")}
        if "disabled" not in cols:
            self.db.execute("ALTER TABLE users ADD COLUMN disabled INTEGER NOT NULL DEFAULT 0")
        if "last_login" not in cols:
            self.db.execute("ALTER TABLE users ADD COLUMN last_login REAL")
        self.db.commit()
        self._migrate_subscriptions()
        self._backfill_subscriptions()
        self._migrate_people()
        self._migrate_articles()
        self._migrate_escalation()
        self._migrate_growth()
        if not self._one("SELECT 1 FROM app_settings WHERE key='mig_basic_60'"):
            # Basic moved from 5-minute to 1-minute checks: existing Basic sites follow.
            self.db.execute("UPDATE sites SET interval=60 WHERE interval=300 AND user_id IN "
                            "(SELECT user_id FROM subscriptions WHERE plan='basic')")
            self.db.execute("INSERT INTO app_settings (key, value) VALUES ('mig_basic_60', '1')")
            self.db.commit()

    def _migrate_subscriptions(self):
        """Columns for plan-at-sign-up, monthly/yearly cycles and Managed limits; old 'trial' rows become a
        Business trial (what they had before)."""
        cols = {r["name"] for r in self.db.execute("PRAGMA table_info(subscriptions)")}
        for col, ddl in (("cycle", "TEXT NOT NULL DEFAULT 'monthly'"), ("on_trial", "INTEGER NOT NULL DEFAULT 0"),
                         ("period_start", "REAL"), ("next_cycle", "TEXT"), ("custom_sites", "INTEGER"),
                         ("custom_contacts", "INTEGER")):
            if col not in cols:
                self.db.execute(f"ALTER TABLE subscriptions ADD COLUMN {col} {ddl}")
        self.db.execute("UPDATE subscriptions SET plan='business', on_trial=1 WHERE plan='trial'")
        self.db.commit()

    def _backfill_subscriptions(self, plan="business", cycle="monthly"):
        """Every account needs a subscription row: admins get Managed with no expiry, others a trial on `plan`."""
        from . import billing
        now = time.time()
        for u in self._all("SELECT id, is_admin FROM users WHERE id NOT IN (SELECT user_id FROM subscriptions)"):
            if u["is_admin"]:
                self.db.execute("INSERT INTO subscriptions (user_id, plan, period_end, updated) VALUES (?,?,NULL,?)",
                                (u["id"], "managed", now))
            elif plan == "free":
                self.db.execute("INSERT INTO subscriptions (user_id, plan, cycle, on_trial, period_end, updated) "
                                "VALUES (?,?,?,0,NULL,?)", (u["id"], "free", "monthly", now))
            else:
                self.db.execute("INSERT INTO subscriptions (user_id, plan, cycle, on_trial, period_end, updated) "
                                "VALUES (?,?,?,1,?,?)", (u["id"], plan, cycle, now + billing.TRIAL_DAYS * 86400, now))
                self.db.execute("UPDATE subscriptions SET trial_used=1 WHERE user_id=?", (u["id"],))
        self.db.commit()

    ARTICLE_EN = ("title_en", "excerpt_en", "key_points_en", "body_en", "cover_alt_en", "seo_title_en", "seo_desc_en")

    def _migrate_articles(self):
        """Articles hold both languages: the plain columns are Bahasa Indonesia, *_en the English version.
        Older single-language English articles move into the English columns."""
        have = {r[1] for r in self.db.execute("PRAGMA table_info(articles)")}
        if "title_en" in have:
            return
        for col in self.ARTICLE_EN:
            self.db.execute(f"ALTER TABLE articles ADD COLUMN {col} TEXT")
        self.db.execute("""UPDATE articles SET title_en=title, excerpt_en=excerpt, key_points_en=key_points, body_en=body,
                           cover_alt_en=cover_alt, seo_title_en=seo_title, seo_desc_en=seo_desc,
                           title='', excerpt=NULL, key_points=NULL, body='', cover_alt=NULL, seo_title=NULL, seo_desc=NULL
                           WHERE lang='en'""")
        self.db.execute("UPDATE articles SET lang='id'")
        self.db.commit()

    def _migrate_escalation(self):
        """Alert escalation: which channels an incident already reached, critical sites, per-account ladder,
        per-person channel routing."""
        for table, col, ddl in (("incidents", "sent", "TEXT NOT NULL DEFAULT ''"), ("incidents", "last_reminder", "REAL"),
                                ("sites", "critical", "INTEGER NOT NULL DEFAULT 0"), ("users", "alert_prefs", "TEXT"),
                                ("people", "channels_off", "TEXT NOT NULL DEFAULT ''"),
                                ("users", "kyc", "TEXT"), ("incidents", "acked_at", "REAL"),
                                ("incidents", "acked_by", "TEXT"), ("incidents", "note", "TEXT"),
                                ("subscriptions", "promo_code", "TEXT"), ("subscriptions", "promo_left", "INTEGER NOT NULL DEFAULT 0"),
                                ("invoices", "promo_code", "TEXT"), ("invoices", "promo_amount", "INTEGER NOT NULL DEFAULT 0"),
                                ("invoices", "promo_label", "TEXT"),
                                ("invoices", "vat_amount", "INTEGER NOT NULL DEFAULT 0"), ("invoices", "vat_rate", "REAL NOT NULL DEFAULT 0"),
                                ("invoices", "vat_base", "INTEGER NOT NULL DEFAULT 0"), ("invoices", "vat_dpp", "TEXT")):
            if col not in {r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")}:
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
                if table == "incidents" and col == "sent":
                    # outages already open were alerted on every channel by the old engine
                    self.db.execute("UPDATE incidents SET sent='telegram,email,whatsapp' WHERE ended IS NULL")
        self.db.commit()

    def _migrate_growth(self):
        """Free plan, referrals and lifecycle e-mails."""
        added = set()
        for table, col, ddl in (("subscriptions", "bonus_sites", "INTEGER NOT NULL DEFAULT 0"),
                                ("subscriptions", "credit", "INTEGER NOT NULL DEFAULT 0"),
                                ("subscriptions", "trial_used", "INTEGER NOT NULL DEFAULT 0"),
                                ("users", "ref_code", "TEXT"), ("users", "referred_by", "INTEGER"),
                                ("users", "email_optout", "INTEGER NOT NULL DEFAULT 0"),
                                ("invoices", "credit_amount", "INTEGER NOT NULL DEFAULT 0"),
                                ("users", "payout", "TEXT"),
                                ("users", "px_consent", "INTEGER NOT NULL DEFAULT 0"), ("users", "ga_consent", "INTEGER NOT NULL DEFAULT 0"), ("users", "alert_lang", "TEXT"), ("users", "email_verified_at", "REAL"), ("users", "px_fbp", "TEXT"),
                                ("users", "px_fbc", "TEXT"), ("users", "px_ip", "TEXT"), ("users", "px_ua", "TEXT")):
            if col not in {r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")}:
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
                added.add(col)
        if "email_verified_at" in added:  # accounts made before e-mail verification existed count as verified
            self.db.execute("UPDATE users SET email_verified_at=created")
        if "trial_used" in added:  # everyone before the Free plan already had their trial
            self.db.execute("UPDATE subscriptions SET trial_used=1")
        self.db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_ref ON users(ref_code)")
        self.db.commit()

    def _migrate_people(self):
        """Contacts belong to a person (one WhatsApp, one e-mail, one Telegram each). Older contacts are grouped
        into people by their label; a label with two numbers on the same channel becomes two people."""
        cols = {r["name"] for r in self.db.execute("PRAGMA table_info(contacts)")}
        if "person_id" not in cols:
            self.db.execute("ALTER TABLE contacts ADD COLUMN person_id INTEGER REFERENCES people(id) ON DELETE CASCADE")
        groups = {}
        for c in self._all("SELECT * FROM contacts WHERE person_id IS NULL ORDER BY created, id"):
            name = (c["label"] or "").strip()
            people = groups.setdefault((c["user_id"], name.lower()), []) if name else []
            person = next((p for p in people if c["channel"] not in p["channels"]), None)
            if person is None:
                pid = self.db.execute("INSERT INTO people (user_id, name, created) VALUES (?,?,?)",
                                      (c["user_id"], name or ("+" + c["target"] if c["channel"] == "whatsapp" else c["target"]),
                                       c["created"])).lastrowid
                person = {"id": pid, "channels": set()}
                if name:
                    people.append(person)
            person["channels"].add(c["channel"])
            self.db.execute("UPDATE contacts SET person_id=? WHERE id=?", (person["id"], c["id"]))
        self.db.commit()

    def _migrate_contacts(self):
        """Databases created before WhatsApp support: widen the channel check, add status columns."""
        row = self.db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='contacts'").fetchone()
        if not row or "whatsapp" in row["sql"]:
            return
        self.db.execute("PRAGMA foreign_keys=OFF")
        self.db.executescript("""
            ALTER TABLE contacts RENAME TO contacts_old;
            CREATE TABLE contacts (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                channel TEXT NOT NULL CHECK (channel IN ('email', 'telegram', 'whatsapp')),
                target TEXT NOT NULL,
                label TEXT,
                created REAL NOT NULL,
                last_status TEXT,
                last_error TEXT,
                last_status_at REAL,
                UNIQUE (user_id, channel, target)
            );
            INSERT INTO contacts (id, user_id, channel, target, label, created)
                SELECT id, user_id, channel, target, label, created FROM contacts_old;
            DROP TABLE contacts_old;
        """)
        self.db.execute("PRAGMA foreign_keys=ON")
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
    def create_user(self, email, name, company, password, lang, is_admin=False, plan="business", cycle="monthly", verified=True):
        cur = self._run(
            "INSERT INTO users (email, name, company, password_hash, lang, is_admin, created, email_verified_at) VALUES (?,?,?,?,?,?,?,?)",
            (email.lower(), name, company, hash_password(password), lang, int(is_admin), time.time(), time.time() if verified else None),
        )
        self._backfill_subscriptions(plan, cycle)
        return cur.lastrowid

    def set_admins(self, emails):
        """Grant admin to the configured e-mail addresses (ADMIN_EMAILS); admins run on Managed with no expiry."""
        for email in emails:
            u = self.user_by_email(email)
            if u and not u["is_admin"]:
                self.make_admin(u["id"])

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
            "SELECT s.csrf, u.* FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE s.token_hash=? AND s.expires>? AND u.disabled=0",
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

    def update_site(self, site_id, user_id, name, keyword, interval):
        self._run("UPDATE sites SET name=?, keyword=?, interval=?, next_check=0 WHERE id=? AND user_id=?",
                  (name, keyword, interval, site_id, user_id))

    def recent_checks(self, site_id, limit=20):
        return self._all("SELECT * FROM checks WHERE site_id=? ORDER BY ts DESC LIMIT ?", (site_id, limit))

    def incidents_for_site(self, site_id, limit=20):
        return self._all("SELECT * FROM incidents WHERE site_id=? ORDER BY started DESC LIMIT ?", (site_id, limit))

    def set_paused(self, site_id, user_id, paused):
        self._run("UPDATE sites SET paused=?, next_check=0 WHERE id=? AND user_id=?", (int(paused), site_id, user_id))
        if paused:  # a paused site should not stay "down"
            self._run("UPDATE incidents SET ended=? WHERE site_id=? AND ended IS NULL", (time.time(), site_id))

    def due_sites(self, now, grace):
        """Sites to check now. Accounts past their period plus the grace window are skipped (monitoring paused)."""
        return self._all(
            "SELECT s.*, b.plan AS plan FROM sites s JOIN subscriptions b ON b.user_id = s.user_id "
            "JOIN users u ON u.id = s.user_id "
            "WHERE s.paused=0 AND u.disabled=0 AND s.next_check<=? AND (b.period_end IS NULL OR b.period_end + ? >= ?) "
            "ORDER BY s.next_check", (now, grace, now))

    def schedule(self, site_id, next_check):
        self._run("UPDATE sites SET next_check=? WHERE id=?", (next_check, site_id))

    def https_sites(self, now=None, grace=0):
        now = now or time.time()
        return self._all(
            "SELECT s.* FROM sites s JOIN subscriptions b ON b.user_id = s.user_id JOIN users u ON u.id = s.user_id "
            "WHERE s.paused=0 AND u.disabled=0 AND s.url LIKE 'https://%' AND (b.period_end IS NULL OR b.period_end + ? >= ?)",
            (grace, now))

    # people and their contact channels -----------------------------------
    def people_for(self, user_id):
        """People in creation order, each with a dict of their channels (whatsapp/email/telegram -> contact row)."""
        people = [dict(p) | {"channels": {}} for p in
                  self._all("SELECT * FROM people WHERE user_id=? ORDER BY id", (user_id,))]
        by_id = {p["id"]: p for p in people}
        for c in self._all("SELECT * FROM contacts WHERE user_id=?", (user_id,)):
            if c["person_id"] in by_id:
                by_id[c["person_id"]]["channels"][c["channel"]] = dict(c)
        return people

    def count_people(self, user_id):
        return self._one("SELECT COUNT(*) FROM people WHERE user_id=?", (user_id,))[0]

    def person(self, person_id, user_id):
        return self._one("SELECT * FROM people WHERE id=? AND user_id=?", (person_id, user_id))

    def add_person(self, user_id, name):
        return self._run("INSERT INTO people (user_id, name, created) VALUES (?,?,?)", (user_id, name, time.time())).lastrowid

    def rename_person(self, person_id, name):
        self._run("UPDATE people SET name=? WHERE id=?", (name, person_id))

    def delete_person(self, person_id, user_id):
        self._run("DELETE FROM contacts WHERE person_id=? AND user_id=?", (person_id, user_id))
        self._run("DELETE FROM people WHERE id=? AND user_id=?", (person_id, user_id))

    def target_taken(self, user_id, channel, target, person_id=None):
        row = self._one("SELECT person_id FROM contacts WHERE user_id=? AND channel=? AND target=?", (user_id, channel, target))
        return bool(row) and row["person_id"] != person_id

    def set_person_channel(self, user_id, person_id, channel, target):
        """One contact per channel per person: add, change (resets its delivery status) or remove (empty target)."""
        cur = self._one("SELECT * FROM contacts WHERE person_id=? AND channel=?", (person_id, channel))
        if not target:
            if cur:
                self._run("DELETE FROM contacts WHERE id=?", (cur["id"],))
        elif not cur:
            self._run("INSERT INTO contacts (user_id, person_id, channel, target, created) VALUES (?,?,?,?,?)",
                      (user_id, person_id, channel, target, time.time()))
        elif cur["target"] != target:
            self._run("UPDATE contacts SET target=?, last_status=NULL, last_error=NULL, last_status_at=NULL WHERE id=?",
                      (target, cur["id"]))

    def alert_contacts(self, user_id, max_people):
        """Every channel of the first `max_people` people (oldest first): who gets an alert under the plan.
        channels_off is the person's routing (Managed): channels they don't want alerts on."""
        return self._all("SELECT c.*, p.channels_off FROM contacts c JOIN people p ON p.id = c.person_id WHERE c.person_id IN "
                         "(SELECT id FROM people WHERE user_id=? ORDER BY id LIMIT ?)", (user_id, max_people))

    def set_person_channels_off(self, person_id, user_id, channels):
        self._run("UPDATE people SET channels_off=? WHERE id=? AND user_id=?", (",".join(sorted(channels)), person_id, user_id))

    def contacts_for(self, user_id):
        return self._all("SELECT c.*, p.name AS person_name FROM contacts c LEFT JOIN people p ON p.id = c.person_id "
                         "WHERE c.user_id=? ORDER BY c.person_id, c.channel", (user_id,))

    def contact(self, contact_id, user_id):
        return self._one("SELECT * FROM contacts WHERE id=? AND user_id=?", (contact_id, user_id))

    def set_contact_status(self, contact_id, status, error=None):
        self._run("UPDATE contacts SET last_status=?, last_error=?, last_status_at=? WHERE id=?",
                  (status, error, time.time(), contact_id))

    def record_wa_message(self, message_id, contact_id):
        self._run("INSERT OR REPLACE INTO wa_messages (message_id, contact_id, created, status, updated) VALUES (?,?,?,?,?)",
                  (message_id, contact_id, time.time(), "sent", time.time()))
        self.set_contact_status(contact_id, "sent")

    def update_wa_status(self, message_id, status, error=None):
        """Apply a delivery event from the webhook. Never move a message backwards (read -> delivered)."""
        order = {"sent": 1, "delivered": 2, "read": 3, "failed": 4}
        row = self._one("SELECT * FROM wa_messages WHERE message_id=?", (message_id,))
        if not row:
            return False
        if status != "failed" and order.get(status, 0) <= order.get(row["status"], 0):
            return True
        self._run("UPDATE wa_messages SET status=?, error=?, updated=? WHERE message_id=?",
                  (status, error, time.time(), message_id))
        if row["contact_id"]:
            self.set_contact_status(row["contact_id"], status, error)
        return True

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

    def last_incident(self, site_id):
        return self._one("SELECT * FROM incidents WHERE site_id=? ORDER BY started DESC LIMIT 1", (site_id,))

    def reopen_incident(self, incident_id):
        self._run("UPDATE incidents SET ended=NULL WHERE id=?", (incident_id,))

    def add_incident_event(self, incident_id, kind, ts=None, channel=None, detail=None, ok=0, failed=0):
        self._run("INSERT INTO incident_events (incident_id, ts, kind, channel, detail, ok, failed) VALUES (?,?,?,?,?,?,?)",
                  (incident_id, ts or time.time(), kind, channel, detail, ok, failed))

    def incident_events(self, incident_id):
        return self._all("SELECT * FROM incident_events WHERE incident_id=? ORDER BY ts, id", (incident_id,))

    def incident_for(self, incident_id, user_id):
        return self._one("SELECT i.*, s.name site_name, s.url site_url, s.interval site_interval, s.id site_id "
                         "FROM incidents i JOIN sites s ON s.id=i.site_id WHERE i.id=? AND s.user_id=?", (incident_id, user_id))

    # performance reports -------------------------------------------------
    def daily_rows(self, site_ids, first_day, last_day):
        if not site_ids:
            return []
        q = ",".join("?" * len(site_ids))
        return self._all(f"SELECT * FROM site_daily WHERE site_id IN ({q}) AND day>=? AND day<=? ORDER BY day",
                         (*site_ids, first_day, last_day))

    def daily_missing(self, site_ids, days):
        """Days (of the list) that lack a row for at least one of the websites."""
        if not site_ids or not days:
            return []
        q = ",".join("?" * len(site_ids))
        have = {r["day"]: r["n"] for r in self._all(
            f"SELECT day, COUNT(*) n FROM site_daily WHERE site_id IN ({q}) AND day>=? AND day<=? GROUP BY day",
            (*site_ids, min(days), max(days)))}
        return [d for d in days if have.get(d, 0) < len(site_ids)]

    def day_checks(self, site_ids, start, end):
        if not site_ids:
            return []
        q = ",".join("?" * len(site_ids))
        return self._all(f"SELECT site_id, ts, ok, response_ms FROM checks WHERE site_id IN ({q}) AND ts>=? AND ts<? ORDER BY ts",
                         (*site_ids, start, end))

    def incidents_overlapping(self, site_ids, start, end):
        if not site_ids:
            return []
        q = ",".join("?" * len(site_ids))
        return self._all(f"SELECT * FROM incidents WHERE site_id IN ({q}) AND started<? AND (ended IS NULL OR ended>?) ORDER BY started",
                         (*site_ids, end, start))

    def save_daily(self, rows):
        with self.db:
            for r in rows:
                self.db.execute(
                    "INSERT INTO site_daily (site_id, day, monitored_s, down_s, incidents, checks, failed, ms_avg, ms_p95, ms_max, ms_n, computed) "
                    "VALUES (:site_id,:day,:monitored_s,:down_s,:incidents,:checks,:failed,:ms_avg,:ms_p95,:ms_max,:ms_n,:computed) "
                    "ON CONFLICT(site_id, day) DO UPDATE SET monitored_s=excluded.monitored_s, down_s=excluded.down_s, "
                    "incidents=excluded.incidents, checks=excluded.checks, failed=excluded.failed, ms_avg=excluded.ms_avg, "
                    "ms_p95=excluded.ms_p95, ms_max=excluded.ms_max, ms_n=excluded.ms_n, computed=excluded.computed", r)

    def all_sites(self):
        return self._all("SELECT * FROM sites ORDER BY id")

    def checks_between(self, site_id, start, end, limit=500):
        return self._all("SELECT * FROM checks WHERE site_id=? AND ts>=? AND ts<=? ORDER BY ts LIMIT ?",
                         (site_id, start, end, limit))

    def avg_response(self, site_id, start, end):
        r = self._one("SELECT AVG(response_ms) a, COUNT(*) n FROM checks WHERE site_id=? AND ok=1 AND ts>=? AND ts<?",
                      (site_id, start, end))
        return r["a"] if r and r["n"] else None

    def downtime_since(self, site_id, since):
        """Seconds of incident time on one site since `since` (ongoing incidents count up to now)."""
        now = time.time()
        rows = self._all("SELECT started, ended FROM incidents WHERE site_id=? AND (ended IS NULL OR ended>?)", (site_id, since))
        return sum(max(0, (r["ended"] or now) - max(r["started"], since)) for r in rows)

    def ack_incident(self, incident_id, who):
        self._run("UPDATE incidents SET acked_at=?, acked_by=? WHERE id=? AND acked_at IS NULL", (time.time(), who, incident_id))

    def set_incident_note(self, incident_id, note):
        self._run("UPDATE incidents SET note=? WHERE id=?", (note or None, incident_id))

    def set_incident_sent(self, incident_id, channels):
        self._run("UPDATE incidents SET sent=? WHERE id=?", (",".join(sorted(channels)), incident_id))

    def set_incident_reminded(self, incident_id, ts):
        self._run("UPDATE incidents SET last_reminder=? WHERE id=?", (ts, incident_id))

    def set_site_critical(self, site_id, user_id, critical):
        self._run("UPDATE sites SET critical=? WHERE id=? AND user_id=?", (int(bool(critical)), site_id, user_id))

    def set_kyc(self, user_id, data):
        import json
        self._run("UPDATE users SET kyc=? WHERE id=?", (json.dumps(data, ensure_ascii=False) if data else None, user_id))

    def set_alert_prefs(self, user_id, prefs):
        import json
        self._run("UPDATE users SET alert_prefs=? WHERE id=?", (json.dumps(prefs) if prefs else None, user_id))

    # dashboard notifications --------------------------------------------------
    def add_notification(self, user_id, site_id, kind, text, ts=None):
        self._run("INSERT INTO notifications (user_id, site_id, kind, text, created) VALUES (?,?,?,?,?)",
                  (user_id, site_id, kind, text, ts or time.time()))

    def notifications_for(self, user_id, limit=100):
        return self._all("SELECT n.*, s.name AS site_name, s.url AS site_url FROM notifications n "
                         "LEFT JOIN sites s ON s.id = n.site_id WHERE n.user_id=? ORDER BY n.created DESC LIMIT ?",
                         (user_id, limit))

    def unread_notifications(self, user_id):
        return self._one("SELECT COUNT(*) FROM notifications WHERE user_id=? AND read IS NULL", (user_id,))[0]

    def mark_notifications_read(self, user_id):
        self._run("UPDATE notifications SET read=? WHERE user_id=? AND read IS NULL", (time.time(), user_id))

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
        now = time.time()
        cur = self._run("DELETE FROM checks WHERE ts<?", (now - keep_days * 86400,))
        self._run("DELETE FROM sessions WHERE expires<?", (now,))
        self._run("DELETE FROM wa_messages WHERE created<?", (now - keep_days * 86400,))
        self._run("DELETE FROM oauth_codes WHERE expires<?", (now - 3600,))
        self._run("DELETE FROM mcp_calls WHERE ts<?", (now - 180 * 86400,))
        self._run("DELETE FROM notifications WHERE created<?", (now - keep_days * 86400,))
        self._run("DELETE FROM oauth_grants WHERE (revoked IS NOT NULL AND revoked<?) OR refresh_expires<?",
                  (now - 30 * 86400, now - 30 * 86400))
        # clients that registered themselves but never got (or no longer have) an approved grant
        self._run("DELETE FROM oauth_clients WHERE created<? AND client_id NOT IN (SELECT client_id FROM oauth_grants)",
                  (now - 90 * 86400,))
        return cur.rowcount

    # MCP: API keys ---------------------------------------------------------
    def create_api_key(self, user_id, name, scope):
        key = "dpk_" + secrets.token_urlsafe(32)
        self._run("INSERT INTO api_keys (user_id, name, prefix, key_hash, scope, created) VALUES (?,?,?,?,?,?)",
                  (user_id, name, key[:12], _token_hash(key), scope, time.time()))
        return key

    def api_keys_for(self, user_id):
        return self._all("SELECT * FROM api_keys WHERE user_id=? AND revoked IS NULL ORDER BY created DESC", (user_id,))

    def revoke_api_key(self, key_id, user_id):
        return self._run("UPDATE api_keys SET revoked=? WHERE id=? AND user_id=? AND revoked IS NULL",
                         (time.time(), key_id, user_id)).rowcount

    def count_api_keys(self, user_id):
        return self._one("SELECT COUNT(*) FROM api_keys WHERE user_id=? AND revoked IS NULL", (user_id,))[0]

    def user_by_api_key(self, key):
        """(user row, key row) for a live key on an enabled account, else (None, None)."""
        k = self._one("SELECT * FROM api_keys WHERE key_hash=? AND revoked IS NULL", (_token_hash(key),))
        if not k:
            return None, None
        u = self._one("SELECT * FROM users WHERE id=? AND disabled=0", (k["user_id"],))
        if not u:
            return None, None
        if not k["last_used"] or time.time() - k["last_used"] > 60:
            self._run("UPDATE api_keys SET last_used=? WHERE id=?", (time.time(), k["id"]))
        return u, k

    # MCP: OAuth ------------------------------------------------------------
    def oauth_client(self, client_id):
        return self._one("SELECT * FROM oauth_clients WHERE client_id=?", (client_id,))

    def save_oauth_client(self, client_id, name, redirect_uris, kind):
        import json
        self._run("INSERT INTO oauth_clients (client_id, name, redirect_uris, kind, created, fetched) VALUES (?,?,?,?,?,?) "
                  "ON CONFLICT(client_id) DO UPDATE SET name=excluded.name, redirect_uris=excluded.redirect_uris, "
                  "fetched=excluded.fetched", (client_id, name, json.dumps(redirect_uris), kind, time.time(), time.time()))

    def create_oauth_code(self, client_id, user_id, redirect_uri, challenge, scope, resource, ttl=600):
        code = secrets.token_urlsafe(32)
        self._run("INSERT INTO oauth_codes (code_hash, client_id, user_id, redirect_uri, challenge, scope, resource, expires) "
                  "VALUES (?,?,?,?,?,?,?,?)",
                  (_token_hash(code), client_id, user_id, redirect_uri, challenge, scope, resource, time.time() + ttl))
        return code

    def take_oauth_code(self, code):
        """The code row, marked used. A code that was already used is returned with used=1 (replay)."""
        row = self._one("SELECT * FROM oauth_codes WHERE code_hash=?", (_token_hash(code),))
        if row and not row["used"]:
            self._run("UPDATE oauth_codes SET used=1 WHERE code_hash=?", (row["code_hash"],))
        return row

    def create_grant(self, user_id, client_id, client_name, scope, resource, access_ttl, refresh_ttl):
        access, refresh = "dpa_" + secrets.token_urlsafe(32), "dpr_" + secrets.token_urlsafe(32)
        now = time.time()
        self._run("INSERT INTO oauth_grants (user_id, client_id, client_name, scope, resource, access_hash, access_expires, "
                  "refresh_hash, refresh_expires, created) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (user_id, client_id, client_name, scope, resource, _token_hash(access), now + access_ttl,
                   _token_hash(refresh), now + refresh_ttl, now))
        return access, refresh

    def rotate_grant(self, refresh, client_id, access_ttl, refresh_ttl):
        """New token pair for a refresh token. Reusing an old (already rotated) refresh token revokes the grant.
        Returns (grant, access, refresh) or (None, error)."""
        h = _token_hash(refresh)
        now = time.time()
        g = self._one("SELECT * FROM oauth_grants WHERE refresh_hash=?", (h,))
        if not g:
            stolen = self._one("SELECT id FROM oauth_grants WHERE prev_refresh_hash=? AND revoked IS NULL", (h,))
            if stolen:
                self._run("UPDATE oauth_grants SET revoked=? WHERE id=?", (now, stolen["id"]))
            return None, "invalid_grant"
        if g["revoked"] or g["refresh_expires"] < now or g["client_id"] != client_id:
            return None, "invalid_grant"
        if not self._one("SELECT 1 FROM users WHERE id=? AND disabled=0", (g["user_id"],)):
            return None, "invalid_grant"
        access, new_refresh = "dpa_" + secrets.token_urlsafe(32), "dpr_" + secrets.token_urlsafe(32)
        self._run("UPDATE oauth_grants SET access_hash=?, access_expires=?, refresh_hash=?, refresh_expires=?, "
                  "prev_refresh_hash=? WHERE id=?",
                  (_token_hash(access), now + access_ttl, _token_hash(new_refresh), now + refresh_ttl, h, g["id"]))
        return g, (access, new_refresh)

    def log_mcp_call(self, user_id, cred, client, tool, ok=True, ms=None):
        self._run("INSERT INTO mcp_calls (ts, user_id, cred, client, tool, ok, ms) VALUES (?,?,?,?,?,?,?)",
                  (time.time(), user_id, cred, (client or "Unknown app")[:80], tool[:60], 1 if ok else 0, ms))

    def mcp_usage(self, now=None):
        """Everything the admin "AI agents" page shows."""
        now = now or time.time()
        d30, d7 = now - 30 * 86400, now - 7 * 86400
        conns = [dict(r) for r in self._all(
            "SELECT 'oauth' AS kind, g.id, g.user_id, g.client_name AS app, g.scope, g.created, g.last_used, g.revoked, "
            "u.name AS user_name, u.email AS user_email FROM oauth_grants g JOIN users u ON u.id=g.user_id "
            "UNION ALL SELECT 'key', k.id, k.user_id, k.name, k.scope, k.created, k.last_used, k.revoked, u.name, u.email "
            "FROM api_keys k JOIN users u ON u.id=k.user_id ORDER BY 7 DESC NULLS LAST, 6 DESC")]
        stats = {r["cred"]: dict(r) for r in self._all(
            "SELECT cred, SUM(tool NOT LIKE '(%') AS calls, SUM(tool NOT LIKE '(%' AND ok=0) AS errors, "
            "MAX(ts) AS last, (SELECT client FROM mcp_calls m2 WHERE m2.cred=m.cred ORDER BY ts DESC LIMIT 1) AS seen_app "
            "FROM mcp_calls m WHERE ts>=? GROUP BY cred", (d30,))}
        for c in conns:
            st = stats.get(f"{c['kind']}:{c['id']}", {})
            c["calls_30d"], c["errors_30d"] = st.get("calls") or 0, st.get("errors") or 0
            c["seen_app"] = st.get("seen_app")
            c["status"] = "revoked" if c["revoked"] else ("active" if (c["last_used"] or 0) >= d7 else "idle")
        live = [c for c in conns if not c["revoked"]]
        tot = self._one("SELECT SUM(tool NOT LIKE '(%') AS calls, SUM(tool NOT LIKE '(%' AND ok=0) AS errors, "
                        "COUNT(DISTINCT user_id) AS users FROM mcp_calls WHERE ts>=?", (d30,))
        return {
            "connections": conns,
            "accounts": len({c["user_id"] for c in live}),
            "active_7d": len({c["user_id"] for c in live if (c["last_used"] or 0) >= d7}),
            "calls_30d": tot["calls"] or 0, "errors_30d": tot["errors"] or 0, "users_30d": tot["users"] or 0,
            "apps": [dict(r) for r in self._all(
                "SELECT client AS app, COUNT(DISTINCT user_id) AS accounts, SUM(tool NOT LIKE '(%') AS calls, MAX(ts) AS last "
                "FROM mcp_calls WHERE ts>=? GROUP BY client ORDER BY accounts DESC, calls DESC", (d30,))],
            "tools": [dict(r) for r in self._all(
                "SELECT tool, COUNT(*) AS calls, SUM(ok=0) AS errors, COUNT(DISTINCT user_id) AS accounts FROM mcp_calls "
                "WHERE ts>=? AND tool NOT LIKE '(%' GROUP BY tool ORDER BY calls DESC", (d30,))],
            "daily": [dict(r) for r in self._all(
                "SELECT CAST((ts - ?) / 86400 AS INTEGER) AS d, SUM(tool NOT LIKE '(%') AS calls, COUNT(DISTINCT user_id) AS users "
                "FROM mcp_calls WHERE ts>=? GROUP BY d", (d30, d30))],
            "recent": [dict(r) for r in self._all(
                "SELECT m.*, u.name AS user_name, u.email AS user_email FROM mcp_calls m JOIN users u ON u.id=m.user_id "
                "ORDER BY m.ts DESC LIMIT 60")],
        }

    def user_by_access_token(self, token):
        """(user row, grant row) for a live access token on an enabled account, else (None, None)."""
        g = self._one("SELECT * FROM oauth_grants WHERE access_hash=? AND revoked IS NULL AND access_expires>?",
                      (_token_hash(token), time.time()))
        if not g:
            return None, None
        u = self._one("SELECT * FROM users WHERE id=? AND disabled=0", (g["user_id"],))
        if not u:
            return None, None
        if not g["last_used"] or time.time() - g["last_used"] > 60:
            self._run("UPDATE oauth_grants SET last_used=? WHERE id=?", (time.time(), g["id"]))
        return u, g

    def revoke_token(self, token):
        """RFC 7009: revoke the grant an access or refresh token belongs to. Unknown tokens are ignored."""
        h = _token_hash(token)
        self._run("UPDATE oauth_grants SET revoked=? WHERE (access_hash=? OR refresh_hash=?) AND revoked IS NULL",
                  (time.time(), h, h))

    def grants_for(self, user_id):
        return self._all("SELECT * FROM oauth_grants WHERE user_id=? AND revoked IS NULL AND refresh_expires>? "
                         "ORDER BY created DESC", (user_id, time.time()))

    def revoke_grant(self, grant_id, user_id):
        return self._run("UPDATE oauth_grants SET revoked=? WHERE id=? AND user_id=? AND revoked IS NULL",
                         (time.time(), grant_id, user_id)).rowcount

    # billing ---------------------------------------------------------------
    def subscription(self, user_id):
        return self._one("SELECT * FROM subscriptions WHERE user_id=?", (user_id,))

    def all_subscriptions(self):
        return self._all("SELECT b.*, u.email, u.name, u.company, u.lang, u.is_admin, u.disabled FROM subscriptions b "
                         "JOIN users u ON u.id = b.user_id ORDER BY u.created DESC")

    def update_subscription(self, user_id, **fields):
        fields["updated"] = time.time()
        cols = ", ".join(f"{k}=?" for k in fields)
        self._run(f"UPDATE subscriptions SET {cols} WHERE user_id=?", (*fields.values(), user_id))

    def create_invoice(self, user_id, plan, kind, amount, discount, due, months=1, promo=None):
        """New invoice with a unique code (1-999) not shared by any other unpaid invoice.
        promo = (amount off, label, code) from a plan discount or promo code."""
        promo_off, promo_label, promo_code = promo or (0, None, None)
        used = {r["unique_code"] for r in self._all("SELECT unique_code FROM invoices WHERE status IN ('open','review','rejected')")}
        free = [c for c in range(1, 1000) if c not in used] or list(range(1, 1000))
        code = secrets.choice(free)
        now = time.time()
        month = time.strftime("%Y%m", time.localtime(now))
        seq = self._one("SELECT COUNT(*) AS n FROM invoices WHERE number LIKE ?", (f"DPT-{month}-%",))["n"] + 1
        number = f"DPT-{month}-{seq:04d}"
        net = max(amount - discount - promo_off, 0)
        # referral credit on the account pays part (or all) of the invoice; refunded if the invoice is voided
        sub = self.subscription(user_id)
        credit = min(max(sub["credit"] or 0, 0), net) if sub and "credit" in sub.keys() else 0
        net -= credit
        if credit:
            self.db.execute("UPDATE subscriptions SET credit=credit-? WHERE user_id=?", (credit, user_id))
        base, vat, rate, dpp = self.vat_for(net)
        total = net + vat + code
        cur = self._run(
            "INSERT INTO invoices (number, user_id, plan, kind, months, amount, discount, unique_code, total, status, created, due, "
            "promo_amount, promo_label, promo_code, vat_amount, vat_rate, vat_base, vat_dpp, credit_amount) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (number, user_id, plan, kind, months, amount, discount, code, total, "open", now, due,
             promo_off, promo_label, promo_code, vat, rate, base, dpp, credit))
        return cur.lastrowid

    VAT_DEFAULT = {"enabled": True, "rate": 12.0, "dpp": "11/12"}

    def vat_config(self):
        import json
        try:
            c = {**self.VAT_DEFAULT, **json.loads(self.get_setting("cfg_vat") or "{}")}
        except ValueError:
            c = dict(self.VAT_DEFAULT)
        if c.get("dpp") not in ("11/12", "full"):
            c["dpp"] = "11/12"
        return c

    def vat_for(self, net):
        """(tax base, VAT amount, rate, dpp mode) for a net amount. Indonesian PPN: 12% x (11/12 x price) by default."""
        c = self.vat_config()
        if not c["enabled"] or net <= 0:
            return 0, 0, 0.0, None
        base = round(net * 11 / 12) if c["dpp"] == "11/12" else net
        return base, round(base * c["rate"] / 100), float(c["rate"]), c["dpp"]

    def reprice_invoice(self, invoice_id, promo):
        """Apply a (new) promo to an unpaid invoice that has no receipt yet."""
        inv = self._one("SELECT * FROM invoices WHERE id=? AND status IN ('open','rejected')", (invoice_id,))
        if not inv:
            return
        off, label, code = promo
        net = max(inv["amount"] - inv["discount"] - off - inv["credit_amount"], 0)
        base, vat, rate, dpp = self.vat_for(net)
        total = net + vat + inv["unique_code"]
        self._run("UPDATE invoices SET promo_amount=?, promo_label=?, promo_code=?, total=?, vat_amount=?, vat_rate=?, "
                  "vat_base=?, vat_dpp=? WHERE id=?", (off, label, code, total, vat, rate, base, dpp, invoice_id))

    # promo codes -------------------------------------------------------------
    def promo_by_code(self, code):
        return self._one("SELECT * FROM promo_codes WHERE code=?", ((code or "").strip().upper(),))

    def promo(self, promo_id):
        return self._one("SELECT * FROM promo_codes WHERE id=?", (promo_id,))

    def promos(self):
        return self._all("SELECT * FROM promo_codes ORDER BY active DESC, created DESC")

    def create_promo(self, **f):
        cols = ("code", "kind", "value", "plans", "cycles", "starts", "ends", "max_uses", "duration", "active", "note")
        return self._run(f"INSERT INTO promo_codes ({', '.join(cols)}, created) VALUES ({', '.join('?' * len(cols))}, ?)",
                         tuple(f[c] for c in cols) + (time.time(),)).lastrowid

    def set_promo_active(self, promo_id, active):
        self._run("UPDATE promo_codes SET active=? WHERE id=?", (int(active), promo_id))

    def delete_promo(self, promo_id):
        self._run("DELETE FROM promo_codes WHERE id=?", (promo_id,))

    def has_redeemed(self, promo_id, user_id):
        return bool(self._one("SELECT 1 FROM promo_redemptions WHERE promo_id=? AND user_id=?", (promo_id, user_id)))

    def redeem_promo(self, promo_id, user_id):
        self._run("INSERT OR IGNORE INTO promo_redemptions (promo_id, user_id, ts) VALUES (?,?,?)", (promo_id, user_id, time.time()))
        self._run("UPDATE promo_codes SET uses=(SELECT COUNT(*) FROM promo_redemptions WHERE promo_id=?) WHERE id=?",
                  (promo_id, promo_id))

    def invoice(self, invoice_id, user_id=None):
        if user_id is None:
            return self._one("SELECT i.*, u.email, u.name AS user_name, u.company FROM invoices i "
                             "JOIN users u ON u.id = i.user_id WHERE i.id=?", (invoice_id,))
        return self._one("SELECT * FROM invoices WHERE id=? AND user_id=?", (invoice_id, user_id))

    def invoices_for(self, user_id):
        return self._all("SELECT * FROM invoices WHERE user_id=? ORDER BY created DESC", (user_id,))

    def unpaid_invoice(self, user_id):
        return self._one("SELECT * FROM invoices WHERE user_id=? AND status IN ('open','review','rejected') "
                         "ORDER BY created DESC LIMIT 1", (user_id,))

    def invoices_by_status(self, statuses, limit=200):
        marks = ",".join("?" * len(statuses))
        return self._all(f"SELECT i.*, u.email, u.name AS user_name, u.company FROM invoices i JOIN users u ON u.id = i.user_id "
                         f"WHERE i.status IN ({marks}) ORDER BY i.created DESC LIMIT ?", (*statuses, limit))

    def set_invoice(self, invoice_id, **fields):
        if fields.get("status") == "void":
            self.void_earning_for_invoice(invoice_id)  # a reversed payment cancels the revenue share still on hold
            inv = self._one("SELECT user_id, status, credit_amount FROM invoices WHERE id=?", (invoice_id,))
            if inv and inv["status"] != "void" and inv["credit_amount"]:
                self.db.execute("UPDATE subscriptions SET credit=credit+? WHERE user_id=?", (inv["credit_amount"], inv["user_id"]))
        cols = ", ".join(f"{k}=?" for k in fields)
        self._run(f"UPDATE invoices SET {cols} WHERE id=?", (*fields.values(), invoice_id))

    def notice_sent(self, user_id, key):
        """True if this notice was already sent; otherwise records it and returns False."""
        try:
            self._run("INSERT INTO notices (user_id, key, sent) VALUES (?,?,?)", (user_id, key, time.time()))
            return False
        except sqlite3.IntegrityError:
            return True

    # app settings ----------------------------------------------------------
    def get_setting(self, key, default=None):
        row = self._one("SELECT value FROM app_settings WHERE key=?", (key,))
        return row["value"] if row else default

    def set_setting(self, key, value):
        if value is None:
            self._run("DELETE FROM app_settings WHERE key=?", (key,))
        else:
            self._run("INSERT INTO app_settings (key, value) VALUES (?,?) "
                      "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

    def has_admin(self):
        return self._one("SELECT 1 FROM users WHERE is_admin=1 LIMIT 1") is not None

    def make_admin(self, user_id):
        self._run("UPDATE users SET is_admin=1 WHERE id=?", (user_id,))
        self._run("UPDATE subscriptions SET plan='managed', on_trial=0, period_end=NULL, next_plan=NULL, updated=? WHERE user_id=?",
                  (time.time(), user_id))

    # admin -----------------------------------------------------------------
    def log_admin(self, admin_id, action, target=None, detail=None):
        self._run("INSERT INTO admin_log (admin_id, action, target, detail, ts) VALUES (?,?,?,?,?)",
                  (admin_id, action, target, (detail or "")[:500] or None, time.time()))

    # launch clean-up: wipe test billing ------------------------------------------
    def billing_reset_counts(self):
        one = lambda q: self._one(q)[0]
        return {
            "invoices": one("SELECT COUNT(*) FROM invoices"),
            "paid": one("SELECT COUNT(*) FROM invoices WHERE status='paid'"),
            "paid_total": one("SELECT COALESCE(SUM(total),0) FROM invoices WHERE status='paid'"),
            "earnings": one("SELECT COUNT(*) FROM referral_earnings"),
            "payouts": one("SELECT COUNT(*) FROM referral_payouts"),
            "redemptions": one("SELECT COUNT(*) FROM promo_redemptions"),
            "to_free": one("SELECT COUNT(*) FROM subscriptions WHERE plan IN ('basic','business') AND on_trial=0"),
        }

    def reset_billing_history(self):
        """Deletes every invoice, payment proof record, referral earning and payout, and promo-code use.
        Accounts on a paid plan (not on trial, not Managed) go back to Free. Returns (user ids moved to Free, proof files)."""
        to_free = [r[0] for r in self._all("SELECT user_id FROM subscriptions WHERE plan IN ('basic','business') AND on_trial=0")]
        proofs = [r[0] for r in self._all("SELECT proof_file FROM invoices WHERE proof_file IS NOT NULL")]
        sub_cols = {r["name"] for r in self.db.execute("PRAGMA table_info(subscriptions)")}
        ref_cols = {r["name"] for r in self.db.execute("PRAGMA table_info(referrals)")}
        with self.db:
            self.db.execute("DELETE FROM referral_earnings")
            self.db.execute("DELETE FROM referral_payouts")
            self.db.execute("DELETE FROM promo_redemptions")
            self.db.execute("UPDATE promo_codes SET uses=0")
            self.db.execute("DELETE FROM invoices")
            if "paid_at" in ref_cols:
                self.db.execute("UPDATE referrals SET paid_at=NULL")
            if "credit" in sub_cols:
                self.db.execute("UPDATE subscriptions SET credit=0")
            self.db.execute("DELETE FROM notices WHERE key LIKE 'inv:%' OR key LIKE 'due:%'")
        return to_free, proofs

    def admin_log(self, limit=300):
        return self._all("SELECT l.*, u.name AS admin_name, u.email AS admin_email FROM admin_log l "
                         "LEFT JOIN users u ON u.id = l.admin_id ORDER BY l.ts DESC LIMIT ?", (limit,))

    def touch_login(self, user_id):
        self._run("UPDATE users SET last_login=? WHERE id=?", (time.time(), user_id))

    def users_overview(self, query=""):
        """Every account with its subscription and counts, newest first; optional search on name/email/company."""
        like = f"%{query.strip().lower()}%"
        return self._all(
            "SELECT u.id, u.email, u.name, u.company, u.lang, u.is_admin, u.disabled, u.created, u.last_login, "
            "b.plan, b.cycle, b.on_trial, b.period_end, b.next_plan, b.next_cycle, b.custom_price, "
            "b.custom_sites, b.custom_contacts, "
            "(SELECT COUNT(*) FROM sites s WHERE s.user_id=u.id) AS sites, "
            "(SELECT COUNT(*) FROM people pp WHERE pp.user_id=u.id) AS contacts, "
            "(SELECT COALESCE(SUM(total),0) FROM invoices i WHERE i.user_id=u.id AND i.status='paid') AS paid_total, "
            "u.email_verified_at, "
            "(SELECT COUNT(*) FROM oauth_grants g WHERE g.user_id=u.id AND g.revoked IS NULL) + "
            "(SELECT COUNT(*) FROM api_keys k WHERE k.user_id=u.id AND k.revoked IS NULL) AS agents "
            "FROM users u LEFT JOIN subscriptions b ON b.user_id=u.id "
            "WHERE ? = '%%' OR lower(u.email) LIKE ? OR lower(u.name) LIKE ? OR lower(COALESCE(u.company,'')) LIKE ? "
            "ORDER BY u.created DESC", (like, like, like, like))

    def set_disabled(self, user_id, disabled):
        self._run("UPDATE users SET disabled=? WHERE id=?", (int(disabled), user_id))
        if disabled:
            self._run("DELETE FROM sessions WHERE user_id=?", (user_id,))

    def set_admin(self, user_id, is_admin):
        if is_admin:
            self.make_admin(user_id)
        else:
            self._run("UPDATE users SET is_admin=0 WHERE id=?", (user_id,))

    def admin_count(self):
        return self._one("SELECT COUNT(*) n FROM users WHERE is_admin=1 AND disabled=0")["n"]

    def delete_user(self, user_id):
        self._run("DELETE FROM users WHERE id=?", (user_id,))

    def all_invoices(self, status=None, limit=500):
        if status:
            return self.invoices_by_status((status,), limit)
        return self._all("SELECT i.*, u.email, u.name AS user_name, u.company FROM invoices i JOIN users u ON u.id = i.user_id "
                         "ORDER BY i.created DESC LIMIT ?", (limit,))

    def metrics(self, now):
        q = lambda sql, *a: self._one(sql, a)[0]
        month_start = time.mktime(time.localtime(now)[:2] + (1, 0, 0, 0, 0, 0, -1))
        return {
            "users": q("SELECT COUNT(*) FROM users"),
            "signups_7d": q("SELECT COUNT(*) FROM users WHERE created>=?", now - 7 * 86400),
            "sites": q("SELECT COUNT(*) FROM sites"),
            "sites_paused": q("SELECT COUNT(*) FROM sites WHERE paused=1"),
            "sites_down": q("SELECT COUNT(DISTINCT site_id) FROM incidents WHERE ended IS NULL"),
            "checks_1h": q("SELECT COUNT(*) FROM checks WHERE ts>=?", now - 3600),
            "incidents_7d": q("SELECT COUNT(*) FROM incidents WHERE started>=?", now - 7 * 86400),
            "revenue_month": q("SELECT COALESCE(SUM(total),0) FROM invoices WHERE status='paid' AND paid_at>=?", month_start),
            "revenue_all": q("SELECT COALESCE(SUM(total),0) FROM invoices WHERE status='paid'"),
            "to_review": q("SELECT COUNT(*) FROM invoices WHERE status='review'"),
            "unpaid": q("SELECT COUNT(*) FROM invoices WHERE status IN ('open','rejected')"),
            "unpaid_total": q("SELECT COALESCE(SUM(total),0) FROM invoices WHERE status IN ('open','rejected','review')"),
            "wa_failed_7d": q("SELECT COUNT(*) FROM contacts WHERE last_status='failed' AND last_status_at>=?", now - 7 * 86400),
        }

    def revenue_by_month(self, months=6):
        return self._all("SELECT strftime('%Y-%m', paid_at, 'unixepoch', '+7 hours') AS m, SUM(total) AS total, COUNT(*) AS n "
                         "FROM invoices WHERE status='paid' GROUP BY m ORDER BY m DESC LIMIT ?", (months,))

    def recent_payments(self, limit=6):
        return self._all("SELECT i.*, u.email, u.name AS user_name, u.company FROM invoices i JOIN users u ON u.id=i.user_id "
                         "WHERE i.status='paid' ORDER BY i.paid_at DESC LIMIT ?", (limit,))

    def metrics_review(self):
        return self._one("SELECT COUNT(*) FROM invoices WHERE status='review'")[0]

    def admin_update_user(self, user_id, email, name, company, lang):
        self._run("UPDATE users SET email=?, name=?, company=?, lang=? WHERE id=?", (email.lower(), name, company, lang, user_id))

    # articles --------------------------------------------------------------
    def articles(self, status=None, category=None, limit=100, offset=0, query=""):
        where, args = [], []
        if status:
            where.append("status=?"); args.append(status)
            if status == "published":
                where.append("published_at<=?"); args.append(time.time())
        if category:
            where.append("lower(category)=?"); args.append(category.lower())
        if query:
            where.append("(lower(title) LIKE ? OR lower(COALESCE(title_en,'')) LIKE ? OR lower(tags) LIKE ? OR slug LIKE ?)")
            args += [f"%{query.lower()}%"] * 4
        sql = "SELECT * FROM articles" + (" WHERE " + " AND ".join(where) if where else "")
        sql += " ORDER BY COALESCE(published_at, created) DESC LIMIT ? OFFSET ?"
        return self._all(sql, (*args, limit, offset))

    def count_articles(self, status=None, category=None):
        where, args = [], []
        if status:
            where.append("status=?"); args.append(status)
            if status == "published":
                where.append("published_at<=?"); args.append(time.time())
        if category:
            where.append("lower(category)=?"); args.append(category.lower())
        return self._one("SELECT COUNT(*) FROM articles" + (" WHERE " + " AND ".join(where) if where else ""), args)[0]

    def article(self, article_id):
        return self._one("SELECT * FROM articles WHERE id=?", (article_id,))

    def article_by_slug(self, slug):
        return self._one("SELECT * FROM articles WHERE slug=?", (slug,))

    def save_article(self, article_id, **f):
        f["updated"] = time.time()
        if article_id:
            cols = ", ".join(f"{k}=?" for k in f)
            self._run(f"UPDATE articles SET {cols} WHERE id=?", (*f.values(), article_id))
            return article_id
        f["created"] = f["updated"]
        cols = ", ".join(f)
        return self._run(f"INSERT INTO articles ({cols}) VALUES ({','.join('?' * len(f))})", tuple(f.values())).lastrowid

    def delete_article(self, article_id):
        self._run("DELETE FROM articles WHERE id=?", (article_id,))

    def article_categories(self):
        return self._all("SELECT category, COUNT(*) n FROM articles WHERE status='published' AND published_at<=? "
                         "AND COALESCE(category,'')<>'' GROUP BY lower(category) ORDER BY n DESC", (time.time(),))

    def related_articles(self, article, limit=3):
        return self._all("SELECT * FROM articles WHERE status='published' AND published_at<=? AND id<>? "
                         "ORDER BY (lower(COALESCE(category,''))=lower(?)) DESC, published_at DESC LIMIT ?",
                         (time.time(), article["id"], article["category"] or "", limit))

    def add_view(self, article_id):
        self._run("UPDATE articles SET views=views+1 WHERE id=?", (article_id,))

    # cookie consent ----------------------------------------------------------
    def log_consent(self, **f):
        f["ts"] = time.time()
        cols = ", ".join(f)
        self._run(f"INSERT INTO consent_log ({cols}) VALUES ({','.join('?' * len(f))})", tuple(f.values()))

    def consent_stats(self, days=30):
        since = time.time() - days * 86400
        rows = self._all("SELECT choice, COUNT(*) n FROM consent_log WHERE ts>=? GROUP BY choice", (since,))
        return {r["choice"]: r["n"] for r in rows}

    def recent_consents(self, limit=20):
        return self._all("SELECT * FROM consent_log ORDER BY ts DESC LIMIT ?", (limit,))

    def prune_consents(self, keep_days=730):
        self._run("DELETE FROM consent_log WHERE ts<?", (time.time() - keep_days * 86400,))

    # media library -----------------------------------------------------------
    def media_list(self, query="", limit=60, offset=0):
        where, args = "", []
        if query:
            where = " WHERE lower(name) LIKE ? OR lower(COALESCE(title,'')) LIKE ? OR lower(COALESCE(alt_id,'')) LIKE ? OR lower(COALESCE(alt_en,'')) LIKE ?"
            args = [f"%{query.lower()}%"] * 4
        return self._all(f"SELECT * FROM media{where} ORDER BY created DESC, id DESC LIMIT ? OFFSET ?", (*args, limit, offset))

    def media_count(self, query=""):
        if query:
            q = f"%{query.lower()}%"
            return self._one("SELECT COUNT(*) FROM media WHERE lower(name) LIKE ? OR lower(COALESCE(title,'')) LIKE ? "
                             "OR lower(COALESCE(alt_id,'')) LIKE ? OR lower(COALESCE(alt_en,'')) LIKE ?", (q, q, q, q))[0]
        return self._one("SELECT COUNT(*) FROM media")[0]

    def media_get(self, media_id):
        return self._one("SELECT * FROM media WHERE id=?", (media_id,))

    def media_by_name(self, name):
        return self._one("SELECT * FROM media WHERE name=?", (name,))

    def add_media(self, **f):
        f.setdefault("created", time.time())
        cols = ", ".join(f)
        return self._run(f"INSERT INTO media ({cols}) VALUES ({','.join('?' * len(f))})", tuple(f.values())).lastrowid

    def update_media(self, media_id, title, alt_id, alt_en):
        self._run("UPDATE media SET title=?, alt_id=?, alt_en=? WHERE id=?", (title, alt_id, alt_en, media_id))

    def delete_media(self, media_id):
        self._run("DELETE FROM media WHERE id=?", (media_id,))

    def media_names(self):
        return {r[0] for r in self._all("SELECT name FROM media")}

    # contact messages ------------------------------------------------------
    def add_message(self, **f):
        f["created"] = time.time()
        cols = ", ".join(f)
        return self._run(f"INSERT INTO contact_messages ({cols}) VALUES ({','.join('?' * len(f))})", tuple(f.values())).lastrowid

    def messages(self, status=None, limit=300):
        if status:
            return self._all("SELECT * FROM contact_messages WHERE status=? ORDER BY created DESC LIMIT ?", (status, limit))
        return self._all("SELECT * FROM contact_messages ORDER BY created DESC LIMIT ?", (limit,))

    def message(self, message_id):
        return self._one("SELECT * FROM contact_messages WHERE id=?", (message_id,))

    def set_message_status(self, message_id, status):
        self._run("UPDATE contact_messages SET status=? WHERE id=?", (status, message_id))

    def delete_message(self, message_id):
        self._run("DELETE FROM contact_messages WHERE id=?", (message_id,))

    # free plan ---------------------------------------------------------------
    def fit_sites_to_plan(self, user_id, max_sites, min_interval):
        """After a move to a smaller plan: slow checks to the plan's interval and pause sites over the limit
        (the oldest stay on)."""
        self.db.execute("UPDATE sites SET interval=? WHERE user_id=? AND interval<?", (min_interval, user_id, min_interval))
        keep = [r["id"] for r in self._all("SELECT id FROM sites WHERE user_id=? AND paused=0 ORDER BY id LIMIT ?",
                                           (user_id, max_sites))]
        if keep:
            self.db.execute(f"UPDATE sites SET paused=1 WHERE user_id=? AND paused=0 AND id NOT IN ({','.join('?' * len(keep))})",
                            (user_id, *keep))
        self.db.commit()

    # referrals ---------------------------------------------------------------
    REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

    def ref_code(self, user_id):
        """The account's referral code, made on first use (6 characters, no look-alike letters)."""
        row = self._one("SELECT ref_code FROM users WHERE id=?", (user_id,))
        if row and row["ref_code"]:
            return row["ref_code"]
        while True:
            code = "".join(secrets.choice(self.REF_ALPHABET) for _ in range(6))
            try:
                self._run("UPDATE users SET ref_code=? WHERE id=?", (code, user_id))
                return code
            except sqlite3.IntegrityError:
                continue

    def user_by_ref(self, code):
        return self._one("SELECT * FROM users WHERE ref_code=? AND disabled=0", ((code or "").upper(),))

    def add_referral(self, referrer_id, referee_id, source="link"):
        self.db.execute("UPDATE users SET referred_by=? WHERE id=?", (referrer_id, referee_id))
        self._run("INSERT OR IGNORE INTO referrals (referrer_id, referee_id, created, source) VALUES (?,?,?,?)",
                  (referrer_id, referee_id, time.time(), source))

    def referral_of(self, referee_id):
        return self._one("SELECT * FROM referrals WHERE referee_id=?", (referee_id,))

    def referrals_by(self, referrer_id):
        return self._all("SELECT r.*, u.name AS referee_name, u.email AS referee_email, b.plan AS referee_plan "
                         "FROM referrals r JOIN users u ON u.id=r.referee_id LEFT JOIN subscriptions b ON b.user_id=r.referee_id "
                         "WHERE r.referrer_id=? ORDER BY r.created DESC", (referrer_id,))

    def pending_activations(self):
        return self._all("SELECT r.* FROM referrals r JOIN users u ON u.id=r.referee_id "
                         "WHERE r.activated_at IS NULL AND u.disabled=0")

    def first_good_check(self, user_id):
        """Hostnames of the account's sites that answered at least one check (for referral activation)."""
        return self._all("SELECT DISTINCT s.url FROM sites s JOIN checks c ON c.site_id=s.id WHERE s.user_id=? AND c.ok=1",
                         (user_id,))

    def site_urls(self, user_id):
        return [r["url"] for r in self._all("SELECT url FROM sites WHERE user_id=?", (user_id,))]

    def set_referral(self, referral_id, **fields):
        cols = ", ".join(f"{k}=?" for k in fields)
        self._run(f"UPDATE referrals SET {cols} WHERE id=?", (*fields.values(), referral_id))

    # revenue share -------------------------------------------------------------
    def add_earning(self, referrer_id, referee_id, invoice_id, base, pct, amount, available_at):
        cur = self._run("INSERT OR IGNORE INTO referral_earnings (referrer_id, referee_id, invoice_id, base, pct, amount, "
                        "created, available_at) VALUES (?,?,?,?,?,?,?,?)",
                        (referrer_id, referee_id, invoice_id, base, pct, amount, time.time(), available_at))
        return cur.rowcount

    def earnings_for(self, referrer_id, limit=200):
        return self._all("SELECT e.*, u.name AS referee_name, u.email AS referee_email, i.number AS invoice_number, "
                         "i.plan AS invoice_plan FROM referral_earnings e JOIN users u ON u.id=e.referee_id "
                         "JOIN invoices i ON i.id=e.invoice_id WHERE e.referrer_id=? ORDER BY e.created DESC LIMIT ?",
                         (referrer_id, limit))

    def earning_totals(self, referrer_id, now=None):
        now = now or time.time()
        q = lambda sql, *a: self._one(sql, a)["v"]
        base = "SELECT COALESCE(SUM(amount),0) AS v FROM referral_earnings WHERE referrer_id=? AND "
        return {"total": q(base + "status!='void'", referrer_id),
                "hold": q(base + "status='pending' AND available_at>?", referrer_id, now),
                "available": q(base + "status='pending' AND available_at<=?", referrer_id, now),
                "requested": q(base + "status='requested'", referrer_id),
                "paid": q(base + "status='paid'", referrer_id)}

    def earned_from(self, referrer_id):
        return {r["referee_id"]: r["v"] for r in self._all(
            "SELECT referee_id, SUM(amount) AS v FROM referral_earnings WHERE referrer_id=? AND status!='void' GROUP BY referee_id",
            (referrer_id,))}

    def request_payout(self, user_id, details, tax_pct, now=None):
        """Bundle every unlocked earning into one payout request. Returns the payout id, or None."""
        now = now or time.time()
        with self.db:  # one transaction
            rows = self.db.execute("SELECT id, amount FROM referral_earnings WHERE referrer_id=? AND status='pending' "
                                   "AND available_at<=?", (user_id, now)).fetchall()
            gross = sum(r["amount"] for r in rows)
            if not rows or gross <= 0:
                return None
            tax = round(gross * tax_pct / 100)
            cur = self.db.execute("INSERT INTO referral_payouts (user_id, gross, tax, net, bank, holder, account, created) "
                                  "VALUES (?,?,?,?,?,?,?,?)", (user_id, gross, tax, gross - tax, details["bank"],
                                                               details["holder"], details["account"], now))
            pid = cur.lastrowid
            self.db.executemany("UPDATE referral_earnings SET status='requested', payout_id=? WHERE id=?",
                                [(pid, r["id"]) for r in rows])
            self.db.commit()
            return pid

    def payouts_for(self, user_id):
        return self._all("SELECT * FROM referral_payouts WHERE user_id=? ORDER BY created DESC", (user_id,))

    def payouts(self, status=None, limit=200):
        sql = ("SELECT p.*, u.name AS user_name, u.email AS user_email, u.kyc AS user_kyc FROM referral_payouts p "
               "JOIN users u ON u.id=p.user_id")
        if status:
            return self._all(sql + " WHERE p.status=? ORDER BY p.created LIMIT ?", (status, limit))
        return self._all(sql + " ORDER BY p.created DESC LIMIT ?", (limit,))

    def payout(self, payout_id):
        return self._one("SELECT * FROM referral_payouts WHERE id=?", (payout_id,))

    def decide_payout(self, payout_id, paid, by, reference=None, note=None):
        with self.db:  # one transaction
            p = self.db.execute("SELECT * FROM referral_payouts WHERE id=? AND status='requested'", (payout_id,)).fetchone()
            if not p:
                return None
            self.db.execute("UPDATE referral_payouts SET status=?, decided_at=?, decided_by=?, reference=?, note=? WHERE id=?",
                            ("paid" if paid else "rejected", time.time(), by, reference, note, payout_id))
            if paid:
                self.db.execute("UPDATE referral_earnings SET status='paid' WHERE payout_id=?", (payout_id,))
            else:  # back to the balance, available again
                self.db.execute("UPDATE referral_earnings SET status='pending', payout_id=NULL WHERE payout_id=?", (payout_id,))
            self.db.commit()
            return p

    def void_earning_for_invoice(self, invoice_id):
        self._run("UPDATE referral_earnings SET status='void' WHERE invoice_id=? AND status='pending'", (invoice_id,))

    def share_stats(self):
        q = lambda sql, *a: self._one(sql, a)["v"]
        return {"earned": q("SELECT COALESCE(SUM(amount),0) AS v FROM referral_earnings WHERE status!='void'"),
                "paid": q("SELECT COALESCE(SUM(net),0) AS v FROM referral_payouts WHERE status='paid'"),
                "owed": q("SELECT COALESCE(SUM(amount),0) AS v FROM referral_earnings WHERE status IN ('pending','requested')"),
                "requested": q("SELECT COUNT(*) AS v FROM referral_payouts WHERE status='requested'")}

    def partner(self, user_id):
        return self._one("SELECT * FROM referral_partners WHERE user_id=?", (user_id,))

    def join_partner(self, user_id, terms_version, ip_hash, **f):
        now = time.time()
        cols = ("kind", "full_name", "phone", "city", "company", "npwp", "channels", "website")
        self._run(f"INSERT INTO referral_partners (user_id, joined, terms_version, accepted_at, accepted_ip, {', '.join(cols)}) "
                  f"VALUES (?,?,?,?,?,{','.join('?' * len(cols))}) ON CONFLICT(user_id) DO UPDATE SET "
                  "terms_version=excluded.terms_version, accepted_at=excluded.accepted_at, accepted_ip=excluded.accepted_ip, "
                  + ", ".join(f"{c}=excluded.{c}" for c in cols),
                  (user_id, now, terms_version, now, ip_hash, *(f.get(c) for c in cols)))

    def accept_terms(self, user_id, terms_version, ip_hash):
        self._run("UPDATE referral_partners SET terms_version=?, accepted_at=?, accepted_ip=? WHERE user_id=?",
                  (terms_version, time.time(), ip_hash, user_id))

    def set_partner_status(self, user_id, status, note=None):
        self._run("UPDATE referral_partners SET status=?, note=COALESCE(?, note) WHERE user_id=?", (status, note, user_id))

    def partners(self, limit=500):
        return self._all("SELECT p.*, u.email, u.name AS user_name, u.ref_code, "
                         "(SELECT COUNT(*) FROM referrals r WHERE r.referrer_id=p.user_id) AS invited, "
                         "(SELECT COALESCE(SUM(amount),0) FROM referral_earnings e WHERE e.referrer_id=p.user_id AND e.status!='void') AS earned "
                         "FROM referral_partners p JOIN users u ON u.id=p.user_id ORDER BY p.joined DESC LIMIT ?", (limit,))

    def admins(self):
        return self._all("SELECT * FROM users WHERE is_admin=1 AND disabled=0")

    def set_payout_details(self, user_id, data):
        import json
        self._run("UPDATE users SET payout=? WHERE id=?", (json.dumps(data), user_id))

    def add_bonus(self, user_id, sites=0, credit=0):
        self._run("UPDATE subscriptions SET bonus_sites=bonus_sites+?, credit=credit+? WHERE user_id=?", (sites, credit, user_id))

    def referral_stats(self, since=0):
        q = lambda sql, *a: self._one(sql, a)[0]
        return {
            "total": q("SELECT COUNT(*) FROM referrals WHERE created>=?", since),
            "activated": q("SELECT COUNT(*) FROM referrals WHERE activated_at IS NOT NULL AND created>=?", since),
            "paid": q("SELECT COUNT(*) FROM referrals WHERE paid_at IS NOT NULL AND created>=?", since),
            "referrers": q("SELECT COUNT(DISTINCT referrer_id) FROM referrals WHERE created>=?", since),
            "sites_awarded": q("SELECT COALESCE(SUM(sites_awarded),0) FROM referrals WHERE created>=?", since),
            "credit_awarded": q("SELECT COALESCE(SUM(credit_awarded),0) FROM referrals WHERE created>=?", since),
        }

    def top_referrers(self, limit=20):
        return self._all("SELECT u.id, u.name, u.email, u.ref_code, COUNT(r.id) AS n, "
                         "SUM(r.activated_at IS NOT NULL) AS active, SUM(r.paid_at IS NOT NULL) AS paid, "
                         "COALESCE(SUM(r.credit_awarded),0) AS credit FROM referrals r JOIN users u ON u.id=r.referrer_id "
                         "GROUP BY u.id ORDER BY active DESC, n DESC LIMIT ?", (limit,))

    def recent_referrals(self, limit=50):
        return self._all("SELECT r.*, a.name AS referrer_name, a.email AS referrer_email, b.name AS referee_name, "
                         "b.email AS referee_email FROM referrals r JOIN users a ON a.id=r.referrer_id "
                         "JOIN users b ON b.id=r.referee_id ORDER BY r.created DESC LIMIT ?", (limit,))

    # lifecycle e-mails ---------------------------------------------------------
    def lifecycle_candidates(self, since):
        """Accounts that can get onboarding e-mails: created after the series started, not admins or disabled."""
        return self._all("SELECT u.*, b.plan, b.on_trial, b.period_end, b.trial_used, b.bonus_sites, b.credit "
                         "FROM users u JOIN subscriptions b ON b.user_id=u.id "
                         "WHERE u.created>=? AND u.is_admin=0 AND u.disabled=0 AND u.email_optout=0", (since,))

    def log_email(self, user_id, key, lang, ok=True, error=None):
        return self._run("INSERT INTO email_sends (user_id, key, lang, sent, ok, error) VALUES (?,?,?,?,?,?)",
                         (user_id, key, lang, time.time(), int(ok), (error or "")[:300] or None)).lastrowid

    def update_email_send(self, send_id, ok, error=None):
        self._run("UPDATE email_sends SET ok=?, error=? WHERE id=?", (int(ok), (error or "")[:300] or None, send_id))

    def email_send(self, send_id):
        return self._one("SELECT * FROM email_sends WHERE id=?", (send_id,))

    def email_click_id(self, send_id):
        self._run("UPDATE email_sends SET clicks=clicks+1, clicked_at=COALESCE(clicked_at, ?) WHERE id=?", (time.time(), send_id))

    def email_sent_keys(self, user_id):
        return {r["key"]: r["sent"] for r in self._all("SELECT key, MAX(sent) AS sent FROM email_sends WHERE user_id=? GROUP BY key "
                                                       "HAVING SUM(ok)>0 OR COUNT(*)>=3",  # 3 failed tries: give up
                                                       (user_id,))}

    def last_email_at(self, user_id):
        return self._one("SELECT MAX(sent) FROM email_sends WHERE user_id=?", (user_id,))[0]

    def email_click(self, user_id, key):
        self._run("UPDATE email_sends SET clicks=clicks+1, clicked_at=COALESCE(clicked_at, ?) "
                  "WHERE id=(SELECT id FROM email_sends WHERE user_id=? AND key=? ORDER BY sent DESC LIMIT 1)",
                  (time.time(), user_id, key))

    def email_stats(self):
        return {r["key"]: dict(r) for r in self._all(
            "SELECT key, COUNT(*) AS sent, SUM(ok) AS ok, SUM(clicked_at IS NOT NULL) AS clicked, SUM(clicks) AS clicks "
            "FROM email_sends WHERE user_id IN (SELECT id FROM users) GROUP BY key")}

    def set_email_optout(self, user_id, optout):
        self._run("UPDATE users SET email_optout=? WHERE id=?", (int(bool(optout)), user_id))

    def lifecycle_facts(self, user_id, since=0):
        """Numbers for personal e-mails: sites, contacts by channel, checks, incidents, uptime."""
        q = lambda sql, *a: self._one(sql, a)[0]
        return {
            "sites": q("SELECT COUNT(*) FROM sites WHERE user_id=?", user_id),
            "telegram": q("SELECT COUNT(*) FROM contacts WHERE user_id=? AND channel='telegram'", user_id),
            "email_contacts": q("SELECT COUNT(*) FROM contacts WHERE user_id=? AND channel='email'", user_id),
            "whatsapp": q("SELECT COUNT(*) FROM contacts WHERE user_id=? AND channel='whatsapp'", user_id),
            "checks": q("SELECT COUNT(*) FROM checks c JOIN sites s ON s.id=c.site_id WHERE s.user_id=? AND c.ts>=?", user_id, since),
            "checks_ok": q("SELECT COUNT(*) FROM checks c JOIN sites s ON s.id=c.site_id WHERE s.user_id=? AND c.ts>=? AND c.ok=1",
                           user_id, since),
            "incidents": q("SELECT COUNT(*) FROM incidents i JOIN sites s ON s.id=i.site_id WHERE s.user_id=? AND i.started>=?",
                           user_id, since),
            "avg_ms": q("SELECT AVG(c.response_ms) FROM checks c JOIN sites s ON s.id=c.site_id WHERE s.user_id=? AND c.ts>=? AND c.ok=1",
                        user_id, since),
            "referrals": q("SELECT COUNT(*) FROM referrals WHERE referrer_id=?", user_id),
        }

    # Meta Pixel / Conversions API -----------------------------------------------------
    def set_px_user(self, user_id, consent, fbp, fbc, ip, ua):
        self._run("UPDATE users SET px_consent=?, px_fbp=?, px_fbc=?, px_ip=?, px_ua=? WHERE id=?",
                  (int(consent), fbp or None, fbc or None, ip or None, ua or None, user_id))

    def px_user(self, user_id):
        return self._one("SELECT id, email, px_consent, px_fbp, px_fbc, px_ip, px_ua FROM users WHERE id=?", (user_id,))

    def add_px_event(self, user_id, name, event_id, value, url):
        self._run("INSERT INTO px_events (user_id, name, event_id, value, url, created) VALUES (?,?,?,?,?,?)",
                  (user_id, name, event_id, value, url, time.time()))

    def take_px_browser(self, user_id):
        """Events not yet fired in this person's browser (last 7 days); marked as fired."""
        rows = self._all("SELECT * FROM px_events WHERE user_id=? AND browser_sent IS NULL AND created>? ORDER BY id",
                         (user_id, time.time() - 7 * 86400))
        if rows:
            self._run(f"UPDATE px_events SET browser_sent=? WHERE id IN ({','.join('?' * len(rows))})",
                      (time.time(), *[r["id"] for r in rows]))
        return rows

    def px_server_queue(self, limit=100):
        return self._all("SELECT * FROM px_events WHERE server_sent IS NULL AND server_tries<5 AND created>? ORDER BY id LIMIT ?",
                         (time.time() - 7 * 86400, limit))

    def mark_px_server(self, ids, ok, error=None):
        if not ids:
            return
        marks = ",".join("?" * len(ids))
        if ok:
            self._run(f"UPDATE px_events SET server_sent=?, server_error=NULL WHERE id IN ({marks})", (time.time(), *ids))
        else:
            self._run(f"UPDATE px_events SET server_tries=server_tries+1, server_error=? WHERE id IN ({marks})", (error, *ids))

    def px_activation_candidates(self):
        """Consenting accounts with a website that answered a check and no SiteActivated event yet."""
        return [r["id"] for r in self._all(
            "SELECT u.id FROM users u WHERE u.px_consent=1 AND u.disabled=0 "
            "AND NOT EXISTS (SELECT 1 FROM px_events e WHERE e.user_id=u.id AND e.name='SiteActivated') "
            "AND EXISTS (SELECT 1 FROM sites s JOIN checks c ON c.site_id=s.id WHERE s.user_id=u.id AND c.ok=1)")]

    def px_stats(self):
        return {r["name"]: dict(r) for r in self._all(
            "SELECT name, COUNT(*) AS n, SUM(browser_sent IS NOT NULL) AS browser, SUM(server_sent IS NOT NULL) AS server, "
            "MAX(server_error) AS error FROM px_events GROUP BY name")}

    def count_new_messages(self):
        return self._one("SELECT COUNT(*) FROM contact_messages WHERE status='new'")[0]

    def recent_messages_from(self, ip, since):
        return self._one("SELECT COUNT(*) FROM contact_messages WHERE ip=? AND created>=?", (ip, since))[0]
