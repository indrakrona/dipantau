"""Public website content: company profile, SEO & GEO data, Insight articles, contact form.

Everything here is stored in the database and edited from the admin dashboard:
- company profile (legal name, addresses, phones, socials), used in the footer, contact page, invoices and schema.org
- SEO: site name, title template, default and per-page titles/descriptions (ID and EN), social image,
  search-engine verification codes, robots rules, AI-crawler access, FAQ (also rendered as FAQPage schema), llms.txt
- articles (Markdown) with per-article SEO, and contact-form messages
"""

import html
import json
import math
import re
import time
import unicodedata
from pathlib import Path

import markdown as md_lib

from . import billing as bl
from . import settings as cfg
from . import usecases

DEFAULT_PROFILE = {
    "legal_name": "PT Krona Digital Jaya Inti",
    "brand": "Krona",
    "website": "https://www.krona.co.id",
    "email": "halo@krona.co.id",
    "phone": "+62 21 296 073 41",
    "whatsapp": "+62 813 999 000 39",
    "hours_id": "Senin–Jumat, 09.00–18.00 WIB",
    "hours_en": "Monday–Friday, 09:00–18:00 WIB",
    "addresses": [
        {"label": "Rep Office", "text": "Prudential Center, 22fl, Kota Kasablanka, Jakarta, Indonesia"},
        {"label": "Ops Office", "text": "Jl. Rose Garden 2, RRG 2 no.28, Grand Galaxy City, Bekasi, Jawa Barat, Indonesia"},
    ],
    "socials": {
        "instagram": "https://www.instagram.com/krona.indonesia",
        "linkedin": "https://www.linkedin.com/company/3339085",
        "facebook": "https://www.facebook.com/krona.indonesia",
        "tiktok": "https://www.tiktok.com/@krona.indonesia",
        "youtube": "https://www.youtube.com/@KronaID",
        "x": "https://www.twitter.com/krona_id",
        "threads": "https://www.threads.com/@krona.indonesia",
    },
}
SOCIAL_NAMES = {"instagram": "Instagram", "linkedin": "LinkedIn", "facebook": "Facebook", "tiktok": "TikTok",
                "youtube": "YouTube", "x": "X", "threads": "Threads"}

PAGES = ("home", "insight", "contact", "signup")
DEFAULT_SEO = {
    "site_name": "diPantau.com",
    "title_template": "{title} | diPantau.com",
    "keywords": "monitoring website, uptime monitoring, cek website down, pemantauan website, notifikasi website down, "
                "SSL monitoring, website monitoring Indonesia",
    "og_image": "/static/img/og-image.png",
    "google_verify": "", "bing_verify": "",
    "allow_ai": True, "noindex": False, "robots_extra": "",
    "llms_intro": ("diPantau.com is a website uptime monitoring service for Indonesian businesses, made by "
                   "PT Krona Digital Jaya Inti. It checks websites every minute and alerts owners by WhatsApp, "
                   "Telegram and e-mail when a site goes down, comes back, or its SSL certificate is about to expire."),
    "pages": {
        "home": {"title_id": "Monitoring Uptime Website & Notifikasi WhatsApp",
                 "title_en": "Website Uptime Monitoring with WhatsApp Alerts",
                 "desc_id": "diPantau memeriksa website Anda setiap menit dan langsung mengirim notifikasi lewat WhatsApp, "
                            "Telegram, dan e-mail saat website down. Coba gratis 14 hari.",
                 "desc_en": "diPantau checks your websites every minute and alerts you by WhatsApp, Telegram and e-mail "
                            "the moment one goes down. Free for 14 days."},
        "insight": {"title_id": "Insight: Tips Website, Uptime & Keamanan", "title_en": "Insight: Website, Uptime & Security Tips",
                    "desc_id": "Artikel praktis seputar uptime, performa, dan keamanan website untuk bisnis Indonesia.",
                    "desc_en": "Practical articles on website uptime, performance and security for Indonesian businesses."},
        "contact": {"title_id": "Hubungi Kami", "title_en": "Contact Us",
                    "desc_id": "Hubungi tim diPantau dari PT Krona Digital Jaya Inti di Jakarta dan Bekasi lewat WhatsApp, telepon, atau formulir.",
                    "desc_en": "Reach the diPantau team at PT Krona Digital Jaya Inti in Jakarta and Bekasi by WhatsApp, phone or form."},
        "mcp": {"title_id": "MCP Server: Pantau Website dari Claude & ChatGPT",
                "title_en": "MCP Server: Monitor Websites from Claude & ChatGPT",
                "desc_id": "Hubungkan diPantau ke Claude, ChatGPT, Cursor, dan agen AI lain lewat MCP. Tanyakan status "
                           "website, uptime, dan insiden, atau jeda pemantauan cukup dengan chat. Gratis di semua paket.",
                "desc_en": "Connect diPantau to Claude, ChatGPT, Cursor and other AI agents over MCP. Ask about site "
                           "status, uptime and incidents, or pause monitoring, just by chatting. Free on every plan."},
        "signup": {"title_id": "Daftar & Coba Gratis 14 Hari", "title_en": "Sign Up: Free 14-Day Trial",
                   "desc_id": "Buat akun diPantau, pilih paket Basic atau Business, dan pantau website Anda gratis 14 hari.",
                   "desc_en": "Create a diPantau account, choose Basic or Business, and monitor your websites free for 14 days."},
    },
    "faq": [
        {"q_id": "Apa itu diPantau?", "q_en": "What is diPantau?",
         "a_id": "diPantau adalah layanan monitoring uptime website dari PT Krona Digital Jaya Inti. Kami memeriksa website Anda setiap menit dan mengirim notifikasi lewat WhatsApp, Telegram, atau e-mail saat website down dan saat kembali online.",
         "a_en": "diPantau is a website uptime monitoring service from PT Krona Digital Jaya Inti. We check your website every minute and alert you by WhatsApp, Telegram or e-mail when it goes down and when it is back online."},
        {"q_id": "Berapa harga diPantau?", "q_en": "How much does diPantau cost?",
         "a_id": "Paket Basic Rp 50.000/bulan (5 website, 1 kontak) dan Business Rp 200.000/bulan (25 website, 3 kontak). Paket tahunan cukup bayar 10 bulan. Semua paket bisa dicoba gratis 14 hari.",
         "a_en": "Basic is Rp 50,000/month (5 websites, 1 contact) and Business is Rp 200,000/month (25 websites, 3 contacts). Yearly plans cost 10 months. Every plan has a free 14-day trial."},
        {"q_id": "Bagaimana cara bayarnya?", "q_en": "How do I pay?",
         "a_id": "Lewat QRIS atau transfer bank. Setiap tagihan punya kode unik 3 digit agar pembayaran mudah dicocokkan; paket aktif maksimal 1 hari kerja setelah bukti bayar diunggah.",
         "a_en": "By QRIS or bank transfer. Each invoice has a unique 3-digit code so payments can be matched; your plan is active within 1 working day of uploading the receipt."},
        {"q_id": "Apakah diPantau memantau sertifikat SSL?", "q_en": "Does diPantau watch SSL certificates?",
         "a_id": "Ya. diPantau mengingatkan Anda sebelum sertifikat SSL berakhir sehingga pengunjung tidak melihat peringatan keamanan.",
         "a_en": "Yes. diPantau reminds you before an SSL certificate expires so visitors never see a security warning."},
    ],
}

ARTICLE_STATUSES = ("draft", "published")
_md_cache = {}


# ---------------------------------------------------------------------------- settings in the database

def _merged(default, saved):
    if isinstance(default, dict) and isinstance(saved, dict):
        return {k: _merged(default[k], saved[k]) if k in saved else default[k] for k in default} | \
               {k: v for k, v in saved.items() if k not in default}
    return saved if saved is not None else default


def profile(store):
    try:
        saved = json.loads(store.get_setting("company_profile") or "{}")
    except ValueError:
        saved = {}
    p = _merged(DEFAULT_PROFILE, saved)
    if "addresses" in saved:
        p["addresses"] = saved["addresses"]
    return p


def seo(store):
    try:
        saved = json.loads(store.get_setting("seo") or "{}")
    except ValueError:
        saved = {}
    s = _merged(DEFAULT_SEO, saved)
    if "faq" in saved:
        s["faq"] = saved["faq"]
    return s


def wa_digits(number):
    d = re.sub(r"\D", "", number or "")
    return "62" + d[1:] if d.startswith("0") else d


def map_link(address):
    from urllib.parse import quote
    return "https://www.google.com/maps/search/?api=1&query=" + quote(address)


# ---------------------------------------------------------------------------- articles

def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:80] or "artikel"


# Article blocks, each on lines of its own (rendered as fixed, escaped HTML; raw HTML stays off):
#   {{figure src="/media/x.png" alt="..." caption="..." credit="Foto: Nama / Unsplash" link="https://..."}}
#   {{youtube id="dQw4w9WgXcQ" title="..." credit="Video: Kanal / YouTube" link="https://www.youtube.com/@kanal"}}
#   :::note            (a highlighted box, e.g. a disclosed link to a sister site; Markdown inside)
#   ...
#   :::
# A "## Pertanyaan umum" / "## FAQ" / "## Frequently asked questions" section with "### question" + answer becomes an
# accordion and FAQPage schema.
_SHORT_RE = re.compile(r"^\{\{(figure|youtube)\s+(.*?)\}\}\s*$", re.M)
_ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
_NOTE_RE = re.compile(r"^:::note\s*\n(.*?)\n:::\s*$", re.M | re.S)
_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
FAQ_HEADINGS = ("pertanyaan umum", "faq", "frequently asked questions", "pertanyaan yang sering diajukan")


def _https(u):
    return u if re.match(r"^https://[^\s\"'<>]+$", u or "") else ""


def _credit(text, link):
    if not text:
        return ""
    t = html.escape(text)
    link = _https(link)
    return f'<span class="credit">{f"<a href=\"{html.escape(link)}\">{t}</a>" if link else t}</span>'


def _block_html(kind, attrs):
    a = dict(_ATTR_RE.findall(attrs))
    if kind == "figure":
        src = a.get("src", "")
        if not re.match(r"^/(media|static)/[\w./-]+$", src):
            return ""
        cap = html.escape(a.get("caption", ""))
        cred = _credit(a.get("credit"), a.get("link"))
        fc = f"<figcaption>{cap}{' ' if cap and cred else ''}{cred}</figcaption>" if cap or cred else ""
        return (f'<figure class="art-fig"><img src="{html.escape(src)}" '
                f'alt="{html.escape(a.get("alt", ""))}">{fc}</figure>')
    vid = a.get("id", "")
    if not _YT_ID.match(vid):
        return ""
    title = html.escape(a.get("title", "") or "YouTube")
    cred = _credit(a.get("credit"), a.get("link"))
    watch = f"https://www.youtube.com/watch?v={vid}"
    return (f'<figure class="art-video"><div class="yt" data-yt="{vid}" data-yt-title="{title}">'
            f'<button type="button" class="yt-play" aria-label="{title}">'
            f'<span class="yt-icon" aria-hidden="true"></span><span class="yt-title">{title}</span></button>'
            f'<a class="yt-link" href="{watch}">youtube.com</a></div>'
            f'{f"<figcaption>{cred}</figcaption>" if cred else ""}</figure>')


def _faq_split(out):
    """Turn the FAQ section into <details> and return (html, [(question, answer_text), ...])."""
    faq = []
    m = None
    for h in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', out):
        if html.unescape(re.sub(r"<[^>]+>", "", h.group(2))).strip().lower() in FAQ_HEADINGS:
            m = h
            break
    if not m:
        return out, faq
    start = m.end()
    nxt = re.search(r"<h2[ >]", out[start:])
    end = start + nxt.start() if nxt else len(out)
    section = out[start:end]
    parts = re.split(r'<h3 id="[^"]*">(.*?)</h3>', section)
    if len(parts) < 3:
        return out, faq
    lead, items = parts[0], []
    for q, ans in zip(parts[1::2], parts[2::2]):
        ans = ans.strip()
        faq.append((html.unescape(re.sub(r"<[^>]+>", "", q)).strip(),
                    html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", ans))).strip()))
        items.append(f'<details class="faq-item"><summary>{q}</summary><div class="faq-a">{ans}</div></details>')
    new = lead + '<div class="faq-list">' + "".join(items) + "</div>"
    return out[:start] + new + out[end:], faq


def _md(text):
    md = md_lib.Markdown(extensions=["extra", "sane_lists", "toc"],
                         extension_configs={"toc": {"permalink": False, "toc_depth": "2-3"}})
    return md, md.convert(text)


def render_markdown(body):
    """Article Markdown to HTML. Raw HTML is escaped (articles are Markdown only); returns (html, toc)."""
    out, toc, _faq = render_article(body)
    return out, toc


def article_faq(body):
    return render_article(body)[2]


def render_article(body):
    """(html, toc, faq) for an article body: Markdown plus the blocks above."""
    key = hash(body)
    if key in _md_cache:
        return _md_cache[key]
    safe = (body or "").replace("<", "&lt;")  # no raw HTML; keep ">" for Markdown quotes
    blocks = []

    def hold(frag):
        blocks.append(frag)
        return f"\n\nXBLOCK{len(blocks) - 1}X\n\n"

    safe = _NOTE_RE.sub(lambda m: hold('<aside class="art-note">' + _md(m.group(1))[1] + "</aside>"), safe)
    safe = _SHORT_RE.sub(lambda m: hold(_block_html(m.group(1), m.group(2).replace("&lt;", "<"))), safe)
    md, out = _md(safe)
    for i, frag in enumerate(blocks):
        out = out.replace(f"<p>XBLOCK{i}X</p>", frag)
    # external links open in a new tab; images lazy-load
    out = re.sub(r'<a href="(https?://(?!dipantau\.com)[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', out)
    out = out.replace("<img ", '<img loading="lazy" ')
    out = re.sub(r"<table>", '<div class="table-wrap"><table>', out).replace("</table>", "</table></div>")
    out, faq = _faq_split(out)
    toc = [{"id": t["id"], "name": html.unescape(t["name"]), "level": t["level"]}
           for t0 in md.toc_tokens for t in [t0] + t0.get("children", []) if t["level"] == 2 or not faq
           or t["name"] not in {q for q, _ in faq}]
    if len(_md_cache) > 300:
        _md_cache.clear()
    _md_cache[key] = (out, toc, faq)
    return out, toc, faq


def reading_minutes(body):
    return max(1, math.ceil(len(re.findall(r"\w+", body or "")) / 200))


ARTICLE_FIELDS = ("title", "excerpt", "key_points", "body", "cover_alt", "seo_title", "seo_desc")


def article_langs(a):
    """Languages an article is written in: 'id' (plain columns) and/or 'en' (*_en columns)."""
    keys = a.keys() if hasattr(a, "keys") else a
    out = []
    if (a["title"] or "").strip():
        out.append("id")
    if "title_en" in keys and (a["title_en"] or "").strip():
        out.append("en")
    return out or ["id"]


def article_url(slug, show, langs):
    # Bahasa Indonesia is the main URL; English gets ?lang=en when both versions exist.
    return f"/insight/{slug}" + ("?lang=en" if show == "en" and "id" in langs else "")


def article_view(a, lang):
    """The article in the visitor's language, falling back to the other language when it has no translation."""
    from .engine import fmt_date
    langs = article_langs(a)
    show = lang if lang in langs else langs[0]
    sfx = "_en" if show == "en" else ""
    d = dict(a)
    for f in ARTICLE_FIELDS:
        d[f] = d.get(f + sfx) or ("" if f in ("title", "body") else None)
    tags = [x.strip() for x in (a["tags"] or "").split(",") if x.strip()]
    d.update({
        "lang": show, "langs": langs, "fallback": show != lang, "tags_list": tags,
        "date_fmt": fmt_date(a["published_at"] or a["created"], lang),
        "iso": time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.gmtime((a["published_at"] or a["created"]) + 7 * 3600)),
        "updated_iso": time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.gmtime((a["updated"] or a["created"]) + 7 * 3600)),
        "minutes": reading_minutes(d["body"]),
        "points": [x.strip(" -•\t") for x in (d["key_points"] or "").splitlines() if x.strip(" -•\t")],
        "url": article_url(a["slug"], show, langs),
        "url_id": f"/insight/{a['slug']}" if "id" in langs else None,
        "url_en": article_url(a["slug"], "en", langs) if "en" in langs else None,
    })
    return d


# ---------------------------------------------------------------------------- schema.org (JSON-LD)

def ld(obj):
    """Serialize JSON-LD safely for a <script type="application/ld+json"> block."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def org_schema(store, base):
    p = profile(store)
    return {
        "@type": "Organization", "@id": base + "/#org", "name": p["legal_name"], "url": base + "/",
        "logo": base + "/static/img/app-icon.svg", "email": p["email"], "telephone": p["phone"],
        "address": [{"@type": "PostalAddress", "streetAddress": a["text"], "addressCountry": "ID", "name": a["label"]}
                    for a in p["addresses"]],
        "contactPoint": [{"@type": "ContactPoint", "contactType": "customer support", "telephone": p["whatsapp"],
                          "email": p["email"], "availableLanguage": ["Indonesian", "English"], "areaServed": "ID"}],
        "sameAs": [u for u in p["socials"].values() if u] + ([p["website"]] if p.get("website") else []),
        "brand": {"@type": "Brand", "name": "diPantau"},
    }


def home_schema(store, base, lang):
    s = seo(store)
    offers = [{"@type": "Offer", "name": f"{bl.PLAN_NAMES[p]} {c}", "price": bl.PLANS[p][c], "priceCurrency": "IDR",
               "category": "subscription", "url": base + f"/signup?plan={p}&cycle={c}"}
              for p in bl.PAID for c in ("monthly", "yearly")]
    offers.insert(0, {"@type": "Offer", "name": "Free", "price": 0, "priceCurrency": "IDR", "category": "free",
                      "url": base + "/signup?plan=free"})
    graph = [
        org_schema(store, base),
        {"@type": "WebSite", "@id": base + "/#site", "url": base + "/", "name": s["site_name"],
         "publisher": {"@id": base + "/#org"}, "inLanguage": ["id-ID", "en"]},
        {"@type": "SoftwareApplication", "name": "diPantau", "url": base + "/", "applicationCategory": "BusinessApplication",
         "operatingSystem": "Web", "publisher": {"@id": base + "/#org"},
         "description": s["pages"]["home"]["desc_" + lang], "offers": offers},
    ]
    if s["faq"]:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q_" + lang], "acceptedAnswer": {"@type": "Answer", "text": f["a_" + lang]}}
            for f in s["faq"] if f.get("q_" + lang) and f.get("a_" + lang)]})
    return ld({"@context": "https://schema.org", "@graph": graph})


def article_schema(store, base, a):
    return ld({"@context": "https://schema.org", "@graph": [
        {"@type": "BlogPosting", "headline": a["title"], "description": a["seo_desc"] or a["excerpt"],
         "datePublished": a["iso"], "dateModified": a["updated_iso"], "inLanguage": "id-ID" if a["lang"] == "id" else "en",
         **({"translationOfWork": {"@id": base + a["url_id"]}} if a["lang"] == "en" and a["url_id"] else {}),
         "author": {"@type": "Person", "name": a["author"] or "Tim diPantau"},
         "publisher": {"@id": base + "/#org"}, "mainEntityOfPage": base + a["url"],
         "image": base + (a["cover"] or "/static/img/og-image.png"), "keywords": a["tags"] or "",
         "articleSection": a["category"] or "Insight", "wordCount": len(re.findall(r"\w+", a["body"] or ""))},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "diPantau", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": "Insight", "item": base + "/insight"},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": base + a["url"]}]},
        org_schema(store, base),
    ] + ([{"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
        for q, ans in article_faq(a["body"])]}] if article_faq(a["body"]) else [])})


def contact_schema(store, base):
    return ld({"@context": "https://schema.org", "@graph": [
        {"@type": "ContactPage", "url": base + "/kontak", "about": {"@id": base + "/#org"}}, org_schema(store, base)]})


def legal_schema(store, base, path, title, lang, updated_iso):
    return ld({"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "url": base + path, "inLanguage": "id-ID" if lang == "id" else "en",
         "dateModified": updated_iso, "publisher": {"@id": base + "/#org"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "diPantau", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": title, "item": base + path}]},
        org_schema(store, base)]})


# ---------------------------------------------------------------------------- crawler files

def robots_txt(store, base):
    s = seo(store)
    lines = ["User-agent: *"]
    lines += ["Disallow: /"] if s["noindex"] else ["Allow: /", "Disallow: /app/", "Disallow: /login", "Disallow: /lang/"]
    ai = ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot", "PerplexityBot",
          "Google-Extended", "Applebot-Extended", "CCBot", "meta-externalagent")
    for bot in ai:
        lines += ["", f"User-agent: {bot}", "Disallow: /" if (not s["allow_ai"] or s["noindex"]) else "Allow: /",
                  "Disallow: /app/" if s["allow_ai"] and not s["noindex"] else ""]
    if s["robots_extra"].strip():
        lines += ["", s["robots_extra"].strip()]
    lines += ["", f"Sitemap: {base}/sitemap.xml", ""]
    return "\n".join(x for x in lines if x is not None)


def sitemap_xml(store, base):
    def url(loc, mod, prio, freq, alts=None):
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{hl}" href="{html.escape(base + u)}"/>'
                        for hl, u in (alts or {}).items())
        return (f"<url><loc>{html.escape(base + loc)}</loc>{links}<lastmod>{time.strftime('%Y-%m-%d', time.gmtime(mod))}</lastmod>"
                f"<changefreq>{freq}</changefreq><priority>{prio}</priority></url>")

    def both(path, mod, prio, freq):
        alts = {"id": path, "en": path + "?lang=en", "x-default": path}
        return [url(path, mod, prio, freq, alts), url(path + "?lang=en", mod, prio, freq, alts)]

    now = time.time()
    arts = store.articles(status="published", limit=1000)
    latest = max([a["updated"] or a["created"] for a in arts] or [now])
    items = (both("/", now, "1.0", "weekly") + both("/insight", latest, "0.8", "daily")
             + both("/kontak", now, "0.6", "monthly") + both("/signup", now, "0.7", "monthly")
             + both("/mcp-server", now, "0.7", "monthly") + both("/use-cases", now, "0.8", "monthly")
             + sum((both(f"/use-cases/{s}", now, "0.8", "monthly") for s in usecases.ORDER), [])
             + both("/privasi", now, "0.3", "yearly") + both("/cookie", now, "0.3", "yearly")
             + both("/syarat-referral", now, "0.3", "yearly"))
    for a in arts:
        mod, langs = a["updated"] or a["created"], article_langs(a)
        if len(langs) == 2:
            items += both(f"/insight/{a['slug']}", mod, "0.7", "monthly")
        else:
            items.append(url(f"/insight/{a['slug']}", mod, "0.7", "monthly"))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">' + "".join(items) + "</urlset>\n")


def llms_txt(store, base):
    """llms.txt (llmstxt.org): a plain summary for AI assistants and answer engines."""
    s, p = seo(store), profile(store)
    out = [f"# {s['site_name']}", "", f"> {s['llms_intro'].strip()}", ""]
    out += ["## Key facts", f"- Company: {p['legal_name']} ({p['website']})",
            f"- Free plan: Rp 0 forever, {bl.PLANS['free']['sites']} website{'' if bl.PLANS['free']['sites'] == 1 else 's'} "
            "checked every 5 minutes, Telegram and e-mail alerts, no credit card.",
            f"- Plans: Basic {bl.rupiah(bl.PLANS['basic']['monthly'])}/month or {bl.rupiah(bl.PLANS['basic']['yearly'])}/year "
            f"({bl.PLANS['basic']['sites']} websites, {bl.PLANS['basic']['contacts']} alert contact, checks every "
            f"{'minute' if bl.PLANS['basic']['interval'] <= 60 else str(bl.PLANS['basic']['interval'] // 60) + ' minutes'}); Business {bl.rupiah(bl.PLANS['business']['monthly'])}/month or "
            f"{bl.rupiah(bl.PLANS['business']['yearly'])}/year ({bl.PLANS['business']['sites']} websites, "
            f"{bl.PLANS['business']['contacts']} alert contacts, checks every minute); Managed priced per agency.",
            f"- Free trial: {bl.TRIAL_DAYS} days on a paid plan; an unpaid plan falls back to Free instead of stopping.",
            "- Alerts: WhatsApp, Telegram, e-mail. Also SSL-expiry reminders and keyword (defacement) checks.",
            "- Payment: QRIS or bank transfer in Rupiah.",
            f"- AI agents: MCP server at {base}/mcp (Streamable HTTP; OAuth sign-in or API key). Tools to read status, "
            "uptime and incidents and to add, change, pause or delete monitors.",
            f"- Contact: {p['email']} · WhatsApp {p['whatsapp']} · {p['phone']}"]
    out += [f"- Office: {a['label']}: {a['text']}" for a in p["addresses"]]
    out += ["", "## Pages", f"- [Home and pricing]({base}/): what diPantau does, plans and FAQ",
            f"- [Insight]({base}/insight): articles on uptime, performance and website security",
            f"- [MCP server for AI agents]({base}/mcp-server?lang=en): connect Claude, ChatGPT, Cursor and other agents; tools and setup",
            f"- [Use cases]({base}/use-cases?lang=en): how software houses, agencies, web studios, startups and corporate IT use diPantau",
            *[f"- [{usecases.PAGES[s]['en']['title']}]({base}/use-cases/{s}?lang=en): {usecases.PAGES[s]['en']['desc']}" for s in usecases.ORDER],
            f"- [Contact]({base}/kontak): addresses, phone, WhatsApp and contact form",
            f"- [Sign up]({base}/signup): start a free trial"]
    arts = store.articles(status="published", limit=50)
    if arts:
        views = [article_view(a, "en") for a in arts]  # English where translated
        out += ["", "## Articles"] + [f"- [{v['title']}]({base}{v['url']}): {v['excerpt'] or ''}".rstrip(": ")
                                      for v in views]
    if s["faq"]:
        out += ["", "## FAQ"]
        for f in s["faq"]:
            if f.get("q_en") and f.get("a_en"):
                out += [f"### {f['q_en']}", f["a_en"], ""]
    return "\n".join(out).strip() + "\n"


def meta(store, request_path, lang, page=None, title=None, desc=None, image=None, og_type="website", noindex=False,
         alternates=True):
    """Title, description, canonical, social tags for one public page."""
    s = seo(store)
    base = cfg.BASE_URL.rstrip("/")
    pg = s["pages"].get(page, {}) if page else {}
    title = title or pg.get("title_" + lang) or s["site_name"]
    full = s["title_template"].replace("{title}", title) if page != "home" or title != s["site_name"] else title
    if page == "home":
        full = f"{s['site_name']}: {title}"
    path = request_path.split("?")[0]
    img = image or s["og_image"] or "/static/img/og-image.png"
    return {
        "title": full, "description": (desc or pg.get("desc_" + lang) or "")[:300], "keywords": s["keywords"],
        # Pages exist in both languages (?lang=en); an article only when it has been translated.
        "canonical": base + path + ("?lang=en" if lang == "en" and alternates else ""),
        "alt_id": base + path if alternates else None,
        "alt_en": base + path + "?lang=en" if alternates else None,
        "image": img if img.startswith("http") else base + img,
        "og_type": og_type, "site_name": s["site_name"], "locale": "id_ID" if lang == "id" else "en_US",
        "google_verify": s["google_verify"], "bing_verify": s["bing_verify"],
        "robots": "noindex, nofollow" if (s["noindex"] or noindex) else "index, follow, max-image-preview:large",
    }


# ------------------------------------------------------------------ client logos (homepage strip)
def clients(store):
    """{"on": bool, "items": [{"name", "img", "url"}]} for the homepage logo strip, managed in Admin -> Clients."""
    try:
        d = json.loads(store.get_setting("clients") or "{}")
    except (ValueError, TypeError):
        d = {}
    items = [i for i in d.get("items", []) if isinstance(i, dict) and i.get("img", "").startswith("/media/") and i.get("name")]
    return {"on": bool(d.get("on", True)), "items": items}


def save_clients(store, data):
    store.set_setting("clients", json.dumps({"on": bool(data["on"]), "items": data["items"]}, ensure_ascii=False))
