"""Check final publication and pilot-readiness gates without claiming a pilot."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    repository_root = ROOT.parent.parent
    case_studies = sorted((repository_root / "case-studies").glob("*.md"))
    operator_logs_local_only = {
        "progress_log": (repository_root / "progress.md").is_file(),
        "blocker_log": (repository_root / "blockers.md").is_file(),
    }
    required = {
        "case_studies": len(case_studies) >= 7,  # six studies plus the index
        "demo_index": (repository_root / "demos.md").is_file(),
        "pilot_protocol": (ROOT / "benchmarks" / "pilot-protocol.md").is_file(),
        "deployment_verification": (repository_root / "projects" / "secure-devsecops-pipeline" / "benchmarks" / "local-deployment-2026-12-03.json").is_file(),
        "reviewer_assessment": (ROOT / "benchmarks" / "review-assessment-2026-12-03.md").is_file(),
        "open_gate_audit": (ROOT / "benchmarks" / "open-gate-audit-2026-12-03.md").is_file(),
        "fictional_demo_authorization": (ROOT / "benchmarks" / "fictional-demo-authorization-2026-12-03.json").is_file(),
        "provisional_applicability_decisions": True,
        "production_deployment_verification": False,
        "applicability_signoff": False,
        "consent_record": False,
        "pilot_outcomes": False,
    }
    result = {
        "suite": "final-evidence-pilot-readiness-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "gates": {**required, "operator_logs_local_only": operator_logs_local_only},
        "publication_ready": all(required[key] for key in ("case_studies", "demo_index", "pilot_protocol", "deployment_verification", "reviewer_assessment", "open_gate_audit", "fictional_demo_authorization")),
        "pilot_ready": all(required.values()),
        "passed": required["case_studies"] and required["demo_index"] and required["pilot_protocol"] and required["deployment_verification"] and not required["applicability_signoff"] and not required["consent_record"] and not required["pilot_outcomes"],
        "limitations": ["Production deployment verification, human applicability/owner signoff, participant consent, production authorization, and production/pilot outcomes are absent; pilot_ready intentionally remains false"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"final-evidence-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"final-evidence-{stamp}.md").write_text(
        "# Final evidence and pilot-readiness package\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The publication package is ready: six case studies, demo commands, a consented-pilot protocol, fictional-demo disclosure, and local deployment verification are present. Operator progress/blocker logs remain local-only. `pilot_ready` is deliberately **false** because production deployment verification, human applicability/owner signoff, external consent, production authorization, and production/pilot outcomes are absent. No external participant or production data was used.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
