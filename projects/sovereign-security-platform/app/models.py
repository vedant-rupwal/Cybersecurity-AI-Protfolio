"""Bounded domain objects shared by the sovereign control plane.

The control plane deliberately stores references and digests rather than
credentials, bearer tokens, or unbounded source contents.  Customer data is
expected to remain behind the local collection boundary.
"""

from __future__ import annotations

import hashlib
import json
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from typing import Any, Mapping


MAX_TEXT = 512
MAX_PARAMETERS = 50
FORBIDDEN_KEY_PARTS = ("password", "passwd", "secret", "token", "private_key", "credential")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().isoformat()


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _validate_key(key: Any, path: str) -> str:
    if not isinstance(key, str) or not key or len(key) > 128:
        raise ValueError(f"{path} contains an invalid key")
    lowered = key.lower()
    if any(part in lowered for part in FORBIDDEN_KEY_PARTS):
        raise ValueError(f"{path}.{key} may not contain credential material")
    return key


def validate_parameters(value: Mapping[str, Any], *, path: str = "parameters") -> dict[str, Any]:
    """Return a bounded, JSON-compatible parameter copy without secrets."""
    if not isinstance(value, Mapping) or len(value) > MAX_PARAMETERS:
        raise ValueError(f"{path} must be an object with at most {MAX_PARAMETERS} entries")

    def walk(item: Any, current_path: str, depth: int = 0) -> Any:
        if depth > 4:
            raise ValueError(f"{current_path} is nested too deeply")
        if isinstance(item, Mapping):
            if len(item) > MAX_PARAMETERS:
                raise ValueError(f"{current_path} has too many entries")
            return {
                _validate_key(key, current_path): walk(child, f"{current_path}.{key}", depth + 1)
                for key, child in item.items()
            }
        if isinstance(item, (list, tuple)):
            if len(item) > MAX_PARAMETERS:
                raise ValueError(f"{current_path} has too many items")
            return [walk(child, f"{current_path}[{index}]", depth + 1) for index, child in enumerate(item)]
        if isinstance(item, (str, int, float, bool)) or item is None:
            if isinstance(item, str) and len(item) > MAX_TEXT:
                raise ValueError(f"{current_path} is too long")
            return item
        raise ValueError(f"{current_path} contains an unsupported value")

    return walk(value, path)


class JobState(StrEnum):
    QUEUED = "queued"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    RUNNING = "running"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"


class Decision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Actor:
    subject: str
    tenant_id: str
    roles: frozenset[str]


@dataclass(frozen=True)
class Agent:
    agent_id: str
    tenant_id: str
    capabilities: frozenset[str]


@dataclass
class Job:
    job_id: str
    tenant_id: str
    agent_id: str
    action: str
    target: str
    parameters: dict[str, Any]
    requested_by: str
    status: JobState
    action_digest: str
    created_at: datetime
    expires_at: datetime
    approval_id: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None


@dataclass
class Approval:
    approval_id: str
    job_id: str
    tenant_id: str
    approved_by: str
    decision: Decision
    action_digest: str
    nonce: str
    created_at: datetime
    expires_at: datetime
    used_at: datetime | None = None


@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    tenant_id: str
    event_type: str
    actor: str
    object_id: str
    created_at: datetime
    details: dict[str, Any] = field(default_factory=dict)
    previous_hash: str = ""
    event_hash: str = ""


def job_digest(*, tenant_id: str, agent_id: str, action: str, target: str, parameters: Mapping[str, Any]) -> str:
    payload = {
        "tenant_id": tenant_id,
        "agent_id": agent_id,
        "action": action,
        "target": target,
        "parameters": validate_parameters(parameters),
    }
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_urlsafe(12)}"


def bounded_expiry(seconds: int) -> datetime:
    if not isinstance(seconds, int) or seconds < 60 or seconds > 3600:
        raise ValueError("expiry must be between 60 and 3600 seconds")
    return utc_now() + timedelta(seconds=seconds)

