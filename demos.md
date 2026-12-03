# Portfolio demo index

All demos are safe, local, and synthetic. Run them from the repository root in PowerShell. They produce evidence files rather than contacting real users or systems.

| Demo | Command | Evidence |
| --- | --- | --- |
| SOC telemetry and response | `python projects/automated-security-operations/benchmarks/telemetry_ingestion.py` and `python projects/automated-security-operations/benchmarks/response_timing.py` | `projects/automated-security-operations/benchmarks/telemetry-ingestion-2026-12-03.md`, `response-timing-2026-12-03.md` |
| Governance risk review | `python projects/enterprise-ai-governance/benchmarks/risk_review.py` | `projects/enterprise-ai-governance/benchmarks/risk-review-2026-12-03.md` |
| AI adversarial suite | `python projects/llm-security-evaluation/benchmarks/run_adversarial_suite.py` | `projects/llm-security-evaluation/benchmarks/adversarial-suite-2026-12-03.md` |
| Privacy answer evaluation | `python projects/privacy-first-enterprise-ai/benchmarks/evaluate_answers.py` | `projects/privacy-first-enterprise-ai/benchmarks/answer-evaluation-2026-12-03.md` |
| Full local test set | `Get-ChildItem projects -Directory | ForEach-Object { Push-Location $_.FullName; python -m pytest -q; Pop-Location }` | `progress.md` and project benchmark reports |

The hosted CI demonstration is the [GitHub Actions workflow](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions), which enforces tests, security scans, image policy, SBOM, attestations, tamper rejection, and an in-container health check.
