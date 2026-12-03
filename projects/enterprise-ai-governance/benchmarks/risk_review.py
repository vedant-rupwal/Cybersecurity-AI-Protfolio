"""Run the evidence-aware governance risk-register review."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from risk_register import evaluate_risk_register


def main() -> None:
    register_path = ROOT / "benchmarks" / "risk-register.json"
    records = json.loads(register_path.read_text(encoding="utf-8"))
    reviewed = evaluate_risk_register(records, ROOT.parent.parent)
    result = {
        "suite": "governance-risk-register-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "risk_count": len(reviewed),
        "owners_present": all(item["owner"] for item in reviewed),
        "evidence_ready": sum(item["status"] == "ready_for_review" for item in reviewed),
        "evidence_gaps": sum(item["status"] == "evidence_gap" for item in reviewed),
        "risks": reviewed,
        "passed": len(reviewed) == 5 and all(item["status"] == "ready_for_review" for item in reviewed),
        "limitations": ["owners and scores are portfolio assumptions; no human risk-owner signoff or calibrated loss data is present"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"risk-review-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"risk-review-{stamp}.md").write_text(
        "# Evidence-aware governance risk review\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The register contains **{result['risk_count']}** risks with named owners, explicit inherent scores, treatment decisions, review dates, and evidence links. **{result['evidence_ready']}** risks are ready for human review and **{result['evidence_gaps']}** have evidence gaps.\n\n"
        "The register is a governance artifact, not a calibrated enterprise risk assessment. Owners, applicability, loss data, and approval records still require human signoff.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
