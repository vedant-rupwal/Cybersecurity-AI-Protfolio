"""Demonstration API with fail-closed OIDC protected resource reads."""

import os

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.audit import emit_event
from app.auth import authenticate
from app.policy import Principal, Resource, can_read

app = FastAPI(
    title="Zero Trust Architecture Demonstration",
    version="0.1.0",
    description="Synthetic resources protected by signed identity and department policy.",
)
bearer = HTTPBearer(auto_error=False)


def current_principal(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Principal:
    if credentials is None:
        emit_event("authentication_failed", "anonymous")
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        return authenticate(credentials.credentials)
    except HTTPException:
        emit_event("authentication_failed", "anonymous")
        raise


@app.get("/healthz", tags=["operations"])
def health() -> dict[str, str]:
    """Report process health without exposing configuration or data."""
    return {"status": "ok"}


@app.get("/readyz", tags=["operations"])
def readiness() -> dict[str, str]:
    """Check the private database dependency without returning stored records."""
    if not all(os.getenv(key) for key in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD")):
        raise HTTPException(status_code=503, detail="Database is not configured")
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=2,
        ) as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database is unavailable") from None
    return {"status": "ready"}


@app.get("/resources/{resource_id}", tags=["resources"])
def get_resource(resource_id: str, principal: Principal = Depends(current_principal)) -> dict[str, str]:
    """Return only a resource authorized for a verified principal."""
    if not (principal.roles & {"reader", "confidential_reader"}):
        emit_event("authorization_denied", principal.subject, resource_id)
        raise HTTPException(status_code=403, detail="Read role required")
    if not all(os.getenv(key) for key in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD")):
        raise HTTPException(status_code=503, detail="Database is not configured")
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=2,
        ) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT resource_id, department, classification, title, summary "
                    "FROM resources WHERE resource_id = %s AND department = %s",
                    (resource_id, principal.department),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database is unavailable") from None
    if row is None or not can_read(principal, Resource(row[0], row[1], row[2])):
        emit_event("resource_not_found", principal.subject, resource_id)
        raise HTTPException(status_code=404, detail="Resource not found")
    emit_event("resource_read", principal.subject, resource_id)
    return {"resource_id": row[0], "department": row[1], "classification": row[2], "title": row[3], "summary": row[4]}
