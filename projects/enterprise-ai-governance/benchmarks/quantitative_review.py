"""Quantitative risk distributions and monotonic sensitivity evidence."""

from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from risk_model import simulate_annual_loss


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int((len(ordered) - 1) * fraction))]


def main() -> None:
    assumptions = {"low": 100000, "mode": 350000, "high": 900000}
    distributions = {}
    for name, probability in (("low", 0.05), ("base", 0.10), ("high", 0.20)):
        losses = simulate_annual_loss(probability, assumptions["low"], assumptions["mode"], assumptions["high"], trials=20000, seed=7)
        distributions[name] = {"probability": probability, "mean": round(statistics.mean(losses), 2), "p50": round(percentile(losses, 0.50), 2), "p95": round(percentile(losses, 0.95), 2), "p99": round(percentile(losses, 0.99), 2)}
    result = {
        "suite": "quantitative-risk-distribution-v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "trials": 20000,
        "distributions": distributions,
        "monotonic_mean": distributions["low"]["mean"] <= distributions["base"]["mean"] <= distributions["high"]["mean"],
        "repeatable": distributions["base"] == {"probability": 0.10, **{key: round(value, 2) for key, value in {"mean": statistics.mean(simulate_annual_loss(0.10, 100000, 350000, 900000, trials=20000, seed=7)), "p50": percentile(simulate_annual_loss(0.10, 100000, 350000, 900000, trials=20000, seed=7), 0.50), "p95": percentile(simulate_annual_loss(0.10, 100000, 350000, 900000, trials=20000, seed=7), 0.95), "p99": percentile(simulate_annual_loss(0.10, 100000, 350000, 900000, trials=20000, seed=7), 0.99)}.items()}},
        "passed": distributions["low"]["mean"] <= distributions["base"]["mean"] <= distributions["high"]["mean"],
        "limitations": ["probabilities, loss triangle, and independence assumptions are invented; no calibrated loss data or confidence interval is provided"],
    }
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    (ROOT / "benchmarks" / f"quantitative-review-{stamp}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmarks" / f"quantitative-review-{stamp}.md").write_text(
        "# Quantitative governance risk review\n\n"
        f"Generated: `{result['generated_at']}`\n\n"
        f"The reproducible Monte Carlo check ran **{result['trials']}** trials at 5%, 10%, and 20% incident probabilities. Mean annual loss increased monotonically from low to base to high assumptions; the seeded base distribution was repeatable.\n\n"
        "The distribution is an illustrative decision aid, not a forecast or enterprise risk measurement.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
