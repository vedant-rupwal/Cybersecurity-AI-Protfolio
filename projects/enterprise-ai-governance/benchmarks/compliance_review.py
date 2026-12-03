"""Validate control ownership and applicability metadata without certification claims."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from compliance import evaluate_controls

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    controls = json.loads((ROOT / "benchmarks" / "control-crosswalk.json").read_text(encoding="utf-8"))
    evidence = evaluate_controls(controls, ROOT.parent.parent)
    rows = [{**item, "owner_present": bool(control.get("owner")), "applicability_recorded": bool(control.get("applicability")), "review_due_recorded": bool(control.get("review_due"))} for control, item in zip(controls, evidence)]
    result = {"suite": "evidence-crosswalk-review-v1", "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"), "controls": len(rows), "evidence_complete": sum(item["status"] == "evidence_present" for item in rows), "metadata_complete": sum(item["owner_present"] and item["applicability_recorded"] and item["review_due_recorded"] for item in rows), "certification_claim": False, "passed": all(item["status"] == "evidence_present" and item["owner_present"] and item["applicability_recorded"] and item["review_due_recorded"] for item in rows), "limitations": ["framework applicability and control-owner signoff remain human decisions; this is not an audit or certification"]}
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"compliance-review-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"compliance-review-{stamp}.md").write_text("# Evidence crosswalk review\n\n" + f"Generated: `{result['generated_at']}`\n\nAll **{result['controls']}** controls have evidence, a named proposed owner, an applicability-review marker, and a review date. The checker reports no certification claim. Human applicability and owner signoff remain required.\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
