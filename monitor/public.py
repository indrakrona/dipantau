"""Public pages beyond the landing page: Insight (articles), contact, media, sitemap/robots/llms.txt."""

import re
import time
from pathlib import Path

from aiohttp import web

from . import settings as cfg
from . import legal, site, usecases
from . import billing as bl
from .i18n import t

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MEDIA_DIR = Path(cfg.DB_PATH).parent / "media"
MEDIA_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp", "gif": "image/gif"}
PER_PAGE = 9
TOPICS = ("demo", "pricing", "managed", "support", "partnership", "other")


def image_ext(blob):
    if blob.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if blob.startswith(b"\x89PNG"):
        return "png"
    if blob[:4] == b"RIFF" and blob[8:12] == b"WEBP":
        return "webp"
    if blob[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    return None


async def _moved(location):
    raise web.HTTPMovedPermanently(location)


def routes(c):
    store = c.store

    def base():
        return cfg.BASE_URL.rstrip("/")

    # insight -----------------------------------------------------------------
    async def insight_list(request):
        lang = c.lang_of(request)
        cat = request.query.get("c", "")[:60]
        try:
            page = max(1, int(request.query.get("page", "1")))
        except ValueError:
            page = 1
        total = store.count_articles("published", cat or None)
        rows = [site.article_view(a, lang) for a in store.articles("published", cat or None, PER_PAGE, (page - 1) * PER_PAGE)]
        featured = None
        if page == 1 and not cat and rows:
            featured = next((r for r in rows if r["featured"]), rows[0])
            rows = [r for r in rows if r["id"] != featured["id"]]
        pages = max(1, -(-total // PER_PAGE))
        m = site.meta(store, request.path, lang, page="insight")
        if cat:
            m["title"] = site.seo(store)["title_template"].replace("{title}", f"{cat} · Insight")
        return c.render(request, "insight.html", meta=m, featured=featured, rows=rows, cat=cat, page=page, pages=pages,
                        categories=store.article_categories())

    async def insight_article(request):
        lang = c.lang_of(request)
        a = store.article_by_slug(request.match_info["slug"])
        user = request.get("user")
        is_admin = bool(user and user["is_admin"])
        if not a or (not is_admin and (a["status"] != "published" or (a["published_at"] or 0) > time.time())):
            raise web.HTTPNotFound(text="Artikel tidak ditemukan")
        if not is_admin:
            store.add_view(a["id"])
        art = site.article_view(a, lang)
        body_html, toc = site.render_markdown(art["body"])
        m = site.meta(store, request.path, art["lang"], title=art["seo_title"] or art["title"],
                      desc=art["seo_desc"] or art["excerpt"], image=a["cover"], og_type="article",
                      noindex=a["status"] != "published", alternates=len(art["langs"]) == 2)
        return c.render(request, "article.html", meta=m, a=art, body_html=body_html, toc=toc,
                        related=[site.article_view(r, lang) for r in store.related_articles(a)],
                        schema=site.article_schema(store, base(), art), preview=a["status"] != "published",
                        share_url=base() + art["url"])

    # contact -----------------------------------------------------------------
    # ------------------------------------------------------------------ use cases
    async def usecases_index(request):
        lang = c.lang_of(request)
        b = base()
        page_url = b + "/use-cases" + ("?lang=en" if lang == "en" else "")
        m = site.meta(store, request.path, lang, title=t(lang, "uc_index_title"), desc=t(lang, "uc_index_desc"))
        items = usecases.cards(lang)
        schema = site.ld({"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "@id": page_url + "#page", "url": page_url, "name": m["title"],
             "description": m["description"], "inLanguage": "id-ID" if lang == "id" else "en",
             "isPartOf": {"@id": b + "/#website"}},
            {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": x["name"],
                 "url": f"{b}/use-cases/{x['slug']}" + ("?lang=en" if lang == "en" else "")} for i, x in enumerate(items)]},
        ]})
        return c.render(request, "usecases.html", meta=m, schema=schema, items=items)

    async def usecase_page(request):
        lang = c.lang_of(request)
        slug = request.match_info["slug"]
        uc = usecases.get(slug)
        if not uc:
            raise web.HTTPNotFound()
        p = uc[lang]
        b = base()
        page_url = f"{b}/use-cases/{slug}" + ("?lang=en" if lang == "en" else "")
        m = site.meta(store, request.path, lang, title=p["title"], desc=p["desc"])
        plan = uc["plan"]
        lim = bl.PLANS[plan]
        plan_card = {"key": plan, "name": bl.PLAN_NAMES[plan], "sites": lim["sites"], "contacts": lim["contacts"],
                     "price": bl.rupiah(lim["monthly"]) if plan in bl.PAID else None, "why": p["plan_why"]}
        others = [x for x in usecases.cards(lang) if x["slug"] != slug]
        schema = site.ld({"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "@id": page_url + "#page", "url": page_url, "name": m["title"],
             "description": m["description"], "inLanguage": "id-ID" if lang == "id" else "en",
             "isPartOf": {"@id": b + "/#website"}, "audience": {"@type": "BusinessAudience", "name": p["name"]},
             "about": {"@type": "Service", "name": "diPantau website uptime monitoring",
                       "provider": {"@type": "Organization", "@id": b + "/#org"}, "areaServed": "ID",
                       "audience": {"@type": "BusinessAudience", "name": p["name"]}}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "diPantau", "item": b + "/"},
                {"@type": "ListItem", "position": 2, "name": t(lang, "nav_usecases"), "item": b + "/use-cases"},
                {"@type": "ListItem", "position": 3, "name": p["name"], "item": page_url}]},
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q,
                                                  "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]},
        ]})
        name = p["name"]
        who = name if name[:2].isupper() else name[0].lower() + name[1:]  # "IT korporat" keeps its capitals
        return c.render(request, "usecase.html", meta=m, schema=schema, uc=uc, p=p, slug=slug, plan=plan_card, others=others,
                        who=who)

    async def contact_page(request, error=None, values=None, status=200):
        lang = c.lang_of(request)
        return c.render(request, "contact.html", status, meta=site.meta(store, request.path, lang, page="contact"),
                        schema=site.contact_schema(store, base()), error=error, values=values or {},
                        topics=TOPICS, sent=request.query.get("sent") == "1", ts=int(time.time()),
                        request_topic=request.query.get("topic") if request.query.get("topic") in TOPICS else None,
                        map_link=site.map_link)

    async def contact_post(request):
        lang = c.lang_of(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        values = {k: data.get(k, "")[:2000 if k == "message" else 200] for k in
                  ("name", "email", "phone", "company", "topic", "message")}
        # Spam traps: a hidden field people leave empty, and a minimum time on the page.
        try:
            elapsed = time.time() - int(data.get("ts", "0"))
        except ValueError:
            elapsed = 0
        if data.get("website") or elapsed < 3:
            c.redirect("/kontak", sent="1")  # pretend success to bots
        if not values["name"] or len(values["name"]) < 2:
            return await contact_page(request, t(lang, "err_name"), values, 400)
        if not EMAIL_RE.match(values["email"]):
            return await contact_page(request, t(lang, "err_email"), values, 400)
        if len(values["message"]) < 10:
            return await contact_page(request, t(lang, "ct_err_message"), values, 400)
        ip = c.client_ip(request)
        if store.recent_messages_from(ip, time.time() - 3600) >= 5:
            return await contact_page(request, t(lang, "ct_err_rate"), values, 429)
        from . import abuse
        if not await abuse.turnstile_ok(c.notifier.session, store, data.get("cf-turnstile-response"), ip):
            return await contact_page(request, t(lang, "err_human"), values, 400)
        if values["topic"] not in TOPICS:
            values["topic"] = "other"
        mid = store.add_message(ip=ip, **values)
        if c.billing:
            import asyncio
            kw = dict(app=cfg.APP_NAME, name=values["name"], email=values["email"], phone=values["phone"] or "-",
                      company=values["company"] or "-", topic=t("id", "ct_topic_" + values["topic"]),
                      message=values["message"], link=f"{cfg.BASE_URL}/app/admin/messages/{mid}")
            asyncio.create_task(c.billing.tell_admins(t("id", "ct_notify_s", **kw), t("id", "ct_notify_t", **kw)))
        c.redirect("/kontak", sent="1")

    async def contact_redirect(request):
        raise web.HTTPMovedPermanently("/kontak")

    # media + crawler files -------------------------------------------------
    async def media(request):
        name = request.match_info["name"]
        ext = name.rsplit(".", 1)[-1]
        path = MEDIA_DIR / name
        if "/" in name or ext not in MEDIA_TYPES or not path.is_file():
            raise web.HTTPNotFound()
        return web.Response(body=path.read_bytes(), content_type=MEDIA_TYPES[ext],
                            headers={"Cache-Control": "public, max-age=2592000, immutable"})

    async def media_thumb(request):
        name = request.match_info["name"]
        path = MEDIA_DIR / "thumbs" / (name + ".webp")
        if not path.is_file():
            raise web.HTTPNotFound()
        return web.Response(body=path.read_bytes(), content_type="image/webp",
                            headers={"Cache-Control": "public, max-age=2592000, immutable"})

    async def legal_page(request):
        which = {"/privasi": "privacy", "/cookie": "cookies", "/syarat-referral": "referral"}[request.path]
        lang = c.lang_of(request)
        prof = site.profile(store)
        md = legal.render(store, which, lang, prof)
        body_html, toc = site.render_markdown(md)
        title = t(lang, which + "_title")
        m = site.meta(store, request.path, lang, title=f"{title} | {cfg.APP_NAME}", desc=t(lang, which + "_desc"))
        upd = legal.get(store)[which].get("updated") or time.time()
        iso = time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.gmtime(upd + 7 * 3600))
        return c.render(request, "legal.html", page="legal", which=which, title=title, body_html=body_html, toc=toc,
                        meta=m, schema=site.legal_schema(store, base(), request.path, title, lang, iso))

    async def consent(request):
        data = await c.form(request) if request.content_type != "application/json" else await request.json()
        if request.content_type != "application/json":
            c.check_csrf(request, data)
        choice = str(data.get("choice", ""))
        cats = legal.categories(store)
        if choice == "all":
            a, mk = "analytics" in cats, "marketing" in cats
        elif choice == "none":
            a = mk = False
        else:
            choice = "custom"
            a = bool(data.get("analytics")) and data.get("analytics") not in ("0", "false", False) and "analytics" in cats
            mk = bool(data.get("marketing")) and data.get("marketing") not in ("0", "false", False) and "marketing" in cats
        ver = int(legal.get(store)["banner"].get("version") or 1)
        user = request.get("user")
        store.log_consent(choice=choice, analytics=int(a), marketing=int(mk), version=ver,
                          ip_hash=legal.ip_hash(c.client_ip(request)), user_id=user["id"] if user else None)
        value = f"v{ver}.a{int(a)}.m{int(mk)}"
        if request.content_type == "application/json":
            resp = web.json_response({"ok": True, "consent": value})
        else:
            back = data.get("next") or "/"
            if not str(back).startswith("/") or str(back).startswith("//"):
                back = "/"
            resp = web.HTTPSeeOther(back)
        resp.set_cookie(legal.CONSENT_COOKIE, value, max_age=legal.CONSENT_DAYS * 86400, samesite="Lax",
                        secure=cfg.SECURE_COOKIES, path="/")
        if isinstance(resp, web.HTTPException):
            raise resp
        return resp

    async def robots(request):
        return web.Response(text=site.robots_txt(store, base()), content_type="text/plain")

    async def sitemap(request):
        return web.Response(text=site.sitemap_xml(store, base()), content_type="application/xml")

    async def llms(request):
        return web.Response(text=site.llms_txt(store, base()), content_type="text/plain", charset="utf-8")

    return [
        web.get("/use-cases", usecases_index),
        web.get(r"/use-cases/{slug:[a-z\-]+}", usecase_page),
        web.get("/solusi", lambda r: _moved("/use-cases")),
        web.get("/insight", insight_list),
        web.get(r"/insight/{slug:[a-z0-9\-]+}", insight_article),
        web.get("/kontak", contact_page), web.post("/kontak", contact_post),
        web.get("/privasi", legal_page), web.get("/cookie", legal_page), web.get("/syarat-referral", legal_page),
        web.get("/referral-terms", lambda r: _moved("/syarat-referral?lang=en")), web.post("/consent", consent),
        web.get("/privacy", lambda r: _moved("/privasi?lang=en")), web.get("/kebijakan-privasi", lambda r: _moved("/privasi")),
        web.get("/cookies", lambda r: _moved("/cookie?lang=en")), web.get("/kebijakan-cookie", lambda r: _moved("/cookie")),
        web.get("/contact", contact_redirect),
        web.get(r"/media/{name:[A-Za-z0-9_\-]+\.(jpg|png|webp|gif)}", media),
        web.get(r"/media/thumbs/{name:[A-Za-z0-9_\-]+\.(jpg|png|webp|gif)}.webp", media_thumb),
        web.get("/robots.txt", robots), web.get("/sitemap.xml", sitemap), web.get("/llms.txt", llms),
    ]
