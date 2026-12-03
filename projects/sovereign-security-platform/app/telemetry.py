"""Signed, bounded telemetry envelopes for local collection agents."""

from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.models import canonical_json


class TelemetryRejected(Exception):
    """Raised when an envelope cannot be trusted or would replay."""


HEX64 = re.compile(r"^[0-9a-f]{64}$")
CLASSIFICATIONS = frozenset({"public", "internal", "confidential", "restricted"})


@dataclass(frozen=True)
class SourceIdentity:
    source_id: str
    tenant_id: str
    public_key: bytes
    capabilities: frozenset[str]


@dataclass(frozen=True)
class TelemetryEnvelope:
    source_id: str
    sequence: int
    event_type: str
    observed_at: str
    classification: str
    payload_sha256: str

    def payload(self) -> dict[str, str | int]:
        return {
            "source_id": self.source_id,
            "sequence": self.sequence,
            "event_type": self.event_type,
            "observed_at": self.observed_at,
            "classification": self.classification,
            "payload_sha256": self.payload_sha256,
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json(self.payload())


def verify_envelope(identity: SourceIdentity, envelope: TelemetryEnvelope, signature_b64: str, last_sequence: int) -> None:
    if identity.source_id != envelope.source_id:
        raise TelemetryRejected("source identity does not match envelope")
    if "telemetry.read" not in identity.capabilities:
        raise TelemetryRejected("source lacks telemetry capability")
    if len(identity.public_key) != 32:
        raise TelemetryRejected("source public key is invalid")
    if not isinstance(envelope.sequence, int) or envelope.sequence <= last_sequence:
        raise TelemetryRejected("telemetry sequence is a replay or invalid")
    if not envelope.event_type or len(envelope.event_type) > 128 or any(ord(char) < 32 for char in envelope.event_type):
        raise TelemetryRejected("event type is invalid")
    if not envelope.observed_at or len(envelope.observed_at) > 64:
        raise TelemetryRejected("event timestamp is invalid")
    try:
        datetime.fromisoformat(envelope.observed_at.replace("Z", "+00:00"))
    except ValueError:
        raise TelemetryRejected("event timestamp is invalid") from None
    if envelope.classification not in CLASSIFICATIONS:
        raise TelemetryRejected("classification is invalid")
    if not isinstance(envelope.payload_sha256, str) or not HEX64.fullmatch(envelope.payload_sha256):
        raise TelemetryRejected("payload digest is invalid")
    try:
        signature = base64.b64decode(signature_b64, validate=True)
        Ed25519PublicKey.from_public_bytes(identity.public_key).verify(signature, envelope.canonical_bytes())
    except (ValueError, TypeError, InvalidSignature, binascii.Error):
        raise TelemetryRejected("telemetry signature is invalid") from None

