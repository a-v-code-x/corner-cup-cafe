import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException, Request, status

from app.core.config import get_settings

_password_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


class SessionRevocationStore:
    """Thread-safe in-memory store of revoked session JTIs until token expiration."""

    def __init__(self) -> None:
        self._revoked: Dict[str, int] = {}
        self._lock = threading.Lock()

    def _prune(self, now: int) -> None:
        expired = [jti for jti, exp in self._revoked.items() if exp < now]
        for jti in expired:
            self._revoked.pop(jti, None)

    def revoke(self, jti: str, exp: int) -> None:
        now = int(time.time())
        with self._lock:
            self._prune(now)
            if exp >= now:
                self._revoked[jti] = exp

    def is_revoked(self, jti: str) -> bool:
        now = int(time.time())
        with self._lock:
            self._prune(now)
            return jti in self._revoked

    def reset(self) -> None:
        with self._lock:
            self._revoked.clear()


revoked_tokens = SessionRevocationStore()


def create_session_token(admin_id: int, email: str, expires_hours: Optional[int] = None) -> str:
    """Create an HMAC-SHA256 signed session payload for HttpOnly cookie auth."""
    settings = get_settings()
    ttl_hours = expires_hours or settings.SESSION_EXPIRE_HOURS
    payload = {
        "sub": admin_id,
        "email": email,
        "jti": secrets.token_urlsafe(16),
        "exp": int(time.time()) + ttl_hours * 3600,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = _b64encode(payload_bytes)
    signature = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{payload_b64}.{_b64encode(signature)}"


def verify_session_token(token: str) -> Optional[Dict[str, object]]:
    """Verify a signed session token and return its payload if valid and unexpired."""
    if not token or "." not in token:
        return None

    settings = get_settings()
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None

        payload = json.loads(_b64decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        jti = payload.get("jti")
        if isinstance(jti, str) and revoked_tokens.is_revoked(jti):
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def revoke_session_token(token: Optional[str]) -> None:
    """Revoke an existing signed session token server-side so it cannot be reused after logout."""
    if not token:
        return
    payload = verify_session_token(token)
    if not payload:
        return
    jti = payload.get("jti")
    exp = payload.get("exp")
    if isinstance(jti, str) and isinstance(exp, int):
        revoked_tokens.revoke(jti, exp)


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter for login and public forms."""

    def __init__(self) -> None:
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please wait a few minutes before trying again.",
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    """Extract client IP while respecting standard single-proxy forwarded headers if present."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def limit_login_requests(request: Request) -> None:
    """Dependency enforcing login rate limits before credential processing."""
    settings = get_settings()
    rate_limiter.check(
        f"login:{get_client_ip(request)}",
        max_requests=settings.RATE_LIMIT_LOGIN_MAX,
        window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    )


def limit_form_requests(scope: str):
    """Dependency factory enforcing rate limits on public submission routes."""

    def _dependency(request: Request) -> None:
        settings = get_settings()
        rate_limiter.check(
            f"{scope}:{get_client_ip(request)}",
            max_requests=settings.RATE_LIMIT_FORM_MAX,
            window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
        )

    return _dependency
