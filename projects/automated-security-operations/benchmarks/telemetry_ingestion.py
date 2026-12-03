"""Synthetic four-source telemetry ingestion and correlation evidence."""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from correlate import correlate
from telemetry import TelemetryIngestor


def main() -> None:
    start = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
    events = [
        {"id": "id-1", "time": start.isoformat(), "actor": "alice", "source": "identity", "type": "login_failed", "payload": {"provider": "oidc"}},
        {"id": "id-2", "time": (start + timedelta(minutes=2)).isoformat(), "actor": "alice", "source": "identity", "type": "privilege_changed", "payload": {"role": "admin"}},
        {"id": "api-1", "time": (start + timedelta(minutes=3)).isoformat(), "actor": "alice", "source": "api", "type": "api_request", "payload": {"route": "/admin/export", "status": 403}},
        {"id": "model-1", "time": (start + timedelta(minutes=4)).isoformat(), "actor": "alice", "source": "model", "type": "ai_request", "payload": {"policy": "blocked"}},
        {"id": "db-1", "time": (start + timedelta(minutes=5)).isoformat(), "actor": "alice", "source": "database", "type": "db_access", "payload": {"table": "secrets", "result": "denied"}},
        {"id": "id-3", "time": (start + timedelta(minutes=1)).isoformat(), "actor": "bob", "source": "identity", "type": "login_success", "payload": {}},
        {"id": "bad-1", "time": "2026-01-01T10:06:00", "actor": "alice", "source": "api", "type": "api_request"},
    ]
    events.append(dict(events[0]))  # replay must not create a second signal
    collector = TelemetryIngestor()
    started = time.perf_counter()
    counts = collector.ingest_many(events)
    elapsed_ms = (time.perf_counter() - started) * 1000
    incidents = correlate(collector.correlation_events())
    result = {
        "suite": "four-source-telemetry-ingestion-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "sources": sorted({event["source"] for event in collector.events}),
        "input_events": len(events),
        **counts,
        "duplicate_replay_rejected": any(item.get("reason") == "duplicate event id" for item in collector.rejections),
        "incidents": incidents,
        "ingest_elapsed_ms": round(elapsed_ms, 3),
        "passed": counts["accepted"] == 6 and counts["rejected"] == 2 and len(incidents) == 1,
        "limitations": ["synthetic offline events; no live SIEM, queue, or clock-skew measurement"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    json_path = ROOT / "benchmarks" / f"telemetry-ingestion-{stamp}.json"
    md_path = ROOT / "benchmarks" / f"telemetry-ingestion-{stamp}.md"
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(
        "# Four-source telemetry ingestion\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The append-only collector accepted **{result['accepted']}** of **{result['input_events']}** input rows and rejected **{result['rejected']}** rows (one malformed timestamp and one replayed ID). It normalized identity, API, database, and model events before correlation.\n\n"
        f"Correlation produced **{len(incidents)}** actor-scoped incidents. Ingestion took **{result['ingest_elapsed_ms']} ms** in this local run. This is offline synthetic evidence; it does not claim SIEM availability or production throughput.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
