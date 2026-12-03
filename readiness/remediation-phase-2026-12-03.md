# Priority-0 remediation evidence — 2026-12-03

Recorded: `2026-12-03 12:05:07 -06:00`  
Scope: OIDC endpoint/redirect validation, verified identity propagation at the privacy API boundary, and authenticated incident containment approvals.

Follow-up at `2026-12-03 12:09:17 -06:00`: the approval canonicalization was hardened against delimiter ambiguity, the tamper test was added, and the timing harness was rerun with the same passing summary.

## Files modified

- `projects/zero-trust-cloud-architecture/app/auth.py`
  - Requires an explicit OIDC trusted-host allowlist.
  - Requires issuer, JWKS, and introspection URLs to use one scheme and matching endpoint paths.
  - Rejects userinfo, query strings, fragments, malformed hosts, untrusted hosts, and production/staging HTTP.
  - Adds exact redirect-URI validation for a production identity-client configuration.
- `projects/zero-trust-cloud-architecture/compose.yaml`
  - Passes `APP_ENV` and `OIDC_TRUSTED_HOSTS` to the API; local Compose defaults are development-only.
- `projects/zero-trust-cloud-architecture/.env.example`
  - Documents the environment and trusted-host settings without credentials.
- `projects/zero-trust-cloud-architecture/tests/test_auth.py`
  - Adds negative coverage for missing allowlists, production HTTP, redirect wildcards/untrusted hosts, and introspection userinfo.
- `projects/privacy-first-enterprise-ai/src/retrieve.py`
  - Adds a proof-carrying `VerifiedPrincipal` factory; plain benchmark principals cannot be passed through the HTTP identity boundary.
- `projects/privacy-first-enterprise-ai/src/identity.py`
  - Emits `VerifiedPrincipal` only after JWT signature, issuer, audience, required claims, and claim-type checks succeed.
- `projects/privacy-first-enterprise-ai/src/api.py`
  - Rejects a verifier that returns an unverified/plain `Principal`.
- `projects/privacy-first-enterprise-ai/tests/test_api.py`, `tests/test_identity.py`
  - Covers forged-principal rejection and construction-proof enforcement.
- `projects/automated-security-operations/src/playbook.py`
  - Replaces reusable approval strings with authorized approver IDs, signed incident-scoped approvals, expiry, random nonces, one-time consumption, and audit records.
- `projects/automated-security-operations/tests/test_correlation.py`
  - Covers legacy-string rejection, wrong incident, expiry, and replay.
- `projects/automated-security-operations/benchmarks/response_timing.py`
  - Uses the authenticated approval seam and records its synthetic-only limits.
- `.gitignore`
  - Adds root-scoped patterns for `blockers.md`, `progress.md`, `roadmap.md`, and `.gitignore` as requested. These files are already tracked, so the patterns do not remove existing history.

## Exact commands and observed output

Environment capture:

```text
Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
2026-12-03 12:05:07 -06:00

python --version
Python 3.13.7

python -m pytest --version
pytest 9.0.2

git rev-parse --short HEAD
a2e762b

wsl --version
WSL version: 3.0.5.0
Kernel version: 6.18.5.8.1-1
WSLg version: 1.0.79
```

Focused and project regression runs:

```text
cd projects/zero-trust-cloud-architecture
python -m pytest -q tests/test_auth.py
16 passed in 1.04s
python -m pytest -q tests
28 passed in 1.61s

cd projects/privacy-first-enterprise-ai
python -m pytest -q tests
27 passed, 64 subtests passed in 1.78s

cd projects/automated-security-operations
python -m unittest discover -s tests -v
Ran 17 tests in 0.011s
OK

python benchmarks/response_timing.py
"passed": true
"count": 5
"total_mean_seconds": 51.0
"total_p50_seconds": 48.0
"total_p95_seconds": 79.0
"all_containment_decisions_changed": true
```

Expected versus observed:

| Check | Expected | Observed |
| --- | --- | --- |
| OIDC URLs | Untrusted or production-HTTP configuration is rejected | 16 auth tests passed, including all new negative cases |
| Identity boundary | Plain/forged `Principal` cannot reach API handlers | Forged-principal API test returned 401; privacy suite passed |
| Containment | Missing, expired, wrong-incident, tampered, or replayed approval cannot change state | 17 SOC tests passed; only a signed, authorized, unexpired nonce changed state |
| Timing harness | Five synthetic approvals execute and produce timing evidence | Five decisions changed; mean 51.0 s, p50 48.0 s, p95 79.0 s |

## Remaining limitations and residual risk

- The OIDC Compose profile is intentionally development-only: it still uses local HTTP, a development Keycloak realm, and fixture credentials. A production profile with managed secrets, HTTPS termination, exact redirect URIs, and an approved identity provider is not deployed. G-001 and G-002 remain open production gates.
- The verified-principal proof is enforced at the FastAPI boundary. Direct in-process calls to `DocumentStore` remain a trusted internal API for benchmarks; the store is not yet backed by a durable authorization context or external policy decision point. G-003 remains open.
- `ApprovalAuthority` is a local HMAC seam with an in-memory replay set. It is not an enterprise identity provider, durable nonce store, dual-control workflow, or production audit sink. G-005 remains open.
- Tenant KMS integration, key retirement, retention/permanent deletion, external-model testing, production egress policy, failover, RTO/RPO, human applicability sign-off, consent, and production outcomes remain open in the gap register.
- No real customer data, production traffic, certification, or risk acceptance was used or claimed.

## Framework mapping

- NIST CSF 2.0 `PR.AA`: explicit identity-provider trust boundaries, verified identity provenance, and authenticated responder authority.
- NIST CSF 2.0 `PR.DS`: reduced token/credential redirection risk and explicit authorization context at the API boundary.
- NIST AI RMF `MANAGE`: incident approval, replay/expiry controls, and auditable synthetic decision records.
- NIST AI RMF `MEASURE`: negative security tests and reproducible synthetic timing evidence.
- ISO/IEC 42001 readiness: technical evidence contributes to access control and incident-management controls, but does not establish organizational conformity or certification.

## Reproducible evidence links

- [OIDC auth tests](../projects/zero-trust-cloud-architecture/tests/test_auth.py)
- [OIDC implementation](../projects/zero-trust-cloud-architecture/app/auth.py)
- [Verified identity implementation](../projects/privacy-first-enterprise-ai/src/identity.py)
- [API identity boundary](../projects/privacy-first-enterprise-ai/src/api.py)
- [Approval implementation](../projects/automated-security-operations/src/playbook.py)
- [Approval timing evidence](../projects/automated-security-operations/benchmarks/response-timing-2026-12-03.md)
- [Open gap register](gap-register.json)
