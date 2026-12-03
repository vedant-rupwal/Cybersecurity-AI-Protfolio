"""OIDC access-token validation using a configured JWKS endpoint."""

import os
import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable

import jwt
from fastapi import HTTPException
from jwt import PyJWKClient

from app.policy import Principal


def _normalise_hosts(hosts: Iterable[str] | None) -> set[str]:
    return {
        host.strip().lower().rstrip(".")
        for host in (hosts or ())
        if isinstance(host, str) and host.strip()
    }


def _hostname(parts: urllib.parse.SplitResult) -> str | None:
    try:
        return parts.hostname.lower().rstrip(".") if parts.hostname else None
    except ValueError:
        # urlsplit raises lazily for malformed bracketed IPv6 hosts.
        return None


def validate_provider_urls(
    issuer: str,
    jwks_url: str,
    introspection_url: str,
    *,
    trusted_hosts: Iterable[str] | None,
    require_https: bool = False,
) -> None:
    """Restrict OIDC network calls to explicitly trusted, matching endpoints.

    The allowlist is deliberately required.  A structurally valid URL is not
    sufficient authorization to send bearer tokens or client credentials.
    """
    trusted = _normalise_hosts(trusted_hosts)
    try:
        issuer_parts = urllib.parse.urlsplit(issuer)
        jwks_parts = urllib.parse.urlsplit(jwks_url)
        introspection_parts = urllib.parse.urlsplit(introspection_url)
        issuer_host = _hostname(issuer_parts)
        jwks_host = _hostname(jwks_parts)
        introspection_host = _hostname(introspection_parts)
    except (TypeError, ValueError):
        issuer_host = jwks_host = introspection_host = None
        issuer_parts = jwks_parts = introspection_parts = None

    if issuer_parts is None or jwks_parts is None or introspection_parts is None:
        raise HTTPException(status_code=503, detail="Identity provider configuration is invalid")

    expected_base = issuer_parts.path.rstrip("/") + "/protocol/openid-connect"
    schemes = {issuer_parts.scheme, jwks_parts.scheme, introspection_parts.scheme}
    hosts = {issuer_host, jwks_host, introspection_host}
    if (
        not trusted
        or issuer_parts.scheme not in ("http", "https")
        or len(schemes) != 1
        or any(host is None or host not in trusted for host in hosts)
        or issuer_parts.username
        or issuer_parts.password
        or jwks_parts.username
        or jwks_parts.password
        or introspection_parts.username
        or introspection_parts.password
        or not issuer_host
        or not jwks_host
        or not introspection_host
        or jwks_parts.netloc != introspection_parts.netloc
        or jwks_parts.path != expected_base + "/certs"
        or introspection_parts.path != expected_base + "/token/introspect"
        or any((
            issuer_parts.query,
            issuer_parts.fragment,
            jwks_parts.query,
            jwks_parts.fragment,
            introspection_parts.query,
            introspection_parts.fragment,
        ))
        or (require_https and schemes != {"https"})
    ):
        raise HTTPException(status_code=503, detail="Identity provider configuration is invalid")


def validate_redirect_uris(
    redirect_uris: Iterable[str],
    *,
    trusted_hosts: Iterable[str],
    require_https: bool = False,
) -> None:
    """Validate exact redirect URI entries used by a production identity client."""
    trusted = _normalise_hosts(trusted_hosts)
    values = list(redirect_uris)
    if not trusted or not values:
        raise HTTPException(status_code=503, detail="Identity redirect configuration is invalid")
    for redirect_uri in values:
        try:
            parts = urllib.parse.urlsplit(redirect_uri)
            host = _hostname(parts)
        except (TypeError, ValueError):
            host = None
            parts = None
        if (
            parts is None
            or parts.scheme not in ("http", "https")
            or host is None
            or host not in trusted
            or parts.username
            or parts.password
            or parts.query
            or parts.fragment
            or "*" in redirect_uri
            or (require_https and parts.scheme != "https")
        ):
            raise HTTPException(status_code=503, detail="Identity redirect configuration is invalid")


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
    trusted_hosts = _normalise_hosts(os.getenv("OIDC_TRUSTED_HOSTS", "").split(","))
    environment = os.getenv("APP_ENV", "development").strip().lower()
    require_https = environment in {"staging", "production"}
    if not all((issuer, audience, jwks_url, introspection_url, client_id, client_secret, trusted_hosts)):
        raise HTTPException(status_code=503, detail="Identity provider is not configured")
    validate_provider_urls(
        issuer,
        jwks_url,
        introspection_url,
        trusted_hosts=trusted_hosts,
        require_https=require_https,
    )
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
