"""AppSec primitives: scrypt hashing, signed session cookies, Zero-PII hashing and CSRF."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SALT_BYTES = 16  # 128-bit salt


def hash_password(password: str) -> str:
    """Hash a password using scrypt (n=16384, r=8, p=1) with a 128-bit random salt."""
    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    dk_b64 = base64.urlsafe_b64encode(derived).decode("ascii")
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt_b64}${dk_b64}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored scrypt hash using constant-time comparison."""
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n_val = int(parts[1])
        r_val = int(parts[2])
        p_val = int(parts[3])
        salt = base64.urlsafe_b64decode(parts[4].encode("ascii"))
        expected_dk = base64.urlsafe_b64decode(parts[5].encode("ascii"))
    except (ValueError, TypeError):
        return False
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n_val,
        r=r_val,
        p=p_val,
        dklen=len(expected_dk),
    )
    return hmac.compare_digest(derived, expected_dk)


def sha256_zero_pii(value: str, pepper: str = "") -> str:
    """Return a deterministic SHA-256 hex digest for Zero-PII rate limiting or telemetry."""
    payload = f"{pepper}:{value.strip().lower()}".encode()
    return hashlib.sha256(payload).hexdigest()


def generate_id(prefix: str = "") -> str:
    """Generate a cryptographically secure URL-safe identifier."""
    token = secrets.token_urlsafe(18)
    return f"{prefix}{token}" if prefix else token


def create_session_token(
    jti: str,
    user_id: str,
    secret_key: str,
    ttl_hours: int,
) -> tuple[str, datetime]:
    """Create an HMAC-SHA256 signed session cookie token and its UTC expiration."""
    expires_at = datetime.now(UTC) + timedelta(hours=ttl_hours)
    exp_ts = int(expires_at.timestamp())
    body = f"{jti}.{user_id}.{exp_ts}"
    sig = hmac.new(
        secret_key.encode("utf-8"),
        body.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{body}.{sig}", expires_at


def verify_session_token(token: str, secret_key: str) -> tuple[str, str] | None:
    """Verify session cookie signature and expiry; return (jti, user_id) or None."""
    parts = token.split(".")
    if len(parts) != 4:
        return None
    jti, user_id, exp_str, provided_sig = parts
    try:
        exp_ts = int(exp_str)
    except ValueError:
        return None
    if int(datetime.now(UTC).timestamp()) >= exp_ts:
        return None
    body = f"{jti}.{user_id}.{exp_str}"
    expected_sig = hmac.new(
        secret_key.encode("utf-8"),
        body.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None
    return jti, user_id


def _extract_origin(header_value: str) -> str:
    """Extract scheme://host[:port] origin from an Origin or Referer header."""
    parsed = urlparse(header_value.strip())
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def is_valid_csrf_origin(
    origin_header: str | None,
    referer_header: str | None,
    allowed_origins: list[str],
    request_host_origin: str | None = None,
) -> bool:
    """Strictly validate Origin or Referer against allowed CORS origins."""
    normalized_allowed = {o.strip().rstrip("/").lower() for o in allowed_origins if o.strip()}
    if request_host_origin:
        normalized_allowed.add(request_host_origin.strip().rstrip("/").lower())

    candidate = ""
    if origin_header:
        candidate = _extract_origin(origin_header)
    elif referer_header:
        candidate = _extract_origin(referer_header)

    if not candidate:
        return False
    return candidate in normalized_allowed
