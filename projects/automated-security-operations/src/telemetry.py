"""Validate and normalize security telemetry before correlation.

The collector is intentionally offline and append-only for this portfolio
milestone.  It models the boundary a SIEM or message bus adapter would use:
every event has a stable ID, an aware timestamp, an actor, a source, and a
type.  Duplicate IDs are rejected so a replay cannot create a second alert.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable


ALLOWED_SOURCES = frozenset({"identity", "api", "database", "model"})
REQUIRED_FIELDS = frozenset({"id", "time", "actor", "source", "type"})


class TelemetryValidationError(ValueError):
    """Raised when an event is not safe to pass to the correlation layer."""


class TelemetryIngestor:
    """Normalize events and reject malformed or replayed telemetry."""

    def __init__(self, allowed_sources: Iterable[str] = ALLOWED_SOURCES) -> None:
        self.allowed_sources = frozenset(allowed_sources)
        self.events: list[dict] = []
        self.rejections: list[dict] = []
        self._seen_ids: set[str] = set()

    @staticmethod
    def _normalize(event: dict, allowed_sources: frozenset[str]) -> dict:
        if not isinstance(event, dict):
            raise TelemetryValidationError("event must be an object")
        missing = sorted(REQUIRED_FIELDS - event.keys())
        if missing:
            raise TelemetryValidationError(f"missing fields: {', '.join(missing)}")
        for field in ("id", "actor", "source", "type"):
            if not isinstance(event[field], str) or not event[field].strip():
                raise TelemetryValidationError(f"{field} must be a non-empty string")
        if event["source"] not in allowed_sources:
            raise TelemetryValidationError(f"unsupported source: {event['source']}")
        try:
            timestamp = datetime.fromisoformat(event["time"])
        except (TypeError, ValueError) as exc:
            raise TelemetryValidationError("time must be ISO-8601") from exc
        if timestamp.tzinfo is None:
            raise TelemetryValidationError("time requires a timezone")
        normalized = {
            "id": event["id"].strip(),
            "time": timestamp.isoformat(),
            "actor": event["actor"].strip(),
            "source": event["source"].strip(),
            "type": event["type"].strip(),
        }
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            raise TelemetryValidationError("payload must be an object")
        normalized["payload"] = dict(payload)
        return normalized

    def ingest(self, event: dict) -> bool:
        """Accept one event; return ``False`` for a duplicate replay."""
        try:
            normalized = self._normalize(event, self.allowed_sources)
        except TelemetryValidationError as exc:
            self.rejections.append({"id": event.get("id") if isinstance(event, dict) else None, "reason": str(exc)})
            return False
        if normalized["id"] in self._seen_ids:
            self.rejections.append({"id": normalized["id"], "reason": "duplicate event id"})
            return False
        self._seen_ids.add(normalized["id"])
        self.events.append(normalized)
        return True

    def ingest_many(self, events: Iterable[dict]) -> dict:
        accepted_before = len(self.events)
        rejected_before = len(self.rejections)
        for event in events:
            self.ingest(event)
        return {
            "accepted": len(self.events) - accepted_before,
            "rejected": len(self.rejections) - rejected_before,
            "total_accepted": len(self.events),
            "total_rejected": len(self.rejections),
        }

    def ingest_jsonl(self, path: str | Path) -> dict:
        """Ingest newline-delimited JSON without silently skipping bad rows."""
        rows = []
        for line_number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                self.rejections.append({"line": line_number, "reason": f"invalid JSON: {exc.msg}"})
        return self.ingest_many(rows)

    def correlation_events(self) -> list[dict]:
        """Return the stable subset expected by the correlation engine."""
        return [
            {key: event[key] for key in ("id", "time", "actor", "type")}
            for event in self.events
        ]
