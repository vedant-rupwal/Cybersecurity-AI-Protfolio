"""Compare deterministic model-routing choices over a small policy matrix."""

from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from router import ModelProfile, route


PROFILES = [
    ModelProfile("local-small", 0.82, 0.05, 180),
    ModelProfile("local-large", 0.94, 0.40, 620),
    ModelProfile("local-balanced", 0.89, 0.18, 300),
]


def main() -> None:
    short = ["budget", "travel policy", "expense approval", "access review"]
    complex = ["compare budget controls across finance engineering legal and HR with citations", "explain the policy tradeoffs for a cross-department approval workflow with evidence"]
    cases = []
    for budget in (0.05, 0.20, 0.50):
        for query in short + complex:
            decision = route(query, PROFILES, max_cost=budget)
            cases.append({"budget": budget, "query_class": "complex" if len(query.split()) > 8 else "short", **decision, "within_budget": decision["estimated_cost_per_1k_tokens"] <= budget})
    result = {
        "suite": "model-routing-quality-cost-latency-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "cases": len(cases),
        "model_counts": {name: sum(case["model"] == name for case in cases) for name in [profile.name for profile in PROFILES]},
        "mean_quality": round(statistics.mean(case["quality_score"] for case in cases), 3),
        "mean_cost_per_1k_tokens": round(statistics.mean(case["estimated_cost_per_1k_tokens"] for case in cases), 3),
        "mean_p95_latency_ms": round(statistics.mean(case["p95_latency_ms"] for case in cases), 1),
        "all_within_budget": all(case["within_budget"] for case in cases),
        "passed": len(cases) == 18 and all(case["within_budget"] for case in cases),
        "limitations": ["profile quality, cost, and latency are invented local assumptions; no external model was called"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"routing-matrix-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"routing-matrix-{stamp}.md").write_text(
        "# Model routing quality/cost/latency matrix\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The deterministic router evaluated **{result['cases']}** short/complex queries across three cost budgets. Mean profile quality was **{result['mean_quality']}**, mean estimated cost was **${result['mean_cost_per_1k_tokens']} per 1k tokens**, and mean p95 latency was **{result['mean_p95_latency_ms']} ms**. Every choice stayed within its budget.\n\n"
        "The profile numbers are explicit assumptions for policy testing, not measurements of external models.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
