"""Payment receipts (proof of transfer): check and clean every upload before it is stored.

Admins open these files, so a receipt must not be able to carry anything but the picture of a transfer:
  * Photos and screenshots (JPEG, PNG, WebP) are decoded and saved again as new files. That drops hidden data
    (EXIF, GPS location, camera details), anything appended after the image, and files that only pretend to be
    images. Oversized or broken images are refused.
  * PDFs must parse as real PDFs, stay small, and contain no active content: JavaScript, auto-run actions,
    launch actions, embedded files, forms that submit, or XFA. Those are refused, not "cleaned".
"""

import io
import re

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_PIXELS = 40_000_000          # a phone photo is ~12 MP; anything far beyond is a decompression bomb
MAX_SIDE = 4000                  # longer edge kept for review; larger photos are scaled down
MAX_PDF_PAGES = 20

# PDF names that make a document do something by itself (or carry other files)
_ACTIVE = (b"/JavaScript", b"/JS", b"/Launch", b"/EmbeddedFile", b"/EmbeddedFiles", b"/OpenAction", b"/AA",
           b"/RichMedia", b"/XFA", b"/SubmitForm", b"/ImportData", b"/GoToE", b"/GoToR")
_ACTIVE_RE = re.compile(rb"/(JavaScript|JS|Launch|EmbeddedFiles?|OpenAction|AA|RichMedia|XFA|SubmitForm|ImportData|GoToE|GoToR)(?![A-Za-z0-9])")


class Rejected(Exception):
    """The upload is not an acceptable receipt; .reason is an i18n key."""

    def __init__(self, reason="err_proof_file"):
        super().__init__(reason)
        self.reason = reason


def kind(blob):
    if blob.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if blob.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if blob[:4] == b"RIFF" and blob[8:12] == b"WEBP":
        return "webp"
    if blob.startswith(b"%PDF-"):
        return "pdf"
    return None


def clean(blob):
    """Return (bytes_to_store, extension) or raise Rejected."""
    k = kind(blob)
    if k is None:
        raise Rejected()
    if k == "pdf":
        return _check_pdf(blob), "pdf"
    return _reencode(blob, k)


def _reencode(blob, k):
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with Image.open(io.BytesIO(blob)) as im:
            if im.format not in ("JPEG", "PNG", "WEBP"):
                raise Rejected()
            if im.width * im.height > MAX_PIXELS:
                raise Rejected()
            im.seek(0)                       # animated WebP/PNG: first frame only
            im.load()
            im = ImageOps.exif_transpose(im)  # keep the photo upright, then forget the EXIF
            if max(im.size) > MAX_SIDE:
                im.thumbnail((MAX_SIDE, MAX_SIDE))
            out = io.BytesIO()
            if k == "png" and im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                im.save(out, "PNG", optimize=False)        # screenshots: lossless, no text chunks copied
                return out.getvalue(), "png"
            im.convert("RGB").save(out, "JPEG", quality=88, optimize=True)  # no exif=, no icc: metadata gone
            return out.getvalue(), "jpg"
    except Rejected:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, OSError,
            ValueError, SyntaxError, EOFError):
        raise Rejected()


def _check_pdf(blob):
    if b"%%EOF" not in blob[-2048:]:
        raise Rejected()
    if _ACTIVE_RE.search(blob):              # names written in plain sight
        raise Rejected("err_proof_pdf_active")
    try:
        from pypdf import PdfReader
        from pypdf.generic import DictionaryObject, IndirectObject
        reader = PdfReader(io.BytesIO(blob), strict=False)
        if reader.is_encrypted:
            raise Rejected("err_proof_pdf_locked")
        n = len(reader.pages)
        if n == 0 or n > MAX_PDF_PAGES:
            raise Rejected()
        # names hidden inside compressed object streams: walk the document's objects
        seen, todo = set(), [reader.trailer]
        while todo:
            obj = todo.pop()
            if isinstance(obj, IndirectObject):
                key = (obj.idnum, obj.generation)
                if key in seen:
                    continue
                seen.add(key)
                if len(seen) > 20000:
                    raise Rejected()
                obj = obj.get_object()
            if isinstance(obj, DictionaryObject):
                for name, val in obj.items():
                    if name.encode() in _ACTIVE:
                        raise Rejected("err_proof_pdf_active")
                    if name == "/S" and str(val) in ("/JavaScript", "/Launch", "/SubmitForm", "/ImportData", "/GoToE", "/GoToR"):
                        raise Rejected("err_proof_pdf_active")
                    todo.append(val)
            elif isinstance(obj, list):
                todo.extend(obj)
    except Rejected:
        raise
    except Exception:
        raise Rejected()
    return blob
