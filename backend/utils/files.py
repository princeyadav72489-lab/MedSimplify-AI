"""Upload validation: extension, declared MIME type, magic bytes and size."""

from fastapi import HTTPException, UploadFile

_BAD_FORMAT = "Invalid file format. Upload a PDF, JPG, PNG or WebP."

# extension -> (MIME type, magic-bytes check)
ALLOWED = {
    ".pdf": ("application/pdf", lambda d: d.startswith(b"%PDF")),
    ".jpg": ("image/jpeg", lambda d: d.startswith(b"\xff\xd8\xff")),
    ".jpeg": ("image/jpeg", lambda d: d.startswith(b"\xff\xd8\xff")),
    ".png": ("image/png", lambda d: d.startswith(b"\x89PNG\r\n\x1a\n")),
    ".webp": ("image/webp", lambda d: d[:4] == b"RIFF" and d[8:12] == b"WEBP"),
}
_GENERIC_MIME = {"", "application/octet-stream"}
_CHUNK = 1024 * 1024


def read_validated_upload(file: UploadFile, max_bytes: int) -> tuple[str, bytes]:
    """Return (extension, content) or raise HTTP 400/413."""
    name = (file.filename or "").lower()
    ext = next((e for e in ALLOWED if name.endswith(e)), None)
    if ext is None:
        raise HTTPException(400, _BAD_FORMAT)

    mime = (file.content_type or "").lower()
    if mime not in _GENERIC_MIME and mime not in {m for m, _ in ALLOWED.values()}:
        raise HTTPException(400, _BAD_FORMAT)

    chunks: list[bytes] = []
    size = 0
    while chunk := file.file.read(_CHUNK):
        size += len(chunk)
        if size > max_bytes:
            raise HTTPException(413, f"File too large. Maximum is {max_bytes // (1024 * 1024)} MB.")
        chunks.append(chunk)
    data = b"".join(chunks)

    if not ALLOWED[ext][1](data):
        raise HTTPException(400, "File content does not match its extension.")
    return ext, data
