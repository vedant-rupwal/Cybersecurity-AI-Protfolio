# Secure DevSecOps pipeline

**Stage:** Initial policy gate. Scanner installation, CI integration, image signing, and deployment enforcement remain open.

This project turns scanner findings into a deterministic release decision. The first gate accepts Trivy-style JSON and fails a build when an unexcepted HIGH or CRITICAL vulnerability is present. It also rejects malformed or incomplete scanner output so an empty or failed scan cannot appear green.

## Run

```powershell
python src/evaluate_findings.py benchmarks/sample-scan.json
python -m unittest discover -s tests -v
```

The sample is intentionally blocked and exits with code 1. This proves the policy decision in a local fixture, not that an actual image has been scanned.

## Planned delivery flow

1. Scan source, secrets, dependencies, and container images.
2. Generate a versioned SBOM and retain scanner evidence.
3. Apply documented, time-limited policy exceptions.
4. Sign the approved artifact and attest to its provenance.
5. Verify signature, provenance, and policy at deployment.
6. Record build duration and scan overhead.

The deployment gate must consume artifacts produced by a real scanner and fail when a scanner exits unsuccessfully or its report is missing. No signature or SLSA claim is made yet.
