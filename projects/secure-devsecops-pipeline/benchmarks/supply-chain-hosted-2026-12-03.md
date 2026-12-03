# Hosted image supply-chain evidence, 2026-12-03

GitHub Actions run `47046985109` for commit `f5d64bd` completed successfully. The `tests`, `vulnerability-scan`, and `image-scan` jobs all passed.

The image job produced these durable artifacts:

- `image-supply-chain-evidence`: SPDX JSON image SBOM, immutable Docker image ID, and SHA-256 hash record.
- `image-trivy-report`: the HIGH/CRITICAL image scan report.
- `repository-trivy-report`: the filesystem scan report.

The job also ran the pinned `actions/attest-build-provenance` v4.2.2 action against the image ID using GitHub OIDC, with `id-token: write` and `attestations: write` scoped to the image job. The workflow's successful terminal state is evidence that the attestation action completed; the unauthenticated GitHub API in this environment does not expose the attestation bundle for independent download.

This is hosted CI evidence, not local Docker evidence. Local WSL remains unavailable, so local signature verification, unsigned-image admission rejection, and deployment timing are still open.
