"""Media library: image uploads are checked, resized to web size, stripped of camera data (EXIF/GPS) and get a
small thumbnail for the admin grid. Files live in data/media; thumbnails in data/media/thumbs."""

import io
import logging
import re
import secrets
import time

from .public import MEDIA_DIR, image_ext

log = logging.getLogger("media")
THUMBS = MEDIA_DIR / "thumbs"
MAX_SIDE = 2000          # longest side kept for article images
THUMB_SIDE = 480
MIME = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp", "gif": "image/gif"}


def _pil():
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 50_000_000  # refuse decompression bombs
    return Image, ImageOps


def process(blob):
    """Return (ext, data, width, height, thumb_webp) or None if the file is not a usable image."""
    ext = image_ext(blob)
    if not ext:
        return None
    try:
        Image, ImageOps = _pil()
        im = Image.open(io.BytesIO(blob))
        im.load()
    except Exception as e:
        log.info("rejected upload: %s", e)
        return None
    data = blob
    if ext != "gif":  # keep animated GIFs untouched
        im = ImageOps.exif_transpose(im)
        if max(im.size) > MAX_SIDE:
            im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        out = io.BytesIO()
        if ext == "jpg":
            im.convert("RGB").save(out, "JPEG", quality=85, progressive=True)
        elif ext == "png":
            im.save(out, "PNG")
        else:
            im.save(out, "WEBP", quality=85)
        data = out.getvalue()  # re-encoding drops EXIF (camera model, GPS location)
    w, h = im.size
    th = im.copy()
    th.thumbnail((THUMB_SIDE, THUMB_SIDE), Image.LANCZOS)
    tb = io.BytesIO()
    th.convert("RGBA" if th.mode in ("RGBA", "LA", "P") else "RGB").save(tb, "WEBP", quality=78)
    return ext, data, w, h, tb.getvalue()


def nice_title(filename):
    base = re.sub(r"\.[A-Za-z0-9]+$", "", filename or "")
    return re.sub(r"[_\-]+", " ", base).strip()[:120] or "Gambar"


def save(store, blob, filename="", user_id=None, alt_id="", alt_en=""):
    """Store an uploaded image in the library. Returns the media row, or None when it is not a valid image."""
    r = process(blob)
    if not r:
        return None
    ext, data, w, h, thumb = r
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    THUMBS.mkdir(parents=True, exist_ok=True)
    name = f"{time.strftime('%Y%m')}-{secrets.token_hex(5)}.{ext}"
    (MEDIA_DIR / name).write_bytes(data)
    (THUMBS / (name + ".webp")).write_bytes(thumb)
    mid = store.add_media(name=name, title=nice_title(filename), alt_id=alt_id[:200], alt_en=alt_en[:200],
                          width=w, height=h, bytes=len(data), mime=MIME[ext], user_id=user_id)
    return store.media_get(mid)


def url(name):
    return f"/media/{name}"


def thumb_url(name):
    return f"/media/thumbs/{name}.webp" if (THUMBS / (name + ".webp")).is_file() else url(name)


def view(row):
    d = dict(row)
    d.update(url=url(row["name"]), thumb=thumb_url(row["name"]), size=human_size(row["bytes"] or 0))
    return d


def human_size(n):
    if not n:
        return "0 KB"
    return f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{max(1, round(n / 1024))} KB"


def usage(store):
    """Where each library file is used: {name: [{"kind", "label", "link"}]}."""
    from . import site
    found = {}
    rx = re.compile(r"/media/([A-Za-z0-9_\-]+\.(?:jpg|png|webp|gif))")
    for a in store.articles(limit=5000):
        label = a["title"] or a["title_en"] or a["slug"]
        names = set(rx.findall(" ".join(str(a[k] or "") for k in ("cover", "body", "body_en"))))
        for n in names:
            found.setdefault(n, []).append({"kind": "article", "label": label, "link": f"/app/admin/articles/{a['id']}"})
    og = site.seo(store).get("og_image") or ""
    for n in rx.findall(og):
        found.setdefault(n, []).append({"kind": "seo", "label": "SEO & GEO (social image)", "link": "/app/admin/seo"})
    return found


def delete(store, row):
    for p in (MEDIA_DIR / row["name"], THUMBS / (row["name"] + ".webp")):
        try:
            p.unlink()
        except FileNotFoundError:
            pass
    store.delete_media(row["id"])


def backfill(store):
    """Add files uploaded before the library existed (cover images, inline images) to the library."""
    if not MEDIA_DIR.is_dir():
        return 0
    known, n = store.media_names(), 0
    for p in sorted(MEDIA_DIR.iterdir()):
        if not p.is_file() or p.name in known or p.suffix.lstrip(".") not in MIME:
            continue
        try:
            blob = p.read_bytes()
            Image, _ = _pil()
            im = Image.open(io.BytesIO(blob))
            im.load()
            th = im.copy()
            th.thumbnail((THUMB_SIDE, THUMB_SIDE))
            THUMBS.mkdir(parents=True, exist_ok=True)
            tb = io.BytesIO()
            th.convert("RGBA" if th.mode in ("RGBA", "LA", "P") else "RGB").save(tb, "WEBP", quality=78)
            (THUMBS / (p.name + ".webp")).write_bytes(tb.getvalue())
            store.add_media(name=p.name, title=nice_title(p.name), width=im.size[0], height=im.size[1], bytes=len(blob),
                            mime=MIME[p.suffix.lstrip(".")], created=p.stat().st_mtime)
            n += 1
        except Exception as e:
            log.warning("could not add %s to the media library: %s", p.name, e)
    if n:
        log.info("added %d existing image(s) to the media library", n)
    return n
