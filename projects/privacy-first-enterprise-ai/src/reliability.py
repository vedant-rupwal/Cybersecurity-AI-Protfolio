"""Checksummed authorized index snapshots for local recovery testing."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from retrieve import Principal, search


class SnapshotIntegrityError(ValueError):
    """Raised when a recovery snapshot is missing or has been modified."""


@dataclass
class AuthorizedIndex:
    documents: list[dict]

    def snapshot(self) -> bytes:
        payload = json.dumps(self.documents, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        return json.dumps({"sha256": digest, "documents": json.loads(payload)}, sort_keys=True, separators=(",", ":")).encode("utf-8")

    @classmethod
    def restore(cls, snapshot: bytes) -> "AuthorizedIndex":
        try:
            envelope = json.loads(snapshot)
            documents = envelope["documents"]
            expected = envelope["sha256"]
            payload = json.dumps(documents, sort_keys=True, separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
            raise SnapshotIntegrityError("invalid index snapshot") from exc
        actual = hashlib.sha256(payload).hexdigest()
        if actual != expected:
            raise SnapshotIntegrityError("index snapshot checksum mismatch")
        if not isinstance(documents, list):
            raise SnapshotIntegrityError("index documents must be a list")
        return cls(documents)

    def search(self, query: str, principal: Principal) -> list[dict]:
        return search(query, principal, self.documents)
