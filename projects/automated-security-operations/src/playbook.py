"""Authenticated, one-time approval-gated response actions.

The authority in this module is a deterministic local seam for the synthetic
runbook. Production must replace it with an organization-managed identity,
durable nonce store, and auditable approval service.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import secrets
from threading import RLock


def _utc(value: datetime | None) -> datetime:
    instant = value or datetime.now(timezone.utc)
    if instant.tzinfo is None:
        raise ValueError("approval timestamps require a timezone")
    return instant.astimezone(timezone.utc)


@dataclass(frozen=True)
class Approval:
    """Signed incident-scoped approval issued to an authorized approver."""

    incident_id: str
    approver_id: str
    nonce: str
    issued_at: datetime
    expires_at: datetime
    signature: str


class ApprovalAuthority:
    """Issue and consume signed approvals for the synthetic response runbook."""

    def __init__(self, secret: bytes, authorized_approvers: Iterable[str]):
        if not isinstance(secret, bytes) or len(secret) < 16:
            raise ValueError("approval authority secret must be at least 16 bytes")
        self._secret = secret
        self._authorized = frozenset(
            approver for approver in authorized_approvers
            if isinstance(approver, str) and approver.strip()
        )
        self._used_nonces: set[str] = set()
        self._lock = RLock()

    @staticmethod
    def _canonical(
        incident_id: str,
        approver_id: str,
        nonce: str,
        issued_at: datetime,
        expires_at: datetime,
    ) -> bytes:
        return json.dumps(
            {
                "approver_id": approver_id,
                "expires_at": expires_at.isoformat(),
                "incident_id": incident_id,
                "issued_at": issued_at.isoformat(),
                "nonce": nonce,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

    def _sign(self, approval: Approval) -> str:
        return hmac.new(
            self._secret,
            self._canonical(
                approval.incident_id,
                approval.approver_id,
                approval.nonce,
                approval.issued_at,
                approval.expires_at,
            ),
            hashlib.sha256,
        ).hexdigest()

    def issue(
        self,
        incident_id: str,
        approver_id: str,
        *,
        now: datetime | None = None,
        ttl_seconds: int = 300,
    ) -> Approval:
        if approver_id not in self._authorized:
            raise PermissionError("approver is not authorized")
        if not isinstance(incident_id, str) or not incident_id.strip():
            raise ValueError("incident ID is required")
        if ttl_seconds < 1 or ttl_seconds > 3600:
            raise ValueError("approval TTL must be between 1 and 3600 seconds")
        issued_at = _utc(now)
        expires_at = issued_at + timedelta(seconds=ttl_seconds)
        unsigned = Approval(
            incident_id=incident_id,
            approver_id=approver_id,
            nonce=secrets.token_urlsafe(18),
            issued_at=issued_at,
            expires_at=expires_at,
            signature="",
        )
        return Approval(
            incident_id=unsigned.incident_id,
            approver_id=unsigned.approver_id,
            nonce=unsigned.nonce,
            issued_at=unsigned.issued_at,
            expires_at=unsigned.expires_at,
            signature=self._sign(unsigned),
        )

    def verify_and_consume(
        self,
        approval: Approval,
        incident_id: str,
        *,
        now: datetime | None = None,
    ) -> tuple[bool, str]:
        if not isinstance(approval, Approval):
            return False, "authenticated approval is required"
        instant = _utc(now)
        if approval.incident_id != incident_id:
            return False, "approval is for a different incident"
        if approval.approver_id not in self._authorized:
            return False, "approver is not authorized"
        if approval.expires_at <= approval.issued_at or instant < approval.issued_at or instant > approval.expires_at:
            return False, "approval is expired or not yet valid"
        if not hmac.compare_digest(approval.signature, self._sign(approval)):
            return False, "approval signature is invalid"
        with self._lock:
            if approval.nonce in self._used_nonces:
                return False, "approval nonce has already been used"
            self._used_nonces.add(approval.nonce)
        return True, "authenticated incident-scoped approval"


def contain(
    incident: dict,
    approval: Approval | None = None,
    authority: ApprovalAuthority | None = None,
    *,
    now: datetime | None = None,
) -> dict:
    """Contain an incident only after a valid, unexpired, one-time approval."""
    incident_id = incident.get("incident_id") if isinstance(incident, dict) else None
    audit_time = _utc(now)
    if not isinstance(incident_id, str) or not incident_id:
        return {
            "incident_id": incident_id,
            "action": "contain",
            "status": "awaiting_approval",
            "changed": False,
            "reason": "incident ID is required",
            "audit": {"event": "containment_denied", "timestamp": audit_time.isoformat()},
        }
    if authority is None:
        accepted, reason = False, "authenticated approval authority is required"
    else:
        accepted, reason = authority.verify_and_consume(approval, incident_id, now=now)
    if not accepted:
        return {
            "incident_id": incident_id,
            "action": "contain",
            "status": "awaiting_approval",
            "changed": False,
            "reason": reason,
            "audit": {
                "event": "containment_denied",
                "incident_id": incident_id,
                "approver_id": getattr(approval, "approver_id", None),
                "nonce": getattr(approval, "nonce", None),
                "timestamp": audit_time.isoformat(),
            },
        }
    return {
        "incident_id": incident_id,
        "action": "contain",
        "status": "executed",
        "changed": True,
        "reason": reason,
        "audit": {
            "event": "containment_executed",
            "incident_id": incident_id,
            "approver_id": approval.approver_id,
            "nonce": approval.nonce,
            "timestamp": audit_time.isoformat(),
        },
    }
