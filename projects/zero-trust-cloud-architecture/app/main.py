"""Initial API surface. Protected resource endpoints await verified identity."""

import os

import psycopg
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Zero Trust Architecture Demonstration",
    version="0.1.0",
    description="Week 1 scaffold with health endpoints only.",
)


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
