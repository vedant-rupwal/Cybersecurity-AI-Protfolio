"""Portable, read-only connector contract for local collection adapters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from app.control_plane import ControlPlane
from app.egress import EgressPolicy
from app.models import Actor
from app.policy import KNOWN_CAPABILITIES
from app.telemetry import TelemetryEnvelope


class ConnectorRejected(Exception):
    """Raised when a connector violates the collection boundary."""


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

