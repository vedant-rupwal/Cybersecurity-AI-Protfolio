"""Small synthetic scenario study for the repeated-login detector."""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from detect import detect_login_bursts


def events(actor: str, offsets: list[int]) -> list[dict]:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [
        {"id": f"{actor}-{index}", "time": (start + timedelta(minutes=offset)).isoformat(), "actor": actor, "type": "login_failed"}
        for index, offset in enumerate(offsets)
    ]


def main() -> None:
    cases = [
        ("rapid-burst", events("a", [0, 1, 2, 3, 4]), 1),
        ("distributed-failures", events("a", [0, 11, 22, 33, 44]), 0),
        ("mixed-actors", events("a", [0, 1, 2]) + events("b", [0, 1, 2]), 0),
        ("two-bursts", events("a", [0, 1, 2, 3, 4, 20, 21, 22, 23, 24]), 2),
    ]
    outcomes = []
    for name, data, expected_count in cases:
        observed = len(detect_login_bursts(data))
        outcomes.append({"scenario": name, "expected_alerts": expected_count, "observed_alerts": observed, "passed": observed == expected_count})
    print(json.dumps({"suite": "synthetic-login-scenarios-v1", "total": len(outcomes), "passed": sum(item["passed"] for item in outcomes), "outcomes": outcomes}, indent=2))


if __name__ == "__main__":
    main()
