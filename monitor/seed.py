"""One-time content import: images in monitor/seed/media go into the media library (with titles and alt text) and the
articles in seed.json are created as drafts. Each item is imported once (remembered in app settings), so an admin can
edit or delete them afterwards without them coming back."""

import json
import logging
import re
from pathlib import Path

from . import media as media_mod

log = logging.getLogger("seed")
DIR = Path(__file__).parent / "seed"


def run(store):
    meta = DIR / "seed.json"
    if not meta.is_file():
        return
    data = json.loads(meta.read_text(encoding="utf-8"))
    urls, alts = {}, {}
    for fname, (title, alt_id, alt_en) in data.get("media", {}).items():
        key = "seed_media:" + fname
        done = store.get_setting(key)
        row = store.media_by_name(done) if done else None
        if not row and not done:
            path = DIR / "media" / fname
            if not path.is_file():
                continue
            row = media_mod.save(store, path.read_bytes(), fname, None, alt_id, alt_en)
            if not row:
                log.warning("seed image %s could not be imported", fname)
                continue
            store.update_media(row["id"], title, alt_id, alt_en)
            store.set_setting(key, row["name"])
            log.info("imported %s into the media library", fname)
        if row:
            stem = fname.rsplit(".", 1)[0]
            urls[stem] = media_mod.url(row["name"])
            alts[stem] = {"id": alt_id, "en": alt_en}

    def body(text, lang):
        def img(m):
            k = m.group(1)
            k2 = f"{k}-{lang}" if f"{k}-{lang}" in urls else k
            if k2 not in urls:
                return ""
            alt = alts[k2][lang].replace("[", "").replace("]", "")
            return f"![{alt}]({urls[k2]})"
        return re.sub(r"\{\{img:([a-z0-9\-]+)\}\}", img, text)

    for a in data.get("articles", []):
        key = "seed_article:" + a["slug"]
        if store.get_setting(key) or store.article_by_slug(a["slug"]):
            continue
        f = {"slug": a["slug"], "lang": "id", "category": a.get("category"), "tags": a.get("tags"),
             "author": a.get("author", "Tim diPantau"), "status": "draft", "featured": 0,
             "cover": urls.get(a["cover"].rsplit(".", 1)[0])}
        for lang, sx in (("id", ""), ("en", "_en")):
            v = a[lang]
            f.update({"title" + sx: v["title"], "excerpt" + sx: v["excerpt"], "key_points" + sx: v["points"],
                      "body" + sx: body((DIR / v["body_file"]).read_text(encoding="utf-8"), lang),
                      "cover_alt" + sx: alts.get(a["cover"].rsplit(".", 1)[0], {}).get(lang),
                      "seo_title" + sx: v["seo_title"], "seo_desc" + sx: v["seo_desc"]})
        aid = store.save_article(None, **f)
        store.set_setting(key, str(aid))
        log.info("created draft article %s", a["slug"])
