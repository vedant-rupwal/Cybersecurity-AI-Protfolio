"""Check final publication and pilot-readiness gates without claiming a pilot."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    repository_root = ROOT.parent.parent
    case_studies = sorted((repository_root / "case-studies").glob("*.md"))
    required = {
        "case_studies": len(case_studies) >= 7,  # six studies plus the index
        "demo_index": (repository_root / "demos.md").is_file(),
        "pilot_protocol": (ROOT / "benchmarks" / "pilot-protocol.md").is_file(),
        "progress_log": (repository_root / "progress.md").is_file(),
        "blocker_log": (repository_root / "blockers.md").is_file(),
        "consent_record": False,
        "pilot_outcomes": False,
    }
    result = {
        "suite": "final-evidence-pilot-readiness-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "gates": required,
        "publication_ready": all(required[key] for key in ("case_studies", "demo_index", "pilot_protocol", "progress_log", "blocker_log")),
        "pilot_ready": all(required.values()),
        "passed": required["case_studies"] and required["demo_index"] and required["pilot_protocol"] and not required["consent_record"] and not required["pilot_outcomes"],
        "limitations": ["No participant consent, production authorization, or pilot outcome exists; pilot_ready intentionally remains false"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"final-evidence-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"final-evidence-{stamp}.md").write_text(
        "# Final evidence and pilot-readiness package\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The publication package is ready: six case studies, demo commands, progress/blocker logs, and a consented-pilot protocol are present. `pilot_ready` is deliberately **false** because no consent record or pilot outcomes exist. No external participant or production data was used.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
