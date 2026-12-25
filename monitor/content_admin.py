"""Admin pages for the public site: Insight articles, media uploads, contact messages, SEO & GEO, company profile."""

import datetime as dt
import json
import re
import secrets
import time

from aiohttp import web

from . import legal
from . import media as media_mod
from . import settings as cfg
from . import site
from .i18n import t
from .public import MEDIA_DIR, image_ext

MAX_IMAGE = 5 * 1024 * 1024


def routes(c):
    store = c.store

    def need_admin(request):
        if not request["user"]["is_admin"]:
            raise web.HTTPNotFound()
        return request["user"]

    def log(request, action, target=None, detail=None):
        store.log_admin(request["user"]["id"], action, target, detail)

    async def read_multipart(request, file_field="file", limit=MAX_IMAGE):
        fields, blob, too_big = {}, b"", False
        reader = await request.multipart()
        async for part in reader:
            if part.name == file_field and part.filename:
                while True:
                    chunk = await part.read_chunk(65536)
                    if not chunk:
                        break
                    blob += chunk
                    if len(blob) > limit:
                        too_big = True
                        break
            elif part.name:
                fields[part.name] = (await part.text())[:100_000]
        return fields, blob, too_big

    async def read_files(request, limit=MAX_IMAGE, max_files=20):
        """Multipart with several image files: returns (fields, [(filename, blob or None if too big)])."""
        fields, files = {}, []
        reader = await request.multipart()
        async for part in reader:
            if part.filename:
                blob, big = b"", False
                while True:
                    chunk = await part.read_chunk(65536)
                    if not chunk:
                        break
                    blob += chunk
                    if len(blob) > limit:
                        big = True
                        break
                if len(files) < max_files and (blob or big):
                    files.append((part.filename, None if big else blob))
            elif part.name:
                fields[part.name] = (await part.text())[:2000]
        return fields, files

    def save_image(blob, filename="", request=None, alt_id="", alt_en=""):
        """Store an image in the media library; returns its URL or None."""
        row = media_mod.save(store, blob, filename, request["user"]["id"] if request else None, alt_id, alt_en)
        return media_mod.url(row["name"]) if row else None

    def library_url(value):
        """A cover picked from the library: accept only /media/<file> that exists."""
        m = re.fullmatch(r"/media/([A-Za-z0-9_\-]+\.(?:jpg|png|webp|gif))", (value or "").strip())
        return value.strip() if m and (MEDIA_DIR / m.group(1)).is_file() else None

    # articles ----------------------------------------------------------------
    async def articles(request):
        admin = need_admin(request)
        lang = admin["lang"]
        status = request.query.get("status", "")
        q = request.query.get("q", "")[:100]
        rows = [site.article_view(a, lang) for a in store.articles(status if status in site.ARTICLE_STATUSES else None,
                                                                    limit=500, query=q)]
        counts = {s: store.count_articles(s) for s in site.ARTICLE_STATUSES}
        counts["all"] = sum(counts.values())
        return c.render(request, "admin_articles.html", page="admin_articles", rows=rows, f_status=status, q=q,
                        counts=counts, now=time.time())

    async def article_edit(request, error=None, values=None, status=200):
        admin = need_admin(request)
        aid = request.match_info.get("id")
        a = store.article(int(aid)) if aid else None
        if aid and not a:
            raise web.HTTPNotFound()
        v = dict(a) if a else {"status": "draft", "author": admin["name"], "category": "Tips"}
        if values:
            v.update(values)
        tab = request.query.get("tab")
        start_lang = tab if tab in ("id", "en") else ("en" if (v.get("title_en") and not v.get("title")) else "id")
        pub = v.get("published_at")
        v["published_iso"] = (dt.datetime.fromtimestamp(pub, cfg.TZ).strftime("%Y-%m-%dT%H:%M") if isinstance(pub, (int, float))
                              else (pub or ""))
        cats = sorted({r["category"] for r in store.articles(limit=1000) if r["category"]} | {"Tips", "Keamanan", "Performa", "Panduan", "Berita"})
        return c.render(request, "admin_article.html", status, page="admin_articles", a=a, v=v, error=error,
                        categories=cats, base_url=cfg.BASE_URL.rstrip("/"), start_lang=start_lang)

    async def article_save(request):
        admin = need_admin(request)
        lang = admin["lang"]
        aid = request.match_info.get("id")
        a = store.article(int(aid)) if aid else None
        if aid and not a:
            raise web.HTTPNotFound()
        fields, blob, too_big = await read_multipart(request, "cover_file")
        c.check_csrf(request, fields)
        g = lambda k, n=300: (fields.get(k) or "").strip()[:n]
        values = {
            "category": g("category", 60), "tags": ", ".join(x.strip() for x in g("tags", 300).split(",") if x.strip()),
            "author": g("author", 100), "featured": 1 if fields.get("featured") else 0, "lang": "id",
            "status": g("status") if g("status") in site.ARTICLE_STATUSES else "draft",
        }
        for sx in ("", "_en"):  # Bahasa Indonesia, English
            values.update({
                "title" + sx: g("title" + sx, 200), "excerpt" + sx: g("excerpt" + sx, 400),
                "key_points" + sx: g("key_points" + sx, 2000), "body" + sx: (fields.get("body" + sx) or "")[:200_000],
                "cover_alt" + sx: g("cover_alt" + sx, 200), "seo_title" + sx: g("seo_title" + sx, 120),
                "seo_desc" + sx: g("seo_desc" + sx, 320),
            })
        values["slug"] = site.slugify(g("slug") or values["title"] or values["title_en"])
        if fields.get("action") == "publish":
            values["status"] = "published"
        elif fields.get("action") == "unpublish":
            values["status"] = "draft"
        if not values["title"] and not values["title_en"]:
            return await article_edit(request, t(lang, "art_err_title"), values, 400)
        for sx, name in (("", "Bahasa Indonesia"), ("_en", "English")):
            if values["status"] == "published" and values["title" + sx] and not values["body" + sx].strip():
                return await article_edit(request, t(lang, "art_err_body", version=name), values, 400)
        other = store.article_by_slug(values["slug"])
        if other and (not a or other["id"] != a["id"]):
            values["slug"] = f"{values['slug']}-{secrets.token_hex(2)}"
        cover = library_url(fields.get("cover_url"))
        if fields.get("cover_url") and not cover:
            cover = a["cover"] if a else None  # unknown value: keep what was there
        if blob or too_big:
            url = save_image(blob, "cover", request, values["cover_alt"], values["cover_alt_en"]) if not too_big else None
            if not url:
                values["cover"] = cover
                return await article_edit(request, t(lang, "art_err_image"), values, 400)
            cover = url
        values["cover"] = cover
        when = g("published_at")
        if when:
            try:
                values["published_at"] = dt.datetime.fromisoformat(when).replace(tzinfo=cfg.TZ).timestamp()
            except ValueError:
                return await article_edit(request, t(lang, "art_err_date"), values, 400)
        elif values["status"] == "published":
            values["published_at"] = (a["published_at"] if a and a["published_at"] else None) or time.time()
        else:
            values["published_at"] = a["published_at"] if a else None
        new_id = store.save_article(a["id"] if a else None, **values)
        log(request, "article_" + ("update" if a else "create"), values["slug"], values["status"])
        c.redirect(f"/app/admin/articles/{new_id}", msg="adm_saved", ok="1")

    async def article_delete(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        a = store.article(int(request.match_info["id"]))
        if not a:
            raise web.HTTPNotFound()
        store.delete_article(a["id"])
        log(request, "article_delete", a["slug"])
        c.redirect("/app/admin/articles", msg="adm_deleted_article", ok="1")

    async def article_preview(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        body_html, toc = site.render_markdown(data.get("body", "")[:200_000])
        return web.json_response({"html": body_html, "minutes": site.reading_minutes(data.get("body", ""))})

    async def media_upload(request):
        need_admin(request)
        fields, files = await read_files(request)
        c.check_csrf(request, fields)
        lang = request["user"]["lang"]
        saved, failed = [], []
        for filename, blob in files:
            row = media_mod.save(store, blob, filename, request["user"]["id"]) if blob else None
            (saved if row else failed).append(row or filename)
        if saved:
            log(request, "media_upload", ", ".join(r["name"] for r in saved))
        wants_json = request.headers.get("X-Requested-With") == "fetch" or request.path == "/app/admin/media"
        if wants_json:
            items = [media_item(r) for r in saved]
            if not items:
                return web.json_response({"error": t(lang, "art_err_image"), "failed": failed}, status=400)
            first = items[0]
            alt = re.sub(r"[\[\]]", "", fields.get("alt", "") or first["title"])[:100]
            return web.json_response({"items": items, "failed": failed, "url": first["url"],
                                      "markdown": f"![{alt}]({first['url']})"})
        if failed and not saved:
            c.redirect("/app/admin/media", notice=t(lang, "art_err_image"))
        c.redirect("/app/admin/media", msg="media_uploaded", ok="1")

    def media_item(r):
        v = media_mod.view(r)
        return {k: v[k] for k in ("id", "name", "url", "thumb", "title", "alt_id", "alt_en", "width", "height", "size")}

    # media library -------------------------------------------------------------
    MEDIA_PER_PAGE = 48

    def media_rows(q="", f=""):
        used = media_mod.usage(store)
        rows = []
        for r in store.media_list(q, limit=5000):
            v = media_mod.view(r)
            v["used"] = used.get(r["name"], [])
            rows.append(v)
        counts = {"unused": sum(1 for r in rows if not r["used"]), "noalt": sum(1 for r in rows if not (r["alt_id"] and r["alt_en"]))}
        if f == "unused":
            rows = [r for r in rows if not r["used"]]
        elif f == "noalt":
            rows = [r for r in rows if not (r["alt_id"] and r["alt_en"])]
        return rows, counts

    async def media_page(request):
        need_admin(request)
        q, f = request.query.get("q", "")[:100], request.query.get("f", "")
        f = f if f in ("unused", "noalt") else ""
        try:
            page = max(1, int(request.query.get("page", "1")))
        except ValueError:
            page = 1
        rows, counts = media_rows(q, f)
        allrows = store.media_list("", limit=5000)
        pages = max(1, -(-len(rows) // MEDIA_PER_PAGE))
        return c.render(request, "admin_media.html", page="admin_media", q=q, f=f, page_no=page,
                        rows=rows[(page - 1) * MEDIA_PER_PAGE: page * MEDIA_PER_PAGE], pages=pages,
                        total=len(allrows), total_size=media_mod.human_size(sum(r["bytes"] or 0 for r in allrows)),
                        n_unused=counts["unused"], n_noalt=counts["noalt"], base_url=cfg.BASE_URL.rstrip("/"))

    async def media_json(request):
        need_admin(request)
        q = request.query.get("q", "")[:100]
        try:
            page = max(1, int(request.query.get("page", "1")))
        except ValueError:
            page = 1
        per = 24
        rows = store.media_list(q, limit=per + 1, offset=(page - 1) * per)
        return web.json_response({"items": [media_item(r) for r in rows[:per]], "more": len(rows) > per})

    async def media_view(request, m=None):
        admin = need_admin(request)
        m = store.media_get(int(request.match_info["id"]))
        if not m:
            raise web.HTTPNotFound()
        v = media_mod.view(m)
        v["when"] = c.fmt_time(m["created"], admin["lang"])
        return c.render(request, "admin_media_item.html", page="admin_media", m=v,
                        used=media_mod.usage(store).get(m["name"], []), base_url=cfg.BASE_URL.rstrip("/"))

    async def media_save(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        m = store.media_get(int(request.match_info["id"]))
        if not m:
            raise web.HTTPNotFound()
        g = lambda k, n: (data.get(k) or "").strip()[:n]
        store.update_media(m["id"], g("title", 120), g("alt_id", 200), g("alt_en", 200))
        log(request, "media_update", m["name"])
        c.redirect(f"/app/admin/media/{m['id']}", msg="adm_saved", ok="1")

    async def media_delete(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        m = store.media_get(int(request.match_info["id"]))
        if not m:
            raise web.HTTPNotFound()
        media_mod.delete(store, m)
        log(request, "media_delete", m["name"])
        c.redirect("/app/admin/media", msg="media_deleted", ok="1")

    # messages ----------------------------------------------------------------
    async def messages(request):
        admin = need_admin(request)
        status = request.query.get("status", "")
        rows = [{**dict(m), "when": c.fmt_time(m["created"], admin["lang"])}
                for m in store.messages(status if status in ("new", "read", "done") else None)]
        return c.render(request, "admin_messages.html", page="admin_messages", rows=rows, f_status=status)

    async def message_view(request):
        admin = need_admin(request)
        m = store.message(int(request.match_info["id"]))
        if not m:
            raise web.HTTPNotFound()
        if m["status"] == "new":
            store.set_message_status(m["id"], "read")
        return c.render(request, "admin_message.html", page="admin_messages",
                        m={**dict(m), "when": c.fmt_time(m["created"], admin["lang"])}, wa=site.wa_digits(m["phone"]))

    async def message_action(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        m = store.message(int(request.match_info["id"]))
        if not m:
            raise web.HTTPNotFound()
        action = request.match_info["action"]
        if action == "delete":
            store.delete_message(m["id"])
            log(request, "message_delete", m["email"])
            c.redirect("/app/admin/messages", msg="adm_saved", ok="1")
        store.set_message_status(m["id"], {"done": "done", "new": "new", "read": "read"}[action])
        c.redirect(f"/app/admin/messages/{m['id']}", msg="adm_saved", ok="1")

    # SEO & GEO -----------------------------------------------------------------
    async def seo_page(request):
        need_admin(request)
        s = site.seo(store)
        return c.render(request, "admin_seo.html", page="admin_seo", s=s, pages=site.PAGES,
                        faq=s["faq"] + [{}, {}], base_url=cfg.BASE_URL.rstrip("/"),
                        n_articles=store.count_articles("published"))

    async def seo_save(request):
        need_admin(request)
        fields, blob, too_big = await read_multipart(request, "og_file")
        c.check_csrf(request, fields)
        s = site.seo(store)
        which = request.match_info["which"]
        g = lambda k, n=300: (fields.get(k) or "").strip()[:n]
        if which == "global":
            s.update(site_name=g("site_name", 80) or "diPantau.com",
                     title_template=g("title_template", 120) if "{title}" in g("title_template", 120) else "{title} | diPantau.com",
                     keywords=g("keywords", 500), allow_ai=bool(fields.get("allow_ai")), noindex=bool(fields.get("noindex")),
                     google_verify=re.sub(r"[^A-Za-z0-9_\-]", "", g("google_verify", 120)),
                     bing_verify=re.sub(r"[^A-Za-z0-9_\-]", "", g("bing_verify", 120)),
                     robots_extra=g("robots_extra", 2000))
            if blob:
                url = save_image(blob, "social image", request) if not too_big else None
                if not url:
                    c.redirect("/app/admin/seo", notice=t(request["user"]["lang"], "art_err_image"))
                s["og_image"] = url
            if fields.get("og_reset"):
                s["og_image"] = site.DEFAULT_SEO["og_image"]
        elif which == "pages":
            for p in site.PAGES:
                for k in ("title_id", "title_en", "desc_id", "desc_en"):
                    s["pages"].setdefault(p, {})[k] = g(f"{p}_{k}", 320)
        elif which == "faq":
            faq = []
            for i in range(30):
                row = {k: g(f"faq{i}_{k}", 1500) for k in ("q_id", "a_id", "q_en", "a_en")}
                if row["q_id"] or row["q_en"]:
                    faq.append(row)
            s["faq"] = faq
        elif which == "llms":
            s["llms_intro"] = g("llms_intro", 3000)
        else:
            raise web.HTTPNotFound()
        store.set_setting("seo", json.dumps(s, ensure_ascii=False))
        log(request, "seo_" + which)
        c.redirect("/app/admin/seo#" + which, msg="adm_saved", ok="1")

    # company profile ---------------------------------------------------------
    async def company_page(request):
        need_admin(request)
        p = site.profile(store)
        return c.render(request, "admin_company.html", page="admin_company", p=p,
                        addresses=(p["addresses"] + [{}, {}, {}])[:4], socials=site.SOCIAL_NAMES)

    async def company_save(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        g = lambda k, n=300: (data.get(k) or "").strip()[:n]
        url = lambda v: v if not v or v.startswith(("https://", "http://")) else "https://" + v
        p = {
            "legal_name": g("legal_name", 120) or site.DEFAULT_PROFILE["legal_name"], "brand": g("brand", 60),
            "website": url(g("website", 200)), "email": g("email", 120), "phone": g("phone", 40),
            "whatsapp": g("whatsapp", 40), "hours_id": g("hours_id", 120), "hours_en": g("hours_en", 120),
            "addresses": [{"label": g(f"addr{i}_label", 60), "text": g(f"addr{i}_text", 300)}
                          for i in range(4) if g(f"addr{i}_text", 300)],
            "socials": {k: url(g("social_" + k, 200)) for k in site.SOCIAL_NAMES},
        }
        store.set_setting("company_profile", json.dumps(p, ensure_ascii=False))
        cfg.COMPANY_NAME = p["legal_name"]
        log(request, "company_profile", p["legal_name"])
        c.redirect("/app/admin/company", msg="adm_saved", ok="1")

    # client logos (homepage strip) ---------------------------------------------
    async def clients_page(request):
        need_admin(request)
        return c.render(request, "admin_clients.html", page="admin_clients", cl=site.clients(store))

    async def clients_add(request):
        need_admin(request)
        lang = request["user"]["lang"]
        fields, files = await read_files(request)
        c.check_csrf(request, fields)
        name = (fields.get("name") or "").strip()[:80]
        link = (fields.get("url") or "").strip()[:200]
        if link and not link.startswith(("https://", "http://")):
            link = "https://" + link
        img = (fields.get("media") or "").strip()
        if not re.fullmatch(r"/media/[A-Za-z0-9_\-]+\.(?:png|webp|jpg|gif)", img):
            img = ""
        blob = next((b for _, b in files if b), None)
        if blob:
            row = media_mod.save(store, blob, (files[0][0] if files else "") or name, request["user"]["id"], alt_id=name, alt_en=name)
            img = media_mod.url(row["name"]) if row else ""
        wants_json = request.headers.get("X-Requested-With") == "fetch"
        if not name or not img:
            if wants_json:
                return web.json_response({"error": t(lang, "cl_err")}, status=400)
            c.redirect("/app/admin/clients", notice=t(lang, "cl_err"))
        cl = site.clients(store)
        cl["items"] = [i for i in cl["items"] if i["name"].lower() != name.lower()] + [{"name": name, "img": img, "url": link}]
        site.save_clients(store, cl)
        log(request, "client_add", name)
        if wants_json:
            return web.json_response({"ok": True, "count": len(cl["items"])})
        c.redirect("/app/admin/clients", msg="adm_saved", ok="1")

    async def clients_action(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        cl = site.clients(store)
        act = request.match_info["action"]
        if act == "toggle":
            cl["on"] = data.get("on") == "1"
        else:
            try:
                i = int(data.get("i", ""))
                assert 0 <= i < len(cl["items"])
            except (ValueError, AssertionError):
                raise web.HTTPBadRequest()
            it = cl["items"]
            if act == "delete":
                log(request, "client_delete", it.pop(i)["name"])
            elif act == "up" and i > 0:
                it[i - 1], it[i] = it[i], it[i - 1]
            elif act == "down" and i < len(it) - 1:
                it[i + 1], it[i] = it[i], it[i + 1]
        site.save_clients(store, cl)
        c.redirect("/app/admin/clients", msg="adm_saved", ok="1")

    # privacy & cookies ---------------------------------------------------------
    async def legal_admin(request):
        admin = need_admin(request)
        lg = legal.get(store)
        st = store.consent_stats(30)
        recent = [dict(r, when=c.fmt_time(r["ts"], admin["lang"])) for r in store.recent_consents(15)]
        upd = {k: (c.fmt_date(lg[k]["updated"], admin["lang"]) if lg[k].get("updated") else None) for k in ("privacy", "cookies", "referral")}
        custom = {k: {lang: (lg[k].get(lang) or "") != legal.DEFAULTS[k][lang] for lang in ("id", "en")} for k in ("privacy", "cookies", "referral")}
        return c.render(request, "admin_legal.html", page="admin_legal", lg=lg,
                        capi_set=bool(store.get_setting("meta_capi_token")), capi_test=store.get_setting("meta_capi_test_code") or "",
                        px_stats=store.px_stats(), stats=st, total=sum(st.values()),
                        recent=recent, updated=upd, custom=custom, cats=legal.categories(store))

    async def legal_save(request):
        need_admin(request)
        data = await c.form(request)
        c.check_csrf(request, data)
        lang = request["user"]["lang"]
        which = request.match_info["which"]
        lg = legal.get(store)
        lg = {k: dict(v) for k, v in lg.items()}
        if which in ("privacy", "cookies", "referral"):
            for l in ("id", "en"):
                txt = (data.get(l) or "").replace("\r\n", "\n").strip()
                lg[which][l] = txt[:60000] or legal.DEFAULTS[which][l]
            lg[which]["updated"] = time.time()
            if which == "referral" and data.get("reaccept"):  # partners must accept this version before their next payout
                lg[which]["version"] = int(lg[which].get("version") or 1) + 1
        elif which in ("reset_privacy", "reset_cookies", "reset_referral"):
            k = which.split("_", 1)[1]
            keep_version = lg[k].get("version")
            lg[k] = {**legal.DEFAULTS[k], "updated": time.time()}
            if keep_version:
                lg[k]["version"] = keep_version
            which = k
        elif which == "banner":
            lg["banner"].update(enabled=bool(data.get("enabled")), text_id=(data.get("text_id") or "")[:400],
                                text_en=(data.get("text_en") or "")[:400])
        elif which == "reconsent":
            lg["banner"]["version"] = int(lg["banner"].get("version") or 1) + 1
            which = "banner"
        elif which == "tracking":
            ga = (data.get("ga4") or "").strip().upper()
            px = re.sub(r"\s", "", data.get("meta_pixel") or "")
            gads = re.sub(r"\s", "", data.get("google_ads") or "")
            if gads and not legal.GADS_RE.match(gads):
                c.redirect("/app/admin/legal#tracking", notice=t(lang, "lg_err_gads"))
            if ga and not legal.GA_RE.match(ga):
                c.redirect("/app/admin/legal#tracking", notice=t(lang, "lg_err_ga"))
            if px and not legal.PIXEL_RE.match(px):
                c.redirect("/app/admin/legal#tracking", notice=t(lang, "lg_err_px"))
            token = (data.get("capi_token") or "").strip()
            if token:
                store.set_setting("meta_capi_token", token[:400])
            if data.get("capi_clear") == "1":
                store.set_setting("meta_capi_token", "")
            store.set_setting("meta_capi_test_code", re.sub(r"[^A-Za-z0-9]", "", data.get("capi_test") or "")[:32])
            before = legal.categories(store)
            lg["tracking"] = {"ga4": ga, "meta_pixel": px, "google_ads": gads}
            legal.save(store, lg)
            if legal.categories(store) != before:  # new kinds of cookies: ask everyone again
                lg["banner"]["version"] = int(lg["banner"].get("version") or 1) + 1
                lg["cookies"]["updated"] = time.time()
        legal.save(store, lg)
        log(request, "legal_" + which)
        c.redirect(f"/app/admin/legal#{which}", msg="adm_saved", ok="1")

    return [
        web.get("/app/admin/legal", legal_admin),
        web.post("/app/admin/legal/{which:privacy|cookies|referral|reset_privacy|reset_cookies|reset_referral|banner|reconsent|tracking}", legal_save),
        web.get("/app/admin/articles", articles),
        web.get("/app/admin/articles/new", article_edit), web.post("/app/admin/articles/new", article_save),
        web.get(r"/app/admin/articles/{id:\d+}", article_edit), web.post(r"/app/admin/articles/{id:\d+}", article_save),
        web.post(r"/app/admin/articles/{id:\d+}/delete", article_delete),
        web.post("/app/admin/articles/preview", article_preview),
        web.post("/app/admin/media", media_upload), web.post("/app/admin/media/upload", media_upload),
        web.get("/app/admin/media", media_page), web.get("/app/admin/media.json", media_json),
        web.get(r"/app/admin/media/{id:\d+}", media_view), web.post(r"/app/admin/media/{id:\d+}", media_save),
        web.post(r"/app/admin/media/{id:\d+}/delete", media_delete),
        web.get("/app/admin/messages", messages),
        web.get(r"/app/admin/messages/{id:\d+}", message_view),
        web.post(r"/app/admin/messages/{id:\d+}/{action:read|new|done|delete}", message_action),
        web.get("/app/admin/seo", seo_page), web.post("/app/admin/seo/{which:global|pages|faq|llms}", seo_save),
        web.get("/app/admin/company", company_page), web.post("/app/admin/company", company_save),
        web.get("/app/admin/clients", clients_page), web.post("/app/admin/clients/add", clients_add),
        web.post("/app/admin/clients/{action:toggle|up|down|delete}", clients_action),
    ]
