"""Measure local protected-read latency with Keycloak introspection enabled."""

import json
import math
import statistics
import time

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from integration_oidc import status, token_for, wait_for_services  # noqa: E402


def main() -> None:
    wait_for_services()
    token = token_for("bob", "local-demo-bob-change-me")
    durations = []
    for _ in range(50):
        started = time.perf_counter()
        response_status = status("/resources/HR-002", token)
        durations.append((time.perf_counter() - started) * 1000)
        if response_status != 200:
            raise AssertionError(f"Protected read failed during benchmark: {response_status}")
    ordered = sorted(durations)
    print(json.dumps({
        "requests": len(ordered),
        "status": 200,
        "p50_ms": round(statistics.median(ordered), 2),
        "p95_ms": round(ordered[math.ceil(0.95 * len(ordered)) - 1], 2),
        "max_ms": round(ordered[-1], 2),
        "scope": "localhost WSL2 API + PostgreSQL + Keycloak introspection; single user; sequential requests",
    }, indent=2))


if __name__ == "__main__":
    main()
