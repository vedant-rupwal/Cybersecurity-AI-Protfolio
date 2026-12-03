"""Deterministic multi-source incident correlation over synthetic telemetry."""

from collections import defaultdict
from datetime import datetime, timedelta


def correlate(events: list[dict], window_minutes: int = 15) -> list[dict]:
    if window_minutes < 1:
        raise ValueError("window_minutes must be positive")
    grouped = defaultdict(list)
    for event in events:
        timestamp = datetime.fromisoformat(event["time"])
        if timestamp.tzinfo is None:
            raise ValueError("event time requires a timezone")
        grouped[event["actor"]].append((timestamp, event))

    incidents = []
    for actor, actor_events in grouped.items():
        actor_events.sort(key=lambda item: item[0])
        for start, _ in actor_events:
            window = [
                event for timestamp, event in actor_events
                if start <= timestamp <= start + timedelta(minutes=window_minutes)
            ]
            types = {event["type"] for event in window}
            if {"login_failed", "privilege_changed"} <= types or {"ai_request", "db_access"} <= types:
                signal_ids = sorted(event["id"] for event in window)
                score = min(100, 30 + 20 * len(types) + 5 * max(0, len(window) - len(types)))
                incident_id = f"INC-{actor}-{signal_ids[0]}"
                if not any(item["incident_id"] == incident_id for item in incidents):
                    incidents.append({
                        "incident_id": incident_id,
                        "actor": actor,
                        "risk_score": score,
                        "signal_types": sorted(types),
                        "evidence_ids": signal_ids,
                        "window_start": start.isoformat(),
                        "status": "open",
                    })
                break
    return incidents
