"""Portable, read-only connector contract for local collection adapters."""

from __future__ import annotations

import gzip
import hashlib
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.control_plane import ControlPlane
from app.egress import EgressPolicy
from app.models import Actor
from app.policy import KNOWN_CAPABILITIES
from app.telemetry import TelemetryEnvelope


class ConnectorRejected(Exception):
    """Raised when a connector violates the collection boundary."""


MAX_LOCAL_LINE_BYTES = 1_048_576


@dataclass(frozen=True)
class ConnectorSpec:
    connector_id: str
    version: str
    source_kind: str
    required_capability: str = "telemetry.read"
    endpoint: str | None = None
    read_only: bool = True
    max_batch_size: int = 100

    def validate(self) -> None:
        if not self.connector_id or len(self.connector_id) > 128 or not self.version or len(self.version) > 64:
            raise ConnectorRejected("connector identity is invalid")
        if not self.source_kind or len(self.source_kind) > 128:
            raise ConnectorRejected("connector source kind is invalid")
        if self.required_capability not in KNOWN_CAPABILITIES:
            raise ConnectorRejected("connector capability is not registered")
        if not self.read_only:
            raise ConnectorRejected("collection connectors must be read-only")
        if not isinstance(self.max_batch_size, int) or not 0 < self.max_batch_size <= 10_000:
            raise ConnectorRejected("connector batch size is invalid")


@dataclass(frozen=True)
class CollectionRequest:
    tenant_id: str
    source_id: str
    cursor: str | None
    limit: int


@dataclass(frozen=True)
class CollectionRecord:
    envelope: TelemetryEnvelope
    signature_b64: str


@dataclass(frozen=True)
class CollectionBatch:
    records: tuple[CollectionRecord, ...]
    next_cursor: str | None = None


class LocalLineConnector:
    """Read bounded local log lines and emit digest-only signed envelopes.

    The connector never sends or persists the source line.  It keeps only a
    line-number cursor in the control plane and signs the SHA-256 digest of
    each line.  Plain files and ``.gz`` files are supported so a customer can
    point the appliance at an on-host export without granting network egress.
    The private key is supplied by the caller and must come from a customer
    secret/KMS boundary in a deployed appliance; it is never serialized here.
    """

    def __init__(
        self,
        *,
        connector_id: str,
        path: str | Path,
        allowed_root: str | Path,
        event_type: str,
        classification: str,
        private_key: Ed25519PrivateKey,
        max_line_bytes: int = MAX_LOCAL_LINE_BYTES,
    ) -> None:
        self.spec = ConnectorSpec(
            connector_id=connector_id,
            version="1.0.0",
            source_kind="local-line-file",
            endpoint=None,
            max_batch_size=1_000,
        )
        self._path = self._safe_path(path, allowed_root)
        self._event_type = event_type
        self._classification = classification
        self._private_key = private_key
        self._max_line_bytes = max_line_bytes
        if not event_type or len(event_type) > 128 or any(ord(char) < 32 for char in event_type):
            raise ConnectorRejected("local connector event type is invalid")
        if classification not in {"public", "internal", "confidential", "restricted"}:
            raise ConnectorRejected("local connector classification is invalid")
        if not isinstance(private_key, Ed25519PrivateKey):
            raise ConnectorRejected("local connector requires an Ed25519 private key")
        if not isinstance(max_line_bytes, int) or not 0 < max_line_bytes <= MAX_LOCAL_LINE_BYTES:
            raise ConnectorRejected("local connector line bound is invalid")

    @staticmethod
    def _safe_path(path: str | Path, allowed_root: str | Path) -> Path:
        root = Path(allowed_root).expanduser().resolve(strict=True)
        candidate = Path(path).expanduser().resolve(strict=True)
        if not candidate.is_file():
            raise ConnectorRejected("local connector path must be a regular file")
        try:
            candidate.relative_to(root)
        except ValueError:
            raise ConnectorRejected("local connector path is outside the allowed root") from None
        return candidate

    def collect(self, request: CollectionRequest) -> CollectionBatch:
        if not request.source_id:
            raise ConnectorRejected("local connector source identity is required")
        try:
            start = 0 if request.cursor is None else int(request.cursor)
        except (TypeError, ValueError):
            raise ConnectorRejected("local connector cursor is invalid") from None
        if start < 0 or start > 2_147_483_647:
            raise ConnectorRejected("local connector cursor is invalid")
        opener = gzip.open if self._path.suffix.lower() == ".gz" else open
        records: list[CollectionRecord] = []
        line_number = start
        with opener(self._path, "rb") as stream:
            for _ in range(start):
                if not stream.readline(self._max_line_bytes + 1):
                    return CollectionBatch(())
            while len(records) < request.limit:
                raw = stream.readline(self._max_line_bytes + 1)
                if not raw:
                    break
                if len(raw) > self._max_line_bytes and not raw.endswith((b"\n", b"\r")):
                    raise ConnectorRejected("local connector line exceeds the configured bound")
                line_number += 1
                digest = hashlib.sha256(raw.rstrip(b"\r\n")).hexdigest()
                envelope = TelemetryEnvelope(
                    source_id=request.source_id,
                    sequence=line_number,
                    event_type=self._event_type,
                    observed_at=datetime.now(timezone.utc).isoformat(),
                    classification=self._classification,
                    payload_sha256=digest,
                )
                signature = self._private_key.sign(envelope.canonical_bytes())
                records.append(CollectionRecord(envelope, _b64(signature)))
        return CollectionBatch(tuple(records), str(line_number) if records else request.cursor)


def _b64(value: bytes) -> str:
    import base64

    return base64.b64encode(value).decode("ascii")


class ReadOnlyConnector(Protocol):
    spec: ConnectorSpec

    def collect(self, request: CollectionRequest) -> CollectionBatch:
        """Collect from a customer-local source without changing it."""


class ConnectorRegistry:
    """Register and run adapters only through the control-plane boundary."""

    def __init__(self, control_plane: ControlPlane, egress_policy: EgressPolicy | None = None) -> None:
        self._control_plane = control_plane
        self._egress_policy = egress_policy or EgressPolicy()
        self._connectors: dict[str, ReadOnlyConnector] = {}

    def register(self, connector: ReadOnlyConnector) -> None:
        connector.spec.validate()
        if connector.spec.endpoint and not self._egress_policy.allows(connector.spec.endpoint):
            raise ConnectorRejected("connector endpoint is outside the egress policy")
        if connector.spec.connector_id in self._connectors:
            raise ConnectorRejected("connector identity is already registered")
        self._connectors[connector.spec.connector_id] = connector

    def list_specs(self) -> list[ConnectorSpec]:
        return [connector.spec for connector in self._connectors.values()]

    def collect(self, actor: Actor, *, connector_id: str, source_id: str, cursor: str | None = None, limit: int = 100) -> dict[str, Any]:
        connector = self._connectors.get(connector_id)
        if connector is None:
            raise ConnectorRejected("connector is not registered")
        if not isinstance(limit, int) or not 0 < limit <= connector.spec.max_batch_size:
            raise ConnectorRejected("collection limit is invalid")
        request = CollectionRequest(actor.tenant_id, source_id, cursor, limit)
        batch = connector.collect(request)
        if len(batch.records) > limit:
            raise ConnectorRejected("connector exceeded its declared batch limit")
        accepted = 0
        for record in batch.records:
            if record.envelope.source_id != source_id:
                raise ConnectorRejected("connector returned a different source identity")
            self._control_plane.ingest_telemetry(actor, record.envelope, record.signature_b64)
            accepted += 1
        if batch.next_cursor is not None and (not isinstance(batch.next_cursor, str) or len(batch.next_cursor) > 256):
            raise ConnectorRejected("connector cursor is invalid")
        return {"connector_id": connector_id, "source_id": source_id, "accepted": accepted, "next_cursor": batch.next_cursor}

