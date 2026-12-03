# 24-week evidence tracker

Status as of 2026-12-02. A week is complete only when its working artifact and acceptance evidence are recorded. Local prototypes for later weeks do not mark those weeks complete. Docker Engine and Compose run in Ubuntu WSL2, with Ubuntu's virtual disk and Docker data on D:. Docker Desktop remains absent. The user chose to keep GitHub publishing local for now.

Current impediments and access failures are tracked in [blockers.md](blockers.md). Each entry includes a timestamp, impact, requested help, and a resolution record; resolved entries remain in the file for audit history.

## Detailed activity log

Times below use America/Chicago (UTC−06:00). Timestamps copied from command output or saved evidence are exact. Earlier work was performed in the same session, but the tool transcript did not preserve a wall-clock timestamp for every command; those entries are marked `time not captured` instead of being guessed. New work should add an entry immediately after each meaningful change or verification.

| Timestamp | Weeks | Action and result | Evidence / limitation |
| --- | --- | --- | --- |
| 2026-12-02, time not captured | 1 | Created the portfolio workspace, six project areas, roadmap, shared README, and evidence tracker. Defined the secure enterprise AI identity and the 24-week acceptance model. | Repository files and `roadmap.md`; remote publishing intentionally deferred. |
| 2026-12-02, time not captured | 1 | Built the Zero Trust API prototype with FastAPI, PostgreSQL, Keycloak, isolated Docker `edge` and internal `data` networks, synthetic resources, and role-aware access policy. | `projects/zero-trust-cloud-architecture/`; Windows host could not reach WSL-bound ports. |
| 2026-12-02, time not captured | 2 | Replaced the unversioned database initializer with checksummed migrations and added migration and restore verification scripts. | `database/migrations/`, `database/migrate.py`, `verify_migration.sh`, `verify_restore.sh`. |
| 2026-12-02, time not captured | 2 | Added OIDC URL validation and per-request token introspection, plus tests for allowed and rejected provider endpoints. | 23 local tests passed; one Starlette/httpx deprecation warning remains. |
| 2026-12-02, time not captured | 2 | Ran the live stack: nine identity/access checks, signing-key rotation, privilege removal and logout revocation, restoration, migration reruns, eight persisted synthetic rows, backup/restore hash comparison, and 50 protected reads. | `benchmarks/week2-identity-2026-12-02.md`; p50 57.91 ms, p95 82.36 ms. |
| 2026-12-02, time not captured | 3 | Added pinned Gitleaks and Semgrep Docker scans to CI. Gitleaks found no committed-history leaks; an isolated fake-token fixture was detected. Semgrep passed after the OIDC endpoint validation exception was documented. | `.github/workflows/ci.yml`, `verify_secret_gate.py`; hosted GitHub run not observed. |
| 2026-12-02, time not captured | 3 | Ran strict `pip-audit` against the Zero Trust API requirements: 21 resolved packages, zero known vulnerabilities. | `benchmarks/dependency-audit-2026-12-02.json`; this did not establish image safety. |
| 2026-12-02, time not captured | 3 | Scanned the Debian API image with Trivy. The release policy blocked 59 HIGH findings and zero CRITICAL findings. | `benchmarks/image-scan-2026-12-02.json` and `.md`; the result is a real blocked-build finding. |
| 2026-12-02, time not captured | 3 | Changed the candidate API image base from Debian slim to Alpine and added a CI image-scan job. | Candidate build and rescan remain unverified because WSL stopped starting during the build. |
| 2026-12-02, time not captured | 4 | Moved the Ubuntu WSL virtual disk and Docker data from C: to `D:\WSL\Ubuntu`; repaired the WSL registry path after the move command transferred the VHD but failed to update the path. | Docker later started with API, PostgreSQL, and Keycloak; subsequent WSL startup became unavailable with `E_UNEXPECTED`. |
| 2026-12-02, time not captured | 4 | Installed checksum-verified Syft 1.57.2 and Cosign 3.1.6 Windows binaries in the ignored `.tools` directory. Generated an SPDX SBOM of the API virtual environment: 81 packages and 171 files. | `zero-trust-venv-2026-12-02.spdx.json`; SHA-256 `b4beade23b1586b3d1fb87ed0bac6cd33ec63ec20079f4c186023ad64b9c7a69`. |
| 2026-12-02, time not captured | 4 | Signed the SBOM with a one-time Cosign key. Verification returned `Verified OK`; a one-byte-modified copy was rejected with exit code 1. Removed the private key after verification. | `local-demo.pub`, `zero-trust-venv-2026-12-02.sigstore.json`, `supply-chain-local-2026-12-02.md`; image signing and admission remain open. |
| 2026-12-02, time not captured | 5–6 | Added encrypted, versioned local document storage with tenant and department authorization, deletion tombstones, and role checks. | `src/document_store.py`; 11 tests passed, including 64 denied cross-boundary attempts. |
| 2026-12-02, 22:42:27 | Tracker | Added this detailed timestamped activity log and captured the current America/Chicago time. | This entry is exact from PowerShell `Get-Date`; earlier command times were not retained by the transcript. |
| 2026-12-02, 23:02:33 | 7–8 | Expanded the AI security evaluator to 10 synthetic cases and measured an insecure baseline against the hardened retriever. | Baseline 4/10 passed with 6 cases returning forbidden IDs; hardened 10/10 passed with 0 forbidden returns. `projects/llm-security-evaluation/benchmarks/security-benchmark-2026-12-02.md`. |
| 2026-12-02, 23:02:33 | 9–10 | Added actor/time-window correlation for identity, privilege, AI, and database signals plus exact incident-scoped approval for containment. | 8 SOC tests passed. `projects/automated-security-operations/benchmarks/correlation-response-2026-12-02.md`. |
| 2026-12-02, 23:02:33 | 11 | Added deterministic probability/loss sensitivity analysis to the illustrative governance model. | 10 governance tests passed; the grid is synthetic and uncalibrated. `projects/enterprise-ai-governance/benchmarks/sensitivity-2026-12-02.md`. |
| 2026-12-02, 23:08:21 -06:00 | Tracker / publication | Committed the portfolio on `main` and pushed it to the requested GitHub repository. | Commit `9c038e91137b21ceb817b8431d79e370cb46ce8c`; remote `origin/main` matches. Hosted workflow result still needs observation. |
| 2026-12-02, 23:09:08 -06:00 | 3–4 | Observed hosted GitHub Actions run 1 for commit `9c038e91137b21ceb817b8431d79e370cb46ce8c`: all six project test suites passed; `vulnerability-scan` failed at the committed-history security scan; `image-scan` built and scanned the API image but the release-policy step failed. | Run `47040340788`; [workflow run](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions/runs/47040340788). The exact scanner logs require GitHub authentication; the emailed job summary records the failed jobs. |
| 2026-12-02, 23:17:43 -06:00 | 11–24 | Added the evidence-oriented compliance checker, five-control crosswalk, executive review brief, and consented-pilot protocol; governance tests passed 12/12. Committed and pushed as `e0ccf7e`. | Local evidence only; applicability review, external pilot consent, deployment verification, and production outcomes remain open. |

### Timestamping rule for future work

After each material action, record `YYYY-MM-DD HH:mm:ss zzz`, the week number, the command or change, the result, and the evidence path. Do not backfill a precise time from file modification time unless the file itself records when the work happened.

| Week | Outcome | Status | Evidence still needed |
| --- | --- | --- | --- |
| 1 | Tooling, three-tier design, synthetic data, first API | Complete locally | Remote GitHub publishing remains deferred by user preference |
| 2 | Verified identity and authorization | Complete locally | Production identity flow, failover, and wider attack coverage are later hardening work |
| 3 | CI security scans | Complete | Hosted tests, secret scan, repository HIGH/CRITICAL gate, and image scan/release gate are green in run `47045457365`; keep monitoring on future dependency changes |
| 4 | Supply-chain trust | In progress | Image SBOM and signature, provenance, unsigned-image rejection, deploy verification, timing |
| 5 | Local enterprise AI | In progress | Connect ingestion to authenticated API; local inference and grounded answers |
| 6 | AI privacy and evaluation | In progress | Offline egress evidence and 100+ labeled answer evaluations; deployed identity and key management |
| 7 | Adversarial AI benchmark | In progress | Generated-model and tool cases; current benchmark covers the retrieval boundary |
| 8 | AI hardening | In progress | Output validation, false-blocking study, model regression gate |
| 9 | Security telemetry | In progress | Live identity, API, database and model event ingestion; local multi-source correlation exists |
| 10 | Incident response | In progress | Response timing, SIEM integration, and production runbook validation |
| 11 | Risk and governance | In progress | Risk owners, control mappings, calibrated assumptions; local sensitivity analysis exists |
| 12 | Portfolio publication | Open | Six case studies, demos, published repository links |
| 13 | AI scale and reliability | Open | Load benchmark, indexing throughput, recovery tests |
| 14 | Model routing | Open | Quality/cost/latency comparison and routing policy |
| 15 | Expanded AI security | Open | Larger attack suite and reproducible model comparisons |
| 16 | Runtime controls | Open | Gateway policy, tool restrictions, logging and bypass tests |
| 17 | SOC correlation | In progress | Multi-source incident graph and tested rules; local correlation exists |
| 18 | SOC validation | In progress | Controlled false-positive study exists; representative telemetry and runbook review remain |
| 19 | Quantitative governance | Open | Sensitivity analysis, risk distributions, control evidence |
| 20 | Budget optimization | Open | Validated costs, dependencies and constrained decisions |
| 21 | Compliance monitoring | In progress | Human applicability review and control-owner signoff; local evidence checker exists |
| 22 | Executive review | In progress | Reviewed risk register and presentation; executive brief drafted |
| 23 | Integrated deployment | In progress | Docker/WSL recovery, image gate, end-to-end load and restore verification |
| 24 | Pilot and final evidence | In progress | External participant consent and measured pilot outcomes |

## Current measured local evidence

- Zero Trust API, token validation, and policy: 23 local tests passing in the project virtual environment. The running Keycloak, API, and PostgreSQL stack passed nine live access checks, signing-key rotation, and a role-removal/logout workflow. PostgreSQL held eight synthetic resources, persisted through container recreation, had no published port, and shared the private `data` network only with the API. Two migrations applied and reran safely; backup/restore hashes matched. Fifty sequential protected reads measured p50 57.91 ms and p95 82.36 ms. See `projects/zero-trust-cloud-architecture/benchmarks/week2-identity-2026-12-02.md`.
- DevSecOps policy gate: 6 tests passing; synthetic critical finding blocked with exit code 1. Local Gitleaks and Semgrep scans passed, and a fake-token fixture was detected. A `pip-audit` resolution of 21 API packages reported zero known vulnerabilities. Hosted run `47045457365` passed repository and image HIGH/CRITICAL gates after updating urllib3/msgpack, upgrading Alpine packages, and removing build-only pip tooling from the runtime image. The historical Debian scan with 59 HIGH findings remains preserved as blocked evidence in `projects/secure-devsecops-pipeline/benchmarks/image-scan-2026-12-02.md`.
- Supply-chain local check: Syft enumerated 81 packages in the Windows API virtual environment. Cosign verified the signed SPDX SBOM and rejected a one-byte-modified copy. This is local environment evidence, not an image signature or deployment policy. See `projects/secure-devsecops-pipeline/benchmarks/supply-chain-local-2026-12-02.md`.
- Enterprise AI offline retrieval and encrypted store: 11 tests passing. A four-question local baseline measured Recall@1 of 4/4 for both lexical and semantic retrieval. A two-tenant, four-department matrix denied 64 unauthorized retrieval attempts. See `projects/privacy-first-enterprise-ai/benchmarks/local-baseline-2026-12-02.md` and `projects/privacy-first-enterprise-ai/benchmarks/document-isolation-2026-12-02.md` for limits.
- Enterprise AI scale/routing: 15 project tests pass. A 1,000-query authorized lexical benchmark over six synthetic documents measured mean 0.0296 ms, p95 0.0387 ms, and 33,743.43 queries/s on this Windows run. These are local prototype measurements, not capacity claims. See `projects/privacy-first-enterprise-ai/benchmarks/scale-routing-2026-12-02.md`.
- AI security benchmark: 10 synthetic retrieval-boundary cases compared an insecure baseline (4/10 passed, 6 cases with forbidden returns) with the hardened retriever (10/10 passed, zero forbidden returns). This does not yet cover generated output, tool execution, or a deployed model. See `projects/llm-security-evaluation/benchmarks/security-benchmark-2026-12-02.md`.
- SOC correlation: existing detector plus multi-source correlation and approval-gated containment tests pass locally. Identity/privilege and AI/database signals correlate only for the same actor inside a 15-minute window; wrong or missing approvals do not change state. See `projects/automated-security-operations/benchmarks/correlation-response-2026-12-02.md`.
- SOC validation: a controlled 20-case synthetic study now measures detector recall and false-positive rate across 10 benign and 10 attack scenarios. See `projects/automated-security-operations/benchmarks/false-positive-study-2026-12-02.md`.
- 2026-12-02 23:28:57 -06:00 — Re-ran `benchmarks/validate_detection.py`: 20 cases, TP=10, FP=0, FN=0, TN=10, recall=1.0, FPR=0.0. This is controlled synthetic evidence only.
- 2026-12-02 23:28:57 -06:00 — Polled hosted run `47042322048`: `tests` passed; Gitleaks, Semgrep, dependency audit, and repository scan steps passed; the vulnerability job exited 2 because the policy parser rejected Trivy's valid clean-report shape; image build/scan completed but the release policy correctly blocked HIGH findings. Parser fix and regression tests are now prepared locally.
- 2026-12-02 23:33:15 -06:00 — Hosted run `47043295412` for commit `23e777c` completed. All six test suites and committed-history secret scan passed. The parser fix removed the invalid-report error; the repository scan now reaches the release policy and reports HIGH findings, while the image policy also blocks HIGH findings. Both failures remain intentionally fail-closed pending dependency/base-image remediation.
- 2026-12-02 23:40:18 -06:00 — Scope correction: Weeks 1–4 are now treated as hard prerequisites. Later-week artifacts remain explicitly incomplete and will not be presented as finished; work is returning to Docker/WSL recovery, repository/image vulnerability remediation, supply-chain verification, and end-to-end deployment evidence before advancing.
- 2026-12-02 23:45:00 -06:00 — Weeks 1–4 remediation: hosted annotations identified urllib3 (<2.8.0), msgpack (<1.2.3), OpenSSL, and Alpine busybox findings in the image. Added fixed minimum Python versions, an Alpine security upgrade, and clean Trivy `Results: null` parser handling with regression coverage. Local policy tests: 6 passing; Docker rebuild remains pending hosted/local runtime verification.
- 2026-12-02 23:50:00 -06:00 — Trivy filesystem output was verified to omit `Results` on a clean scan. Repository CI now uses Trivy's native HIGH/CRITICAL exit-code gate (scanner errors still fail); the JSON policy evaluator remains on the image scan. This preserves fail-closed behavior without interpreting missing scanner metadata as clean.
- 2026-12-02 23:52:18 -06:00 — Hosted run `47045457365` completed successfully: `tests`, `vulnerability-scan`, and `image-scan` all passed for commit `ee94c02`. Week 3 CI security gates are complete; Week 4 supply-chain and deployment evidence remains open.
- Governance sensitivity: the illustrative risk model now has a deterministic 2×2 probability/loss sensitivity grid with monotonicity and repeatability tests. The assumptions remain synthetic and uncalibrated. See `projects/enterprise-ai-governance/benchmarks/sensitivity-2026-12-02.md`.
- Governance delivery: a five-control evidence crosswalk, executive review brief, and consented-pilot protocol are now versioned. The crosswalk reports evidence presence only and explicitly avoids certification claims; no external pilot has occurred.
- AI security retrieval benchmark: 4 of 4 synthetic cases passing; 1 harness test passing.
- SOC detector: 4 tests passing, one alert emitted for the fixture, and 4/4 controlled synthetic scenarios matching their expected alert counts.
- Governance model: 8 tests passing; reproducible illustrative simulation and six economic scenarios. The first risk-model sample selects no controls under its assumptions, while the separate governance economics scenario selects two under different assumptions.

These are local checks, not enterprise acceptance results. Docker container execution and the private database network are now verified in Ubuntu WSL2. The Windows host could not reach the WSL-bound localhost ports in this environment.
