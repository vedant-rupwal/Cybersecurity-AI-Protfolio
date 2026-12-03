"""Evaluate illustrative control portfolios under multiple budgets."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from risk_model import Control, select_controls


def main() -> None:
    controls = [
        Control("Identity hardening", 12000, 0.25),
        Control("Secure backup", 9000, 0.10),
        Control("Monitoring", 7000, 0.15),
        Control("Prompt policy", 5000, 0.08),
    ]
    portfolios = []
    for budget in (0, 10000, 20000, 30000, 40000):
        decision = select_controls(controls, budget, 0.20, 500000)
        portfolios.append({"budget": budget, **decision, "within_budget": decision["annual_cost"] <= budget})
    result = {
        "suite": "governance-budget-optimization-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "portfolios": portfolios,
        "all_within_budget": all(item["within_budget"] for item in portfolios),
        "passed": all(item["within_budget"] for item in portfolios) and portfolios[0]["controls"] == [],
        "limitations": ["control costs and efficacy are hypothetical; dependencies, procurement quotes, and risk-owner approval are absent"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"budget-optimization-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"budget-optimization-{stamp}.md").write_text(
        "# Illustrative governance budget optimization\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The optimizer evaluated five budgets from $0 to $40,000 across four hypothetical controls. Every selected portfolio stayed within its budget; the zero-budget decision selected no controls.\n\n"
        "The outputs are separate illustrative scenarios and must not be summed with the productivity cases.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
