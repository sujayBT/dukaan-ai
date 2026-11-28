"""Authentication security utilities.

Password hashing uses bcrypt. Session management uses JWT access tokens
stored in HttpOnly cookies. No secrets or tokens are ever logged or returned
in API responses.
"""

import os
import warnings
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

# DUKANAI_SECRET_KEY is used to sign JWT session tokens.
#
# In production (DUKANAI_ENV=production) this variable is MANDATORY — the app
# will refuse to start without it. This prevents accidentally deploying with
# the development fallback key.
#
# In development, a fallback is provided so the app starts without requiring
# any paid API key or secret. A warning is emitted when the fallback is used.
_SECRET_KEY_FALLBACK = "dukana-dev-secret-change-in-production"
_env = os.getenv("DUKANAI_ENV", "development").lower()
IS_PRODUCTION = _env == "production"

_secret_key = os.getenv("DUKANAI_SECRET_KEY")
if _secret_key is None:
    if _env == "production":
        raise RuntimeError(
            "DUKANAI_SECRET_KEY is required in production. "
            "Set it to a strong, random value before deploying."
        )
    _secret_key = _SECRET_KEY_FALLBACK
    warnings.warn(
        "DUKANAI_SECRET_KEY not set — using development fallback. "
        "Do not use this fallback in production.",
        stacklevel=2,
    )

SECRET_KEY = _secret_key
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except ValueError:
        return False


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """Decode and validate a JWT access token. Returns payload or None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None