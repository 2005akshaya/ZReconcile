import io
import zipfile
from pathlib import Path
from fastapi import HTTPException
from app.core.guard import MAX_BYTES

LEDGER = {"csv": {"text/csv", "application/vnd.ms-excel", "text/plain"},
          "json": {"application/json", "text/json"},
          "xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}}
DOCUMENT = {"png": {"image/png"}, "jpg": {"image/jpeg"}, "jpeg": {"image/jpeg"}, "pdf": {"application/pdf"}, "txt": {"text/plain"}}

def validate(name, data, formats, mime=None):
    ext = Path(name).suffix.lower().lstrip(".")
    if not name or len(name) > 300 or any(c in name for c in "/\\\r\n\x00") or ext not in formats:
        raise ValueError("Unsupported filename or format")
    if mime and mime.split(";")[0].lower() not in formats[ext] | {"application/octet-stream"}:
        raise ValueError("File type does not match the extension")
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Empty or oversized file")
    if ext == "xlsx":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if (len(entries) > 2000 or sum(x.file_size for x in entries) > 64 * 1024**2
                        or "xl/workbook.xml" not in archive.namelist()
                        or any(x.flag_bits & 1 or x.filename.lower().endswith(".bin") for x in entries)):
                    raise ValueError("Unsupported or oversized workbook")
        except zipfile.BadZipFile as exc:
            raise ValueError("Invalid workbook") from exc
    elif ext in {"png", "jpeg", "jpg"}:
        signature = b"\x89PNG\r\n\x1a\n" if ext == "png" else b"\xff\xd8\xff"
        if not data.startswith(signature):
            raise ValueError("Invalid image")
    elif ext == "pdf":
        if not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF")
    else:
        text = data.decode("utf-8-sig").strip()
        if not text or "\x00" in text or text.startswith(("%PDF-", "PK\x03\x04")):
            raise ValueError("Invalid text content")
    return ext

async def read_upload(file, formats):
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Upload exceeds configured limit")
    try:
        validate(file.filename or "", data, formats, file.content_type)
    except ValueError as exc:
        raise HTTPException(400, "Invalid file content, filename or media type") from exc
    return data
