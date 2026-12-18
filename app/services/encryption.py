from cryptography.fernet import Fernet
import os


def _fernet():
    key = os.getenv("FERNET_KEY")
    if not key:
        raise RuntimeError("FERNET_KEY is not configured")
    try:
        return Fernet(key.encode())
    except Exception as exc:
        raise RuntimeError("FERNET_KEY is invalid") from exc


def encrypt_text(value):
    if value is None:
        return None
    return _fernet().encrypt(str(value).encode()).decode()


def decrypt_text(value):
    if value is None:
        return None
    return _fernet().decrypt(str(value).encode()).decode()
