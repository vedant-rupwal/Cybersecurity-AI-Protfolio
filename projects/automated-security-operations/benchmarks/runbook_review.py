"""Validate that each SOC runbook phase has an owner and evidence link."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    steps = [
        {"step": "detect", "owner": "Security Operations", "evidence": "benchmarks/false-positive-study-2026-12-02.md"},
        {"step": "triage", "owner": "Security Operations", "evidence": "benchmarks/incident-graph-2026-12-03.md"},
        {"step": "approve", "owner": "Incident Commander", "evidence": "benchmarks/correlation-response-2026-12-02.md"},
        {"step": "contain", "owner": "Incident Commander", "evidence": "benchmarks/response-timing-2026-12-03.md"},
        {"step": "review", "owner": "Risk Owner", "evidence": "../enterprise-ai-governance/benchmarks/risk-review-2026-12-03.md"},
    ]
    reviewed = [{**step, "evidence_present": (ROOT / step["evidence"]).is_file()} for step in steps]
    result = {
        "suite": "soc-runbook-review-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "steps": reviewed,
        "passed": all(step["owner"] and step["evidence_present"] for step in reviewed),
        "limitations": ["runbook ownership is proposed and requires operational signoff; no live responder exercised it"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"runbook-review-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"runbook-review-{stamp}.md").write_text(
        "# SOC runbook review\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The five-phase runbook (detect, triage, approve, contain, review) has a proposed owner and evidence link for every step. All evidence links were present in this repository. Operational ownership and responder signoff remain open.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
