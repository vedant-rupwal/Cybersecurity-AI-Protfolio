"""Run the representative multi-source incident graph benchmark."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from incident_graph import build_incident_graph
from telemetry import TelemetryIngestor


def main() -> None:
    start = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
    specs = [
        ("identity-1", "alice", "login_failed", "identity", 0),
        ("identity-2", "alice", "privilege_changed", "identity", 2),
        ("api-1", "alice", "api_request", "api", 3),
        ("model-1", "alice", "ai_request", "model", 4),
        ("db-1", "alice", "db_access", "database", 5),
        ("identity-3", "bob", "login_success", "identity", 1),
        ("db-2", "bob", "db_access", "database", 2),
    ]
    raw = [{"id": event_id, "actor": actor, "type": kind, "source": source, "time": (start + timedelta(minutes=offset)).isoformat(), "payload": {}} for event_id, actor, kind, source, offset in specs]
    collector = TelemetryIngestor()
    counts = collector.ingest_many(raw)
    incidents = build_incident_graph(collector.events)
    result = {
        "suite": "representative-incident-graph-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "ingestion": counts,
        "incident_count": len(incidents),
        "incidents": incidents,
        "passed": counts["accepted"] == 7 and len(incidents) == 1 and incidents[0]["edge_count"] == 10,
        "limitations": ["representative synthetic telemetry; no SIEM graph store, clock skew, or production rule volume"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"incident-graph-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"incident-graph-{stamp}.md").write_text(
        "# Representative SOC incident graph\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The graph accepted **{counts['accepted']}** normalized identity, API, model, and database events. It connected the same actor inside the 15-minute window into **{len(incidents)}** incident with evidence nodes and source labels.\n\n"
        "This is a local rule/graph check, not a deployed SIEM or incident-volume claim.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
