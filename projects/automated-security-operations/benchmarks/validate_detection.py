"""Controlled synthetic false-positive and detection study."""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from detect import detect_login_bursts


def make_events(actor: str, offsets: list[int]) -> list[dict]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [{"id": f"{actor}-{i}", "actor": actor, "type": "login_failed", "time": (start + timedelta(minutes=offset)).isoformat()} for i, offset in enumerate(offsets)]


def main() -> None:
    cases = []
    for index in range(10):
        cases.append({"id": f"benign-{index}", "malicious": False, "events": make_events(f"benign-{index}", [0, 11, 22, 33])})
    for index in range(10):
        cases.append({"id": f"attack-{index}", "malicious": True, "events": make_events(f"attack-{index}", [0, 1, 2, 3, 4])})
    outcomes = []
    for case in cases:
        alerted = bool(detect_login_bursts(case["events"]))
        outcomes.append({"id": case["id"], "malicious": case["malicious"], "alerted": alerted})
    tp = sum(item["malicious"] and item["alerted"] for item in outcomes)
    fp = sum(not item["malicious"] and item["alerted"] for item in outcomes)
    fn = sum(item["malicious"] and not item["alerted"] for item in outcomes)
    tn = sum(not item["malicious"] and not item["alerted"] for item in outcomes)
    print(json.dumps({"suite": "controlled-login-detector-v1", "total": len(outcomes), "true_positive": tp, "false_positive": fp, "false_negative": fn, "true_negative": tn, "recall": tp / (tp + fn), "false_positive_rate": fp / (fp + tn), "outcomes": outcomes}, indent=2))


if __name__ == "__main__":
    main()
