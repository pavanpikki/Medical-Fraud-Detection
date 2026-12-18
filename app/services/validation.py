import os
import re
from werkzeug.utils import secure_filename

ALLOWED = {
    ".csv": "text/csv",
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
EXECUTABLE_EXTENSIONS = {".exe", ".bat", ".sh", ".dll", ".py", ".js", ".zip"}


def validate_upload(file_storage, max_bytes):
    filename = secure_filename(file_storage.filename or "")
    if not filename or filename != file_storage.filename:
        return None, "Filename contains unsafe characters."
    ext = os.path.splitext(filename)[1].lower()
    if ext in EXECUTABLE_EXTENSIONS:
        return None, "Executable and archive files are not allowed."
    if ext not in ALLOWED:
        return None, "Unsupported file type."
    file_storage.stream.seek(0, os.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size == 0:
        return None, "The uploaded file is empty."
    if size > max_bytes:
        return None, "The uploaded file exceeds the 20 MB limit."
    header = file_storage.stream.read(4096)
    file_storage.stream.seek(0)
    guessed = file_storage.mimetype or ""
    if guessed not in set(ALLOWED.values()) and not (ext == ".csv" and guessed.startswith("text/")):
        return None, "File content does not match a permitted upload type."
    return filename, None


def valid_claim_amount(value):
    try:
        amount = float(str(value).replace(",", "").replace("$", "").strip())
        return amount if 0 <= amount <= 10_000_000 else None
    except (TypeError, ValueError):
        return None
