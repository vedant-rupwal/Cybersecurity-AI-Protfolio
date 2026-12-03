"""Bootstrap control-plane authentication with signed local service tokens.

This is intentionally a bounded bootstrap mechanism for the first local
appliance slice.  Production deployments should replace it with the existing
Keycloak/OIDC integration before accepting human traffic.  Protected routes
fail closed when ``PLATFORM_AUTH_SECRET`` is not configured.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.models import Actor, canonical_json


class AuthenticationError(Exception):
    """Raised for malformed, expired, or invalid local tokens."""


_bearer = HTTPBearer(auto_error=False)


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    if not isinstance(value, str) or len(value) > 8192:
        raise AuthenticationError("invalid token")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def mint_bootstrap_token(*, subject: str, tenant_id: str, roles: set[str] | frozenset[str], secret: str, ttl_seconds: int = 900, now: int | None = None) -> str:
    """Create a signed token for local tests/bootstrap provisioning only."""
    if len(secret.encode("utf-8")) < 32:
        raise ValueError("bootstrap secret must be at least 32 bytes")
    if not isinstance(ttl_seconds, int) or ttl_seconds < 60 or ttl_seconds > 3600:
        raise ValueError("token TTL must be between 60 and 3600 seconds")
    issued = int(time.time() if now is None else now)
    payload = {
        "sub": subject,
        "tenant": tenant_id,
        "roles": sorted(roles),
        "iat": issued,
        "exp": issued + ttl_seconds,
        "jti": _b64(os.urandom(12)),
    }
    encoded = _b64(canonical_json(payload))
    signature = hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64(signature)}"


def verify_bootstrap_token(token: str, secret: str, *, now: int | None = None) -> Actor:
    if len(secret.encode("utf-8")) < 32:
        raise AuthenticationError("bootstrap authentication is not configured safely")
    try:
        encoded, supplied_signature = token.split(".", 1)
        expected_signature = hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(expected_signature, _unb64(supplied_signature)):
            raise AuthenticationError("invalid token")
        payload = json.loads(_unb64(encoded))
    except (ValueError, TypeError, UnicodeError, json.JSONDecodeError, base64.binascii.Error):
        raise AuthenticationError("invalid token") from None
    if not isinstance(payload, dict):
        raise AuthenticationError("invalid token")
    current = int(time.time() if now is None else now)
    subject = payload.get("sub")
    tenant = payload.get("tenant")
    roles = payload.get("roles")
    issued = payload.get("iat")
    expires = payload.get("exp")
    jti = payload.get("jti")
    if (
        not isinstance(subject, str) or not subject or len(subject) > 256
        or not isinstance(tenant, str) or not tenant or len(tenant) > 256
        or not isinstance(roles, list) or not roles or any(not isinstance(role, str) for role in roles)
        or not isinstance(issued, int) or not isinstance(expires, int) or not isinstance(jti, str) or not jti
        or issued > current + 60 or expires <= current or expires - issued > 3600
    ):
        raise AuthenticationError("invalid token")
    return Actor(subject=subject, tenant_id=tenant, roles=frozenset(roles))


def current_actor(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> Actor:
    secret = os.getenv("PLATFORM_AUTH_SECRET", "")
    if not secret:
        raise HTTPException(status_code=503, detail="control-plane authentication is not configured")
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer token required")
    if os.getenv("PLATFORM_AUTH_MODE", "bootstrap").strip().lower() == "oidc":
        from app.oidc import authenticate_oidc
        return authenticate_oidc(credentials.credentials)
    try:
        return verify_bootstrap_token(credentials.credentials, secret)
    except AuthenticationError:
        raise HTTPException(status_code=401, detail="Invalid access token") from None

