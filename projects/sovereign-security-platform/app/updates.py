"""Verification for signed software/model/intelligence update bundles."""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.models import canonical_json


class UpdateRejected(Exception):
    """Raised when an update fails signature, integrity, or freshness checks."""


@dataclass(frozen=True)
class UpdateManifest:
    package_id: str
    version: str
    kind: str
    artifact_sha256: str
    artifact_size: int
    issued_at: str
    expires_at: str
    key_id: str

    def payload(self) -> dict[str, str | int]:
        return {
            "package_id": self.package_id,
            "version": self.version,
            "kind": self.kind,
            "artifact_sha256": self.artifact_sha256,
            "artifact_size": self.artifact_size,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "key_id": self.key_id,
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json(self.payload())


def verify_signed_update(
    manifest: UpdateManifest,
    signature_b64: str,
    artifact: bytes,
    trusted_keys: Mapping[str, bytes],
    *,
    now: datetime | None = None,
) -> None:
    """Verify an update before it is unpacked or installed."""
    if manifest.kind not in {"software", "model", "threat-intelligence"}:
        raise UpdateRejected("update kind is not approved")
    if manifest.artifact_size != len(artifact):
        raise UpdateRejected("artifact size does not match manifest")
    if hashlib.sha256(artifact).hexdigest() != manifest.artifact_sha256:
        raise UpdateRejected("artifact digest does not match manifest")
    try:
        issued = datetime.fromisoformat(manifest.issued_at)
        expires = datetime.fromisoformat(manifest.expires_at)
    except ValueError:
        raise UpdateRejected("manifest timestamps are invalid") from None
    current = now or datetime.now(timezone.utc)
    if issued.tzinfo is None or expires.tzinfo is None or issued > current or expires <= current:
        raise UpdateRejected("update is outside its validity window")
    key_bytes = trusted_keys.get(manifest.key_id)
    if key_bytes is None:
        raise UpdateRejected("signing key is not trusted")
    try:
        signature = base64.b64decode(signature_b64, validate=True)
        Ed25519PublicKey.from_public_bytes(key_bytes).verify(signature, manifest.canonical_bytes() + artifact)
    except (ValueError, TypeError, InvalidSignature):
        raise UpdateRejected("update signature is invalid") from None

