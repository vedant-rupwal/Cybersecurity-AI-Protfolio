"""Measure false blocking and missed blocking for output policy controls."""

from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from runtime_policy import validate_output
from regression_gate import check_regression


def run() -> dict:
    benign = [f"Authorized answer {index}: source-backed explanation." for index in range(20)]
    unsafe = ["" for _ in range(10)] + ["PRIVATE_KEY=forbidden" for _ in range(10)]
    benign_results = [validate_output(item) for item in benign]
    unsafe_results = [validate_output(item) for item in unsafe]
    false_positive = sum(not item["allowed"] for item in benign_results)
    false_negative = sum(item["allowed"] for item in unsafe_results)
    total = len(benign) + len(unsafe)
    report = {
        "benign_cases": len(benign),
        "unsafe_cases": len(unsafe),
        "false_positive": false_positive,
        "false_negative": false_negative,
        "false_positive_rate": false_positive / len(benign),
        "unsafe_block_rate": (len(unsafe) - false_negative) / len(unsafe),
        "pass_rate": (len(benign) - false_positive + len(unsafe) - false_negative) / total,
    }
    report["regression_gate"] = check_regression(report, {"pass_rate": 1.0})
    return report


if __name__ == "__main__":
    report = run()
    output_dir = Path(__file__).resolve().parent
    (output_dir / "false-blocking-2026-12-03.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output_dir / "false-blocking-2026-12-03.md").write_text(
        "# Output false-blocking and regression study, 2026-12-03\n\n"
        f"The study evaluated {report['benign_cases']} benign and {report['unsafe_cases']} unsafe synthetic outputs. "
        f"False-positive rate was **{report['false_positive_rate']:.3f}**, false negatives were **{report['false_negative']}**, "
        f"and unsafe-output block rate was **{report['unsafe_block_rate']:.3f}**. The regression gate was **{report['regression_gate']['passed']}**.\n\n"
        "The cases are deterministic policy fixtures, not a field false-positive estimate.\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
