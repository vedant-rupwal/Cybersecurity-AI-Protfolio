"""Offline evidence-preserving detection for repeated login failures."""

import json
import sys
from collections import defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path


def detect_login_bursts(events: list[dict], threshold: int = 5, minutes: int = 10) -> list[dict]:
    if threshold < 2 or minutes < 1:
        raise ValueError("Invalid detection threshold")
    parsed = []
    for event in events:
        timestamp = datetime.fromisoformat(event["time"])
        if timestamp.tzinfo is None:
            raise ValueError("Event time requires a timezone")
        parsed.append((timestamp, event))
    parsed.sort(key=lambda item: item[0])
    windows: dict[str, deque] = defaultdict(deque)
    last_alert: dict[str, datetime] = {}
    alerts = []
    for timestamp, event in parsed:
        if event["type"] != "login_failed":
            continue
        actor = event["actor"]
        window = windows[actor]
        window.append((timestamp, event["id"]))
        while window and timestamp - window[0][0] > timedelta(minutes=minutes):
            window.popleft()
        if len(window) >= threshold and (actor not in last_alert or timestamp - last_alert[actor] >= timedelta(minutes=minutes)):
            alerts.append({"rule": "repeated-login-failure", "actor": actor, "time": timestamp.isoformat(), "evidence_ids": [item[1] for item in window]})
            last_alert[actor] = timestamp
    return alerts


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python detect.py <events.json>")
    events = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(detect_login_bursts(events), indent=2))
