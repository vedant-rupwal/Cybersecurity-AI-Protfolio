"""Fail-closed OIDC authentication for customer-controlled deployments."""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable

import jwt
from fastapi import HTTPException
from jwt import PyJWKClient

from app.models import Actor


def _normalise_hosts(hosts: Iterable[str] | None) -> set[str]:
    return {host.strip().lower().rstrip(".") for host in (hosts or ()) if isinstance(host, str) and host.strip()}


def _hostname(parts: urllib.parse.SplitResult) -> str | None:
    try:
        return parts.hostname.lower().rstrip(".") if parts.hostname else None
    except ValueError:
        return None


def validate_provider_urls(issuer: str, jwks_url: str, introspection_url: str, *, trusted_hosts: Iterable[str], require_https: bool) -> None:
    trusted = _normalise_hosts(trusted_hosts)
    try:
        issuer_parts = urllib.parse.urlsplit(issuer)
        jwks_parts = urllib.parse.urlsplit(jwks_url)
        introspection_parts = urllib.parse.urlsplit(introspection_url)
        issuer_host = _hostname(issuer_parts)
        jwks_host = _hostname(jwks_parts)
        introspection_host = _hostname(introspection_parts)
    except (TypeError, ValueError):
        issuer_parts = jwks_parts = introspection_parts = None
        issuer_host = jwks_host = introspection_host = None
    if issuer_parts is None or jwks_parts is None or introspection_parts is None:
        raise HTTPException(status_code=503, detail="Identity provider configuration is invalid")
    expected_base = issuer_parts.path.rstrip("/") + "/protocol/openid-connect"
    schemes = {issuer_parts.scheme, jwks_parts.scheme, introspection_parts.scheme}
    hosts = {issuer_host, jwks_host, introspection_host}
    if (
        not trusted
        or issuer_parts.scheme not in {"http", "https"}
        or len(schemes) != 1
        or any(host is None or host not in trusted for host in hosts)
        or any(part.username or part.password for part in (issuer_parts, jwks_parts, introspection_parts))
        or jwks_parts.netloc != introspection_parts.netloc
        or jwks_parts.path != expected_base + "/certs"
        or introspection_parts.path != expected_base + "/token/introspect"
        or any(part.query or part.fragment for part in (issuer_parts, jwks_parts, introspection_parts))
        or (require_https and schemes != {"https"})
    ):
        raise HTTPException(status_code=503, detail="Identity provider configuration is invalid")


def _roles(claims: dict[str, object]) -> frozenset[str]:
    values: list[object] = []
    realm_access = claims.get("realm_access")
    if isinstance(realm_access, dict):
        values.extend(realm_access.get("roles", []) if isinstance(realm_access.get("roles"), list) else [])
    values.extend(claims.get("roles", []) if isinstance(claims.get("roles"), list) else [])
    if any(not isinstance(value, str) or not value or len(value) > 128 for value in values):
        raise HTTPException(status_code=401, detail="Invalid identity claims")
    return frozenset(values)


def authenticate_oidc(token: str) -> Actor:
    issuer = os.getenv("OIDC_ISSUER", "")
    audience = os.getenv("OIDC_AUDIENCE", "")
    jwks_url = os.getenv("OIDC_JWKS_URL", "")
    introspection_url = os.getenv("OIDC_INTROSPECTION_URL", "")
    client_id = os.getenv("OIDC_CLIENT_ID", "")
    client_secret = os.getenv("OIDC_CLIENT_SECRET", "")
    trusted_hosts = _normalise_hosts(os.getenv("OIDC_TRUSTED_HOSTS", "").split(","))
    environment = os.getenv("APP_ENV", "development").strip().lower()
    require_https = environment in {"staging", "production"}
    if not all((issuer, audience, jwks_url, introspection_url, client_id, client_secret, trusted_hosts)):
        raise HTTPException(status_code=503, detail="Identity provider is not configured")
    validate_provider_urls(issuer, jwks_url, introspection_url, trusted_hosts=trusted_hosts, require_https=require_https)
    try:
        signing_key = PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=300).get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    except (jwt.PyJWTError, OSError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid access token") from None
    subject = claims.get("sub")
    tenant = claims.get("tenant_id") or claims.get("tid") or os.getenv("OIDC_DEFAULT_TENANT", "")
    if not isinstance(subject, str) or not subject or not isinstance(tenant, str) or not tenant or len(tenant) > 256:
        raise HTTPException(status_code=401, detail="Invalid tenant identity claims")
    roles = _roles(claims)
    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
    request = urllib.request.Request(
        introspection_url,
        data=urllib.parse.urlencode({"token": token}).encode("utf-8"),
        headers={"Authorization": f"Basic {credentials}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as response:  # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
            status = json.load(response)
    except (OSError, ValueError, urllib.error.URLError):
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    if not isinstance(status, dict) or status.get("active") is not True or status.get("sub") != subject:
        raise HTTPException(status_code=401, detail="Inactive access token")
    return Actor(subject=subject, tenant_id=tenant, roles=roles)

