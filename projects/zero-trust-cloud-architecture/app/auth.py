"""OIDC access-token validation using a configured JWKS endpoint."""

import os

import jwt
from fastapi import HTTPException
from jwt import PyJWKClient

from app.policy import Principal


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
    if not all((issuer, audience, jwks_url)):
        raise HTTPException(status_code=503, detail="Identity provider is not configured")
    try:
        key = PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=300).get_signing_key_from_jwt(token).key
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid access token") from None
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail="Identity provider is unavailable") from None
    return verify_token(token, key, issuer, audience)
