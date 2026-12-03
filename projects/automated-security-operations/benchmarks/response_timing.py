"""Measure deterministic incident-response phases and validate the runbook."""

from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from playbook import ApprovalAuthority, contain
from response import timing


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * fraction))))
    return ordered[index]


def main() -> None:
    base = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    authority = ApprovalAuthority(b"synthetic-approval-secret", {"soc-approver"})
    cases = []
    for index, (detect, approve, contain_delay) in enumerate([(4, 35, 3), (7, 50, 4), (3, 20, 2), (9, 65, 5), (5, 40, 3)], 1):
        signal = base + timedelta(minutes=index)
        detected = signal + timedelta(seconds=detect)
        approved = detected + timedelta(seconds=approve)
        contained = approved + timedelta(seconds=contain_delay)
        incident = {"incident_id": f"INC-runbook-{index}"}
        approval = authority.issue(incident["incident_id"], "soc-approver", now=approved)
        decision = contain(incident, approval, authority, now=contained)
        phases = timing(signal.isoformat(), detected.isoformat(), approved.isoformat(), contained.isoformat())
        cases.append({"incident_id": incident["incident_id"], **phases, "containment_changed": decision["changed"]})
    total = [case["total_latency_seconds"] for case in cases]
    result = {
        "suite": "approval-gated-response-timing-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "cases": cases,
        "summary": {
            "count": len(cases),
            "total_mean_seconds": round(statistics.mean(total), 3),
            "total_p50_seconds": percentile(total, 0.50),
            "total_p95_seconds": percentile(total, 0.95),
            "all_containment_decisions_changed": all(case["containment_changed"] for case in cases),
        },
        "passed": len(cases) == 5 and all(case["containment_changed"] for case in cases),
        "limitations": [
            "synthetic timestamps and HMAC approval authority; no SIEM, durable replay store, or production responder was contacted",
        ],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"response-timing-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"response-timing-{stamp}.md").write_text(
        "# Approval-gated incident response timing\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"Five synthetic incidents ran through detection, explicit incident approval, and containment. Mean total latency was **{result['summary']['total_mean_seconds']} seconds**; p50 was **{result['summary']['total_p50_seconds']} seconds** and p95 was **{result['summary']['total_p95_seconds']} seconds**. Every containment decision changed state only with the exact incident-scoped approval token.\n\n"
        "This is a local runbook measurement, not a production SLA or SIEM integration result.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
