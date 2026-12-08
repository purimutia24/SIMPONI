import base64
import hashlib
import hmac
import os
import secrets
import time
from datetime import datetime, timezone

TOKEN_TTL_SECONDS = 60 * 60 * 12
UPLOAD_URL_TTL_SECONDS = 5 * 60


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
    return f"{base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(digest).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_text, digest_text = stored_hash.split("$", 1)
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected = base64.urlsafe_b64decode(digest_text.encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _secret() -> bytes:
    secret = os.getenv("SECRET_KEY")
    is_production = (
        os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "")).lower()
        in {"production", "prod"}
        or os.getenv("VERCEL") == "1"
    )
    if not secret:
        if is_production:
            raise RuntimeError("SECRET_KEY wajib dikonfigurasi di production")
        secret = "dev-only-change-this-secret"
    if is_production and len(secret) < 32:
        raise RuntimeError("SECRET_KEY production harus minimal 32 karakter")
    return secret.encode()


def validate_secret_key() -> None:
    _secret()


def create_access_token(user_id: int) -> str:
    expires = int(time.time()) + TOKEN_TTL_SECONDS
    payload = f"{user_id}:{expires}:{secrets.token_hex(16)}"
    signature = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}:{signature}"


def get_access_token_expiry(token: str) -> datetime | None:
    try:
        _, expires_text, _, _ = token.split(":", 3)
        return datetime.fromtimestamp(int(expires_text), timezone.utc).replace(tzinfo=None)
    except (ValueError, TypeError, OverflowError):
        return None


def get_user_id_from_token(token: str) -> int | None:
    try:
        user_text, expires_text, nonce, signature = token.split(":", 3)
        payload = f"{user_text}:{expires_text}:{nonce}"
        expected = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected) or int(expires_text) < int(time.time()):
            return None
        return int(user_text)
    except (ValueError, TypeError):
        return None


def sign_upload_url(path: str) -> str:
    if not path.startswith("uploads/") or "?" in path:
        return path
    filename = path.removeprefix("uploads/")
    if not filename or "/" in filename or filename in {".", ".."}:
        return path

    expires_at = int(time.time()) + UPLOAD_URL_TTL_SECONDS
    payload = f"{path}:{expires_at}"
    signature = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{path}?expires={expires_at}&signature={signature}"


def verify_upload_url(path: str, expires_at: int | None, signature: str | None) -> bool:
    if expires_at is None or signature is None:
        return False
    now = int(time.time())
    if expires_at <= now or expires_at > now + UPLOAD_URL_TTL_SECONDS:
        return False

    payload = f"{path}:{expires_at}"
    expected = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)
