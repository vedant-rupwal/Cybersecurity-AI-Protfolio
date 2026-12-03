# Readiness baseline assessment

**Captured:** `2026-12-03T11:51:58-06:00`  
**Scope:** six repository project areas supporting the five connected AI/cybersecurity tracks  
**Data:** synthetic/local evidence only; no customer data used

## Inventory

| Project | Tracked files | Python | Markdown | Tests |
| --- | ---: | ---: | ---: | ---: |
| Automated security operations | 29 | 17 | 7 | 5 |
| Enterprise AI governance | 40 | 16 | 15 | 5 |
| LLM security evaluation | 30 | 16 | 7 | 6 |
| Privacy-first enterprise AI | 42 | 23 | 10 | 7 |
| Secure DevSecOps pipeline | 21 | 6 | 6 | 2 |
| Zero Trust cloud architecture | 31 | 13 | 6 | 6 |

Tracked manifests and deployment controls include the repository workflow, Dockerfile, Compose file, three requirements files, `.env.example`, migration/restore scripts, and the image-scan script. Ignored virtual-environment and cache files were excluded from the inventory.

## Reproducible baseline commands and results

| Command | Expected | Observed |
| --- | --- | --- |
| `Push-Location projects/<project>; python -m pytest tests -q` for all six projects | Every project exits 0 | Automated security operations 15 passed; governance 14 passed; LLM security 13 passed; privacy 25 passed plus 64 subtests; DevSecOps 7 passed; Zero Trust 23 passed |
| `python -m compileall -q projects` | Exit 0 | Exit 0 |
| Hosted workflow `47166381716` | Tests, vulnerability, and image jobs green | All three jobs passed for commit `78c1796` |
| Local deployment report | API/identity reachable; database private | API health HTTP 200, Keycloak OIDC discovery HTTP 200, PostgreSQL healthy/unpublished; see `projects/secure-devsecops-pipeline/benchmarks/local-deployment-2026-12-03.md` |

## Environment evidence

- Windows build: `10.0.26200.9974`
- WSL: `3.0.5.0`; Ubuntu distribution version 2; kernel `6.18.5.8.1-1`
- Docker Compose: `2.40.3+ds1-0ubuntu1`
- Docker Engine runs inside Ubuntu WSL2; Docker Desktop is not used.

## Baseline conclusions

The repository has a functioning local/hosted security-evidence foundation and fail-closed CI gates. It is not production-ready. The highest residual risks are trusted identity-provider endpoint binding, production HTTPS and secret/key lifecycle, identity propagation, authenticated approval/replay resistance, end-to-end AI controls, data lifecycle controls, availability/recovery objectives, and human/external authorization.

The current local deployment check is not production deployment verification. WSL services stop when the distribution exits (B-006), and the reviewer explicitly withheld production approval.

## Evidence limitations

The test and benchmark results are reproducible project evidence, not independent audit evidence. The user-supplied reviewer assessment was not independently reproduced. Applicability decisions are provisional, and no participant consent, production authorization, customer data, or production outcome exists.
