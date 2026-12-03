# Secure DevSecOps pipeline

**Stage:** Local source, secret, dependency, and image scans are exercised. The live image scan blocks release. A GitHub-hosted run, image signing, and deployment enforcement remain open.

This project turns scanner findings into a deterministic release decision. The first gate accepts Trivy-style JSON and fails a build when an unexcepted HIGH or CRITICAL vulnerability is present. It also rejects malformed or incomplete scanner output so an empty or failed scan cannot appear green.

## Run

```powershell
python src/evaluate_findings.py benchmarks/sample-scan.json
python -m unittest discover -s tests -v
```

The sample is intentionally blocked and exits with code 1. A real API image scan also produced a blocked result; see `benchmarks/image-scan-2026-12-02.md` and the accompanying JSON report.

Run `python benchmarks/integrated_deployment.py` to assemble the hosted and local deployment acceptance record. The current local verification is recorded in `benchmarks/local-deployment-2026-12-03.md`; the WSL distribution must remain running while the local services are used.

The central repository contains `.github/workflows/ci.yml`, which runs every local test suite and feeds a Trivy filesystem scan into this gate. No GitHub run has been observed yet. Actions are pinned to release commits from the maintainers: [checkout](https://github.com/actions/checkout/releases), [setup-python](https://github.com/actions/setup-python/releases), [Trivy action](https://github.com/aquasecurity/trivy-action/releases).

A local `pip-audit` run against the Zero Trust API requirements on 2026-12-02 resolved 21 packages and reported zero known vulnerabilities. The JSON evidence is in `benchmarks/dependency-audit-2026-12-02.json`. That resolution differs from the installed packages in the built image; Trivy found five HIGH Python package findings in the image. The image also has 54 HIGH operating-system findings. The release gate correctly blocks the image.

Pinned Gitleaks and Semgrep scans ran locally. Gitleaks found no leaks in five committed histories after a narrow allowlist excluded the synthetic fixture generator that constructs a random fake token; the separate fixture gate detected that token successfully. Semgrep `p/security-audit` passed after the OIDC endpoint was constrained to validated URLs. The allowlist does not cover application secrets or production configuration.

Syft generated an SPDX SBOM of the local API Python environment, and Cosign signed it. Verification accepted the original and rejected a modified copy. [The local supply-chain report](benchmarks/supply-chain-local-2026-12-02.md) distinguishes this from the pending image SBOM, image signature, provenance, and admission checks.

## Planned delivery flow

1. Scan source, secrets, dependencies, and container images.
2. Generate a versioned SBOM and retain scanner evidence.
3. Apply documented, time-limited policy exceptions.
4. Sign the approved artifact and attest to its provenance.
5. Verify signature, provenance, and policy at deployment.
6. Record build duration and scan overhead.

The deployment gate must consume artifacts produced by a real scanner and fail when a scanner exits unsuccessfully or its report is missing. Hosted provenance and SBOM attestations are recorded in the hosted evidence; production admission and production traffic remain outside this local portfolio.
Run `python benchmarks/integrated_deployment.py` to assemble the hosted and local deployment acceptance record.
