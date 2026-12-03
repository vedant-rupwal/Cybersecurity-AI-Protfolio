"""OIDC access-token validation using a configured JWKS endpoint."""

import os
import base64
import json
import urllib.error
import urllib.parse
import urllib.request

import jwt
from fastapi import HTTPException
from jwt import PyJWKClient

from app.policy import Principal


def validate_provider_urls(issuer: str, jwks_url: str, introspection_url: str) -> None:
    """Restrict network calls to matching OIDC endpoints from trusted config."""
    issuer_parts = urllib.parse.urlsplit(issuer)
    jwks_parts = urllib.parse.urlsplit(jwks_url)
    introspection_parts = urllib.parse.urlsplit(introspection_url)
    expected_base = issuer_parts.path.rstrip("/") + "/protocol/openid-connect"
    if (
        issuer_parts.scheme not in ("http", "https")
        or issuer_parts.username
        or issuer_parts.password
        or not issuer_parts.hostname
        or jwks_parts.scheme != introspection_parts.scheme
        or jwks_parts.netloc != introspection_parts.netloc
        or jwks_parts.username
        or introspection_parts.username
        or not jwks_parts.hostname
        or jwks_parts.path != expected_base + "/certs"
        or introspection_parts.path != expected_base + "/token/introspect"
        or any((jwks_parts.query, jwks_parts.fragment, introspection_parts.query, introspection_parts.fragment))
        or (jwks_parts.scheme == "http" and jwks_parts.hostname not in {"identity", "localhost", "127.0.0.1"})
        or jwks_parts.scheme not in ("http", "https")
    ):
        raise HTTPException(status_code=503, detail="Identity provider configuration is invalid")


def verify_token(token: str, signing_key: object, issuer: str, audience: str) -> Principal:
    """Validate an RS256 token and extract a bounded authorization context."""
    try:
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid access token") from None
    subject = claims.get("sub")
    department = claims.get("department")
    realm_access = claims.get("realm_access")
    roles = realm_access.get("roles") if isinstance(realm_access, dict) else None
    if not isinstance(subject, str) or not subject or not isinstance(department, str) or not department:
        raise HTTPException(status_code=401, detail="Invalid identity claims")
    if not isinstance(roles, list) or any(not isinstance(role, str) for role in roles):
        raise HTTPException(status_code=401, detail="Invalid identity claims")
    return Principal(subject, department, frozenset(roles))


def authenticate(token: str) -> Principal:
    """Fetch the signing key from trusted configuration; fail closed if absent."""
    issuer = os.getenv("OIDC_ISSUER")
    audience = os.getenv("OIDC_AUDIENCE")
    jwks_url = os.getenv("OIDC_JWKS_URL")
    introspection_url = os.getenv("OIDC_INTROSPECTION_URL")
    client_id = os.getenv("OIDC_CLIENT_ID")
    client_secret = os.getenv("OIDC_CLIENT_SECRET")
    if not all((issuer, audience, jwks_url, introspection_url, client_id, client_secret)):
        raise HTTPException(status_code=503, detail="Identity provider is not configured")
    validate_provider_urls(issuer, jwks_url, introspection_url)
    try:
        key = PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=300).get_signing_key_from_jwt(token).key
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid access token") from None
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    principal = verify_token(token, key, issuer, audience)
    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode("ascii")
    request = urllib.request.Request(
        introspection_url,
        data=urllib.parse.urlencode({"token": token}).encode(),
        headers={"Authorization": f"Basic {credentials}", "Accept": "application/json"},
    )
    try:
        # validate_provider_urls confines this request to a trusted OIDC endpoint.
        with urllib.request.urlopen(request, timeout=2) as response:  # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
            status = json.load(response)
    except (OSError, ValueError, urllib.error.URLError):
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    if not isinstance(status, dict) or status.get("active") is not True or status.get("sub") != principal.subject:
        raise HTTPException(status_code=401, detail="Inactive access token")
    return principal
