"""Local sovereign security platform control-plane API."""

from __future__ import annotations

from dataclasses import asdict
import base64
import hashlib
import os
import binascii
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from app.auth import current_actor
from app.control_plane import ControlPlane, ObjectNotFound, StateConflict
from app.crypto import EnvelopeCipher, LocalDerivedKeyProvider
from app.models import Actor, Agent
from app.policy import PolicyDenied
from app.telemetry import SourceIdentity, TelemetryEnvelope


app = FastAPI(
    title="Sovereign Security Platform",
    version="0.1.0",
    description="Customer-controlled control plane with fail-closed approvals and local-only execution defaults.",
)


def _configured_state_cipher() -> EnvelopeCipher | None:
    encoded = os.getenv("PLATFORM_STATE_KEY_B64", "")
    environment = os.getenv("APP_ENV", "development").strip().lower()
    if not encoded:
        if environment in {"staging", "production"}:
            raise RuntimeError("PLATFORM_STATE_KEY_B64 is required outside development")
        return None
    try:
        key = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise RuntimeError("PLATFORM_STATE_KEY_B64 is invalid") from None
    if len(key) < 32:
        raise RuntimeError("PLATFORM_STATE_KEY_B64 must contain at least 32 bytes")
    return EnvelopeCipher(LocalDerivedKeyProvider(key))


control_plane = ControlPlane(
    db_path=os.getenv("PLATFORM_STATE_DB", "state/control-plane.sqlite3"),
    cipher=_configured_state_cipher(),
)

# These fixtures make the local appliance demonstrable without implying that
# they are production agents.  A deployed tenant must provision its own signed
# agent identities and capabilities.
for _agent in (
    Agent("collector-agent", "demo", frozenset({"telemetry.read"})),
    Agent("analysis-agent", "demo", frozenset({"finding.analyze", "model.infer", "remediation.propose"})),
    Agent("remediation-agent", "demo", frozenset({"remediation.execute"})),
):
    control_plane.register_agent(_agent)


class JobRequest(BaseModel):
    agent_id: str = Field(min_length=1, max_length=128)
    action: str = Field(min_length=1, max_length=128)
    target: str = Field(min_length=1, max_length=512)
    parameters: dict[str, Any] = Field(default_factory=dict)
    expires_in_seconds: int = Field(default=900, ge=60, le=3600)


class RejectionRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=512)


class SourceRequest(BaseModel):
    source_id: str = Field(min_length=1, max_length=128)
    public_key_b64: str = Field(min_length=40, max_length=128)
    capabilities: list[str] = Field(min_length=1, max_length=10)


class TelemetryRequest(BaseModel):
    source_id: str = Field(min_length=1, max_length=128)
    sequence: int = Field(gt=0)
    event_type: str = Field(min_length=1, max_length=128)
    observed_at: str = Field(min_length=1, max_length=64)
    classification: str = Field(min_length=1, max_length=32)
    payload_sha256: str = Field(min_length=64, max_length=64)
    signature_b64: str = Field(min_length=80, max_length=128)


def _json(value: Any) -> Any:
    if hasattr(value, "value"):
        return value.value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "__dataclass_fields__"):
        return {key: _json(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {key: _json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_json(item) for item in value]
    return value


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, ObjectNotFound):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, PolicyDenied):
        return HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, StateConflict):
        return HTTPException(status_code=409, detail=str(exc))
    return HTTPException(status_code=422, detail=str(exc))


@app.get("/healthz", tags=["operations"])
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "local-control-plane"}


@app.get("/readyz", tags=["operations"])
def readiness() -> dict[str, Any]:
    """Report whether the appliance can safely accept protected traffic."""
    environment = os.getenv("APP_ENV", "development").strip().lower()
    auth_mode = os.getenv("PLATFORM_AUTH_MODE", "bootstrap").strip().lower()
    if auth_mode == "oidc":
        identity_ready = all(
            os.getenv(name, "")
            for name in (
                "OIDC_ISSUER",
                "OIDC_AUDIENCE",
                "OIDC_JWKS_URL",
                "OIDC_INTROSPECTION_URL",
                "OIDC_CLIENT_ID",
                "OIDC_CLIENT_SECRET",
                "OIDC_TRUSTED_HOSTS",
            )
        )
    else:
        identity_ready = len(os.getenv("PLATFORM_AUTH_SECRET", "").encode("utf-8")) >= 32
    checks = {
        "persistent_storage": control_plane.has_persistent_storage,
        "storage_backend": control_plane.storage_kind,
        "ha_storage": control_plane.storage_kind == "postgresql",
        "customer_key_encryption": control_plane.encryption_enabled,
        "audit_chain": control_plane.audit_chain_verified,
        "authentication": identity_ready,
        "auth_mode": auth_mode if auth_mode in {"bootstrap", "oidc"} else "invalid",
    }
    required = ["persistent_storage", "audit_chain", "authentication"]
    if environment in {"staging", "production"}:
        required.extend(("customer_key_encryption", "ha_storage"))
    ready = checks["auth_mode"] != "invalid" and all(checks[name] for name in required)
    payload = {"status": "ready" if ready else "not_ready", "environment": environment, "checks": checks}
    if not ready:
        raise HTTPException(status_code=503, detail=payload)
    return payload


@app.get("/v1/agents", tags=["control-plane"])
def list_agents(actor: Actor = Depends(current_actor)) -> list[dict[str, Any]]:
    return [_json(agent) for agent in control_plane.list_agents(actor)]


@app.post("/v1/sources", status_code=201, tags=["collection"])
def enroll_source(request: SourceRequest, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        source = SourceIdentity(
            source_id=request.source_id,
            tenant_id=actor.tenant_id,
            public_key=base64.b64decode(request.public_key_b64, validate=True),
            capabilities=frozenset(request.capabilities),
        )
        control_plane.register_source(actor, source)
    except (ValueError, base64.binascii.Error, PolicyDenied, StateConflict, ObjectNotFound) as exc:
        raise _error(exc) from None
    return {"source_id": source.source_id, "tenant_id": source.tenant_id, "capabilities": sorted(source.capabilities)}


@app.get("/v1/sources", tags=["collection"])
def list_sources(actor: Actor = Depends(current_actor)) -> list[dict[str, Any]]:
    return [
        {
            "source_id": source.source_id,
            "tenant_id": source.tenant_id,
            "capabilities": sorted(source.capabilities),
            "public_key_sha256": hashlib.sha256(source.public_key).hexdigest(),
        }
        for source in control_plane.list_sources(actor)
    ]


@app.get("/v1/sources/status", tags=["collection"])
def source_status(
    stale_after_seconds: int = Query(default=300, ge=30, le=86_400),
    actor: Actor = Depends(current_actor),
) -> list[dict[str, Any]]:
    try:
        return control_plane.source_status(actor, stale_after_seconds=stale_after_seconds)
    except ValueError as exc:
        raise _error(exc) from None


@app.post("/v1/telemetry", status_code=202, tags=["collection"])
def ingest_telemetry(request: TelemetryRequest, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        envelope = TelemetryEnvelope(
            source_id=request.source_id,
            sequence=request.sequence,
            event_type=request.event_type,
            observed_at=request.observed_at,
            classification=request.classification,
            payload_sha256=request.payload_sha256,
        )
        return control_plane.ingest_telemetry(actor, envelope, request.signature_b64)
    except (ObjectNotFound, StateConflict, PolicyDenied, ValueError) as exc:
        raise _error(exc) from None


@app.post("/v1/jobs", status_code=202, tags=["control-plane"])
def submit_job(request: JobRequest, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        job = control_plane.submit_job(actor, **request.model_dump())
    except (ValueError, ObjectNotFound, StateConflict, PolicyDenied) as exc:
        raise _error(exc) from None
    return _json(job)


@app.get("/v1/jobs/{job_id}", tags=["control-plane"])
def get_job(job_id: str, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        return _json(control_plane.get_job(actor, job_id))
    except ObjectNotFound as exc:
        raise _error(exc) from None


@app.post("/v1/jobs/{job_id}/approve", tags=["control-plane"])
def approve_job(job_id: str, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        return _json(control_plane.approve_job(actor, job_id))
    except (ObjectNotFound, StateConflict, PolicyDenied) as exc:
        raise _error(exc) from None


@app.post("/v1/jobs/{job_id}/reject", tags=["control-plane"])
def reject_job(job_id: str, request: RejectionRequest, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        return _json(control_plane.reject_job(actor, job_id, request.reason))
    except (ValueError, ObjectNotFound, StateConflict, PolicyDenied) as exc:
        raise _error(exc) from None


@app.post("/v1/jobs/{job_id}/execute", tags=["control-plane"])
def execute_job(job_id: str, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    try:
        return _json(control_plane.execute_job(actor, job_id))
    except (ObjectNotFound, StateConflict, PolicyDenied) as exc:
        raise _error(exc) from None


@app.post("/v1/jobs/{job_id}/run", tags=["control-plane"])
def run_job(job_id: str, actor: Actor = Depends(current_actor)) -> dict[str, Any]:
    """Run a queued non-destructive job with the safe local executor."""
    try:
        return _json(control_plane.run_job(actor, job_id))
    except (ObjectNotFound, StateConflict, PolicyDenied) as exc:
        raise _error(exc) from None


@app.get("/v1/audit", tags=["control-plane"])
def audit(actor: Actor = Depends(current_actor)) -> list[dict[str, Any]]:
    return [_json(event) for event in control_plane.audit_events(actor)]

