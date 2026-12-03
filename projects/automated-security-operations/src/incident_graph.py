"""Actor/time incident graph over normalized security events."""

from __future__ import annotations

from datetime import datetime, timedelta


def build_incident_graph(events: list[dict], window_minutes: int = 15) -> list[dict]:
    if window_minutes < 1:
        raise ValueError("window_minutes must be positive")
    parsed = []
    for event in events:
        timestamp = datetime.fromisoformat(event["time"])
        if timestamp.tzinfo is None:
            raise ValueError("event time requires a timezone")
        parsed.append((timestamp, event))
    parsed.sort(key=lambda pair: pair[0])
    parent = {event["id"]: event["id"] for _, event in parsed}

    def find(node: str) -> str:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: str, right: str) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    for index, (timestamp, event) in enumerate(parsed):
        for other_time, other in parsed[index + 1 :]:
            if other_time - timestamp > timedelta(minutes=window_minutes):
                break
            if event.get("actor") == other.get("actor"):
                union(event["id"], other["id"])
    groups: dict[str, list[dict]] = {}
    for _, event in parsed:
        groups.setdefault(find(event["id"]), []).append(event)
    incidents = []
    for members in groups.values():
        types = {event["type"] for event in members}
        if not ({"login_failed", "privilege_changed"} <= types or {"ai_request", "db_access"} <= types):
            continue
        evidence_ids = sorted(event["id"] for event in members)
        actors = {event["actor"] for event in members}
        incident_id = f"GRAPH-{evidence_ids[0]}"
        incidents.append({
            "incident_id": incident_id,
            "actor": sorted(actors)[0],
            "node_ids": evidence_ids,
            "edge_count": max(0, len(members) * (len(members) - 1) // 2),
            "signal_types": sorted(types),
            "sources": sorted({event.get("source", event.get("type", "unknown")) for event in members}),
            "status": "open",
        })
    return sorted(incidents, key=lambda incident: incident["incident_id"])
