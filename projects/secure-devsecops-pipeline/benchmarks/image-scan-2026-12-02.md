# Local API image scan, 2026-12-02

Docker Engine 29.1.3 in Ubuntu WSL2 ran the API, PostgreSQL, and Keycloak containers. A fresh `hello-world` run also succeeded after C: free space was recovered by clearing the disposable pip cache. D: had about 192 GB free at the start of the scan; the API image export, Trivy cache, and report were kept there. Ubuntu's 8.7 GB virtual disk was subsequently moved to `D:\WSL\Ubuntu`, bringing Docker's internal storage to D: too. WSL's move operation transferred the disk but failed to update its registry path; the path was repaired after verifying the old disk was absent and the new disk existed. Ubuntu and all three containers started from the moved disk. C: then had about 10.2 GB free.

The API image `zero-trust-cloud-architecture-api:latest` was exported with `docker save` and scanned without a Docker socket mount using Trivy 0.73.0, pinned by digest in `run-image-scan.sh`. The JSON result is `image-scan-2026-12-02.json`. The temporary image export was removed after scanning.

| Result | Count |
| --- | ---: |
| Debian 13.8 HIGH findings | 54 |
| Python package HIGH findings | 5 |
| CRITICAL findings | 0 |

The Python findings concern `msgpack` (2), `setuptools` (1), and `urllib3` (2). The report identifies fixed versions for these and for one Debian package finding. Most Debian findings have no fixed version listed in this database snapshot. `python src/evaluate_findings.py benchmarks/image-scan-2026-12-02.json` exited 1 and blocked release for all 59 findings. These are scanner findings, not confirmed exploitability claims.

Trivy 0.74.0 could not execute in this local Docker store: `/usr/local/bin/trivy` appeared as a zero byte file even after re-pull. Trivy 0.73.0 executed and produced the report. The scan used a bind-mounted export and cache on D:, with no daemon socket passed to the scanner.

Next: rebuild against a refreshed base image and dependency set, rescan, and document any remaining findings before allowing release. The Dockerfile has an Alpine candidate, but its build and scan are unverified because the local WSL service stopped starting during that build. The GitHub-hosted CI run has not been observed.
