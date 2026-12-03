"""Strict JWT identity verifier suitable for injection into the API boundary."""

from __future__ import annotations

import jwt
from fastapi import HTTPException

from retrieve import VerifiedPrincipal


class JwtIdentityVerifier:
    def __init__(self, signing_key: object, issuer: str, audience: str):
        self.signing_key = signing_key
        self.issuer = issuer
        self.audience = audience

    def authenticate(self, token: str) -> VerifiedPrincipal:
        try:
            claims = jwt.decode(
                token,
                self.signing_key,
                algorithms=["RS256"],
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["exp", "iat", "iss", "aud", "sub", "tenant", "department"]},
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=401, detail="Invalid access token") from exc
        roles = claims.get("roles")
        tenant = claims.get("tenant")
        department = claims.get("department")
        if (
            not isinstance(tenant, str)
            or not tenant
            or not isinstance(department, str)
            or not department
            or not isinstance(roles, list)
            or any(not isinstance(role, str) for role in roles)
        ):
            raise HTTPException(status_code=401, detail="Invalid identity claims")
        return VerifiedPrincipal.from_verified_claims(
            tenant=tenant,
            department=department,
            roles=frozenset(roles),
            issuer=self.issuer,
            subject=claims["sub"],
        )
