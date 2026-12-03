# Enterprise AI governance and quantitative risk

**Stage:** Reproducible illustrative risk model. No organization-specific loss data, compliance audit, or validated control effectiveness is present.

The model estimates annual loss with a transparent set of synthetic assumptions. It reports a Monte Carlo distribution and compares a small set of security-control options against a budget. The results support discussion of uncertainty; they are not forecasts for any real organization.

## Run

```powershell
python src/risk_model.py
python src/economics.py
python -m unittest discover -s tests -v
```

## Assumptions and next evidence

The example assumes a 10% annual significant-incident probability, a triangular incident loss from $100,000 to $900,000 with a $350,000 mode, and independent relative probability reductions for candidate controls. These values are invented. Actual use requires calibrated incident data, control-cost quotes, dependency analysis, confidence intervals, sensitivity analysis, and a documented risk owner. Compliance mapping will use cited framework versions and evidence records rather than inferred compliance claims.

`src/sensitivity.py` evaluates the control choice across a reproducible 2×2 probability/loss grid. The local check confirms that expected loss responds monotonically to higher assumptions and that repeated runs are identical. See [the sensitivity report](benchmarks/sensitivity-2026-12-02.md).

`src/compliance.py` checks a versioned evidence crosswalk without asserting certification. See [the monitoring report](benchmarks/compliance-monitoring-2026-12-02.md), [the executive brief](benchmarks/executive-review.md), and [the pilot protocol](benchmarks/pilot-protocol.md).

`benchmarks/risk-register.json` records named owners, explicit assumptions, treatment decisions, review dates, and evidence links. Run `python benchmarks/risk_review.py` to validate the register and generate the timestamped review report. The owners and scores are portfolio assumptions pending human signoff. The [applicability review worksheet](benchmarks/applicability-review-worksheet.md) records the required human decisions without asserting applicability or certification.

The [final reviewer assessment](benchmarks/review-assessment-2026-12-03.md) records provisional applicability decisions and withholds production approval. Its [remediation tracker](benchmarks/review-remediation-tracker-2026-12-03.md) remains open until each item has reproducible evidence and an authorized reviewer decision.

Run `python benchmarks/quantitative_review.py` for seeded loss-distribution sensitivity and `python benchmarks/budget_optimization.py` for constrained control portfolios. These are transparent illustrative scenarios, not calibrated forecasts or approved budgets.

Run `python benchmarks/compliance_review.py` and `python benchmarks/executive_review_check.py` to validate the owned crosswalk and decision-brief readiness. They produce evidence inventories, not certifications or approvals.

Run `python benchmarks/final_evidence.py` to check the publication and consented-pilot gates. A missing applicability sign-off, consent record, production authorization, or production outcomes intentionally keeps `pilot_ready` false.

`src/economics.py` calculates six separate illustrative business cases from the pasted plan. The productivity cases value recovered time, not guaranteed cash savings. The AI security case uses hypothetical incident probabilities. The governance case uses invented control costs and efficacy. These cases overlap and **must not be summed** into a platform-wide benefit.
