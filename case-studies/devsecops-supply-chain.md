# Case study: DevSecOps supply chain

## Problem

Security checks must fail closed on secrets, source findings, vulnerable dependencies, and unsafe images while producing evidence that the released artifact is the one that was scanned.

## Implementation

GitHub Actions runs pinned Gitleaks, Semgrep, pip-audit, and Trivy gates. The image job emits an SPDX SBOM, image ID, digest, deployment smoke result, and keyless provenance/SBOM attestations. A modified SBOM or image-ID copy is rejected by verification.

## Evidence

- Hosted run `47052828401` passed tests, vulnerability scan, and image scan for commit `5276250`.
- Hosted run `47049998035` verified SBOM and image-ID attestations, rejected a modified image-ID copy, and passed in-container `/healthz` startup verification.
- The historical Debian scan with 59 HIGH findings remains preserved as fail-closed audit evidence.

See the [pipeline README](../projects/secure-devsecops-pipeline/README.md), [hosted evidence](../projects/secure-devsecops-pipeline/benchmarks/supply-chain-hosted-2026-12-03.md), and [workflow](../.github/workflows/ci.yml).

## Boundary

Hosted evidence is for this repository and image configuration. Local WSL deployment verification is now recorded in [the local deployment report](../projects/secure-devsecops-pipeline/benchmarks/local-deployment-2026-12-03.md). Neither hosted nor local evidence establishes production deployment or production outcomes.
