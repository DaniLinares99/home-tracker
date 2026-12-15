"""AppSec primitives: scrypt hashing, signed session cookies, Zero-PII hashing and CSRF."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from datetime import UTC, datetime, timedelta
from urllib.parse import quote, urlparse

from cryptography.fernet import Fernet, InvalidToken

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


def _fernet_from_key(secret_key: str) -> Fernet:
    key_bytes = hashlib.sha256(f"ht-fernet:{secret_key}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key_bytes))


def encrypt_secret(plaintext: str, secret_key: str) -> str:
    """Encrypt a sensitive string (e.g., TOTP secret) at rest using Fernet."""
    return _fernet_from_key(secret_key).encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_secret(ciphertext: str, secret_key: str) -> str:
    """Decrypt a Fernet-encrypted string; returns empty string if invalid."""
    try:
        return _fernet_from_key(secret_key).decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError):
        return ""


def generate_totp_secret() -> str:
    """Generate a 160-bit RFC 6238 Base32 TOTP secret (compatible with Google Authenticator)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def totp_code_at(secret_b32: str, counter: int) -> str:
    """Compute a 6-digit RFC 6238 TOTP code for a given 30-second time step counter."""
    padded = secret_b32.strip().upper()
    rem = len(padded) % 8
    if rem:
        padded += "=" * (8 - rem)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{binary % 1_000_000:06d}"


def verify_totp_code(secret_b32: str, code: str, *, window: int = 1) -> bool:
    """Verify a 6-digit TOTP code allowing ±window 30-second steps."""
    clean = code.strip().replace(" ", "")
    if len(clean) != 6 or not clean.isdigit():
        return False
    now_step = int(time.time() // 30)
    for delta in range(-window, window + 1):
        try:
            expected = totp_code_at(secret_b32, now_step + delta)
        except Exception:
            return False
        if hmac.compare_digest(clean, expected):
            return True
    return False


def build_totp_uri(secret_b32: str, email: str, issuer: str = "HomeTracker") -> str:
    """Build an otpauth:// URI for Google Authenticator / Authy / 1Password."""
    label = quote(f"{issuer}:{email}")
    return f"otpauth://totp/{label}?secret={secret_b32}&issuer={quote(issuer)}&digits=6&period=30"
