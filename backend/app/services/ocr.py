import re
from pathlib import Path

import os
import threading

_ocr_lock = threading.Lock()
DATA = Path(os.getenv("ZRECONCILE_TESSDATA", Path(__file__).resolve().parents[2] / "tessdata"))


class OCRUnavailable(RuntimeError):
    pass


def _read_document(ext, content):
    import pymupdf
    if ext != "pdf":
        import io
        from PIL import Image
        with Image.open(io.BytesIO(content)) as image:
            if image.width * image.height > 16000000 or image.format not in ("JPEG", "PNG"):
                raise ValueError("Choose a PNG or JPEG up to 16 megapixels")
            image.verify()
    text = ""
    scanned = 0
    with pymupdf.open(stream=content, filetype=ext) as doc:
        if doc.needs_pass or len(doc) > 100:
            raise ValueError("Choose an unlocked document of up to 100 pages")
        for page in doc:
            part = page.get_text()
            if not part.strip():
                if ext == "pdf" and not page.get_images() and not page.get_drawings():
                    continue
                scanned += 1
                if scanned > 10 or page.rect.get_area() * (180 / 72)**2 > 16000000:
                    raise ValueError("Split scans into at most 10 pages of up to 16 megapixels")
                if not (DATA / "eng.traineddata").is_file():
                    raise OCRUnavailable("English OCR data unavailable")
                try:
                    layer = page.get_textpage_ocr(language="eng", dpi=180, full=True, tessdata=str(DATA))
                except RuntimeError as exc:
                    raise OCRUnavailable("OCR engine unavailable") from exc
                part = page.get_text(textpage=layer)
            text += part + "\n"
            if len(text) > 2000000:
                raise ValueError("Document too large")
    return text, scanned


def extract_invoice_fields(filename: str, content: bytes):
    ext = Path(filename).suffix.lower().lstrip(".")
    scanned = 0
    if ext in {"pdf", "png", "jpg", "jpeg"}:
        try:
            with _ocr_lock:
                text, scanned = _read_document(ext, content)
        except (ValueError, OCRUnavailable):
            raise
        except Exception as exc:
            raise ValueError("Cannot read document. Check the file format.") from exc
    else:
        text = content.decode("utf-8-sig")
    if not text.strip() or len(text) > 2000000:
        raise ValueError("No readable text or document too large")
    def find(pattern):
        m = re.search(pattern, text, re.I); return m.group(1).strip() if m else None
    fields = {
        "invoice_number": find(r"(?:invoice\s*(?:no|number|#))\s*[:#-]?\s*([A-Z0-9-]+)"),
        "invoice_date": find(r"(?:invoice\s*date|date)\s*[:#-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"),
        "vendor_name": find(r"(?:vendor|supplier|from)\s*[:#-]?\s*([A-Za-z][A-Za-z .&'-]{2,})"),
        "currency": find(r"\b(INR|USD|EUR|GBP)\b"),
        "tax_amount": find(r"(?:tax|gst|vat)\s*[:₹$€£ ]*([\d,]+(?:\.\d{1,2})?)"),
        "total_amount": find(r"(?:total|grand total|amount due)\s*[:₹$€£ ]*([\d,]+(?:\.\d{1,2})?)"),
    }
    confidence = min(98, 35 + sum(value is not None for value in fields.values()) * 12)
    return {"scanned_pages": scanned, "fields": fields, "confidence": confidence, "verified": False, "text_length": len(text)}

