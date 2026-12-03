# Week 2 local identity and authorization evidence — 2026-12-02

Environment: Ubuntu 26.04.1 WSL2; Docker Engine 29.1.3; Compose 2.40.3; Keycloak 26.4.7; PostgreSQL 17; API built from `python:3.13-slim`. All accounts and records are synthetic.

## Commands and observed results

Run in the project directory inside Ubuntu WSL:

```sh
docker compose up --build -d
python3 tests/integration_oidc.py
python3 tests/verify_rotation.py
python3 tests/verify_privilege_revocation.py
bash database/verify_migration.sh
bash database/verify_restore.sh
python3 benchmarks/measure_access.py
docker compose logs api
```

The project virtual environment also passed `python -m pytest -q -p no:cacheprovider tests`: **19 passed** (one Starlette `httpx` deprecation warning).

| Check | Measured local result |
| --- | --- |
| Keycloak-issued token access cases | 9/9 expected status codes, including tampered token, cross-department denial, and immediate denial of a token after session logout |
| Signing-key rotation | New token had a different `kid`; old-key and new-key tokens each returned HTTP 200 during overlap; temporary key provider removed afterward |
| Privilege-change workflow | After removing Bob's role and ending sessions, old and new tokens each returned HTTP 401; role restoration returned HTTP 200 |
| Fresh database migration | Two migrations applied; rerun skipped both; eight synthetic rows and two migration records present |
| Persistence | Database container was recreated while its named volume was preserved; eight rows remained |
| Backup and restore | Eight rows in source and restored database; ordered CSV SHA-256 matched: `e5a6d919dc6f94f3507c9040e58203f9dadd9443ffb2063d9d74b08a02697259` |
| Audit events | API logs contained JSON events for failed authentication, successful reads, and unavailable resource lookups with event IDs, UTC timestamps, and actors; no tokens or document summaries in those event records |
| Sequential read latency | 50 successful localhost requests with introspection: p50 57.91 ms, p95 82.36 ms, maximum 166.87 ms |

The latency sample is a single local run, not a throughput or service-level claim. Revoking a role alone does not change claims already in a JWT; the tested operational workflow also ends that user's sessions. The API checks the token signature and Keycloak active state on each protected request, and fails closed if identity services are unavailable. See [ADR 002](../architecture/adr-002-live-identity-and-revocation.md) for the tradeoff.

## Remaining limits

Keycloak runs in development mode over local HTTP. The realm uses synthetic users with known fixture passwords and a password grant for automated tests; the confidential client secret is generated in an ignored `.env`. This is a local verification environment, not a production identity configuration. No multi-node failover, realistic user load, live expired-token issuance test, external security review, or cloud deployment is claimed. The unit suite covers expiry, issuer, audience, algorithm, and signature validation. The Windows host could not reach WSL-bound localhost ports in this environment, so these integration commands run inside Ubuntu WSL.
