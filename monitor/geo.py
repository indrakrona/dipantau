"""Visitor country from the IP address, using the offline GeoLite2 country data bundled with geoip2fast
(no external calls). Used to pick the language for visitors who have not chosen one."""

import ipaddress
import logging
import re

log = logging.getLogger("geo")
_db = None
_failed = False

BOT_RE = re.compile(r"bot|crawl|spider|slurp|facebookexternalhit|embedly|preview|whatsapp|telegram|"
                    r"duckduck|baidu|yandex|bingpreview|lighthouse|headless", re.I)


def _load():
    global _db, _failed
    if _db is None and not _failed:
        try:
            from geoip2fast import GeoIP2Fast
            _db = GeoIP2Fast(verbose=False)
        except Exception as e:  # the site keeps working; it just falls back to the browser language
            _failed = True
            log.warning("IP country lookup unavailable: %s", e)
    return _db


def country(ip):
    """Two-letter country code, or None for private, unknown or IPv6 addresses (the data is IPv4 only)."""
    try:
        addr = ipaddress.ip_address((ip or "").strip())
    except ValueError:
        return None
    if addr.version == 6 and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    if addr.version != 4 or not addr.is_global:
        return None
    db = _load()
    if not db:
        return None
    try:
        code = db.lookup(str(addr)).country_code
    except Exception:
        return None
    return code if code and len(code) == 2 and code.isalpha() else None


def is_bot(user_agent):
    return bool(BOT_RE.search(user_agent or ""))


def browser_lang(accept_language):
    """'id' when the browser prefers Indonesian (or Malay), 'en' when it asks for another language, None if empty."""
    langs = [p.split(";")[0].strip().lower() for p in (accept_language or "").split(",") if p.strip()]
    if not langs:
        return None
    return "id" if langs[0].split("-")[0] in ("id", "in", "ms") else "en"


def detect(ip, user_agent, accept_language, default="id"):
    """Language for a visitor with no saved choice: crawlers get the default (Indonesian) so search engines index
    the main version; Indonesia -> 'id'; any other known country -> 'en'; unknown -> browser language."""
    if is_bot(user_agent):
        return default
    cc = country(ip)
    if cc:
        return "id" if cc == "ID" else "en"
    return browser_lang(accept_language) or default
