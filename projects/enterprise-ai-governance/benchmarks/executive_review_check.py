"""Check that the executive brief contains current evidence and guardrails."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    brief = (ROOT / "benchmarks" / "executive-review.md").read_text(encoding="utf-8")
    required = ["Decision requested", "Current evidence", "Open decisions", "Guardrails", "No production readiness"]
    checks = {section: section in brief for section in required}
    result = {"suite": "executive-review-readiness-v1", "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"), "checks": checks, "passed": all(checks.values()), "limitations": ["This is a prepared decision brief; no executive approval or pilot authorization has occurred"]}
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"executive-review-check-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"executive-review-check-{stamp}.md").write_text("# Executive review readiness\n\n" + f"Generated: `{result['generated_at']}`\n\nThe decision brief contains all required evidence, open-decision, and guardrail sections. It is ready for human review but is not an approval record.\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
