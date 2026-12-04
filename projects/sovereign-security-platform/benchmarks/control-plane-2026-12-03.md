# Sovereign control-plane implementation evidence

**Recorded:** 2026-12-03 18:00:19 -06:00
**Repository:** `Cybersecurity-AI-Protfolio`  
**Environment:** Windows 10 Education 25H2, build 26200; Python 3.13.7; Docker Engine 29.1.3; Docker Compose 2.40.3 when Ubuntu WSL2 was running.

**Implementation commits:** `3c80ca5` (platform slice), `32eafcc` (platform
image CI coverage), `c5642fd` (persistent-volume smoke-test fix), `23a30b4`
(OIDC/local-inference boundaries), `66d52b6` (encrypted state and audit
chaining), `660a12b` (deterministic tamper tests), `448b24b` (local monitoring
connector and readiness gate), `102346f` (verified CI action commit pins), and
`13286b1` (optional PostgreSQL persistence adapter).
The current increment adds connector contracts, collector freshness status,
sensitive-output screening and optional PostgreSQL persistence,
sandbox planning, the threat model, customer-key
envelope encryption, tamper-evident audit chaining, a bounded local plain/gzip
line connector, and an explicit readiness gate.

## Scope

This increment extends the first local appliance slice with capability-scoped
jobs, tenant checks, persisted SQLite state, approval-gated remediation, signed
telemetry envelopes, OIDC/local-model boundaries, read-only connector
contracts, a bounded local plain/gzip line connector, no-network OCI sandbox
planning, exact-host egress controls, signed update verification, a threat
model, customer-key envelope encryption, and a hardened container definition.

## Files added or changed

- `app/models.py`: bounded domain objects, digests, input validation.
- `app/policy.py`: capability and role authorization rules.
- `app/control_plane.py`: jobs, approvals, replay protection, audit, SQLite persistence, safe dry-run execution, readiness properties, and tenant-scoped source freshness.
- `app/control_plane.py`: optional PostgreSQL connection path with portable upserts and deterministic audit ordering for multi-worker deployments.
- `app/auth.py`: local bootstrap token verification; production OIDC remains required.
- `app/telemetry.py`: Ed25519-signed, monotonic, digest-only telemetry envelopes.
- `app/inference.py`: pinned local-model gateway with bounded context and fail-closed backend selection.
- `app/inference.py`: rejects credential-shaped model output before returning an inference result.
- `app/oidc.py`: trusted-provider URL validation, RS256/JWKS verification, and active-token introspection.
- `app/connectors.py`: read-only connector specs, batch/cursor limits, and signed telemetry handoff.
- `app/connectors.py`: local line connector restricted to an explicit root; gzip/plain records become digest-only signed envelopes.
- `app/sandbox.py`: bounded OCI tool plans with no network, read-only filesystem, and resource limits.
- `app/crypto.py`: AES-256-GCM envelope encryption with tenant-scoped HKDF keys and a KMS/HSM provider boundary.
- `app/control_plane.py`: tamper-evident audit hash chain verification on state load.
- `security/threat-model.md`: trust boundaries, threats, controls, and admission rules.
- `app/egress.py`: exact-host/port deny-by-default policy.
- `app/updates.py`: Ed25519 update signature, digest, size, and validity-window verification.
- `app/main.py`: authenticated FastAPI control-plane and collection endpoints, `/readyz` deployment checks, and `/v1/sources/status`.
- `requirements-postgres.txt`, `Dockerfile`, `compose.yaml`: optional psycopg adapter build and configurable PostgreSQL state URI.
- `.github/workflows/ci.yml`: verified immutable Trivy and upload-artifact commit pins after hosted action-resolution failures.
- `Dockerfile`, `compose.yaml`, `requirements.txt`, `README.md`: local appliance packaging and operating boundary.
- `tests/test_control_plane.py`: 16 control-plane, security-boundary, persistence, telemetry, inference, update, connector, sandbox, encryption, audit-chain, freshness, and API tests.
- `.github/workflows/ci.yml` and root `README.md`: CI and portfolio integration.

## Commands and actual results

| Timestamp (local) | Command | Expected | Observed |
| --- | --- | --- | --- |
| 17:39 | `python -m pytest -q -p no:cacheprovider tests` in `projects/sovereign-security-platform` | All platform tests pass, including local connector, deterministic tamper cases, and readiness gate | **16 passed in 3.10s** |
| 17:48 | `python -m pytest -q -p no:cacheprovider tests` in `projects/sovereign-security-platform` | All platform tests pass, including collector freshness status | **16 passed (freshness sequence/timestamp/stale=false assertions included)** |
| 17:50 | `python -m pytest -q -p no:cacheprovider tests` in `projects/sovereign-security-platform` | Model gateway rejects a credential-shaped output while preserving safe advisory output | **16 passed; `api_key=...` output was rejected with `InferenceRejected`** |
| 17:57 | `python -m pytest -vv -p no:cacheprovider tests` plus `python -c "import yaml; ..." compose.yaml` | SQLite regression and compose build-arg syntax remain valid after optional PostgreSQL path | **16 passed in 5.36s; Compose YAML parsed successfully** |
| 18:00 | Hosted workflow [#107](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions/runs/47232143577) for `13286b1` | Optional persistence changes pass all repository gates | **Tests, vulnerability-scan, and image-scan all succeeded** |
| 17:42 | Hosted workflow [#103](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions/runs/47229519671) for `102346f` | Tests, repository scan, and image scan complete | **All three jobs succeeded; image scan completed in 80 seconds** |
| 17:02 | Production-mode container with `APP_ENV=production`, a 32-byte state key, a named state volume, read-only root filesystem, and dropped capabilities | Encrypted state configuration starts and remains protected | **HTTP 200 health; HTTP 401 without bearer token** |
| 16:29 | Existing six project suite loop | Existing functionality remains green | **17 + 14 + 13 + 27 + 7 + 28 tests passed** |
| 16:26 | `wsl -d Ubuntu -- docker compose ... config` without secret | Refuse missing secret | **Failed as expected: `PLATFORM_AUTH_SECRET` required** |
| 16:26 | Compose config with ephemeral 32-byte test secret | Configuration validates | **Exit 0** |
| 16:28 | `docker build --tag sovereign-security-platform:local ...` | Build a reproducible local image | **Built image `6553af076ebe`** |
| 16:29 | `curl http://127.0.0.1:18001/healthz` against smoke container | Health endpoint returns 200 | **HTTP 200, `status=ok`, `mode=local-control-plane`** |
| 16:29 | `curl http://127.0.0.1:18001/v1/agents` without bearer token | Protected route rejects anonymous access | **HTTP 401, `Bearer token required`** |

No credentials, customer data, model prompts, or raw telemetry payloads were
used in this evidence.

## Hosted CI verification

- Run [#92](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions/runs/47219444986) for `3c80ca5` completed successfully. Its `tests` and `vulnerability-scan` jobs passed, including the sovereign platform test step.
- Run [#93](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions/runs/47219854681) for `32eafcc` passed `tests` and `vulnerability-scan`, but its `image-scan` job failed during runner setup before any workflow step executed.
- Run [#94](https://github.com/vedant-rupwal/Cybersecurity-AI-Protfolio/actions/runs/47220436389) for `c5642fd` again passed `tests` and `vulnerability-scan`; `image-scan` again failed during runner setup before any step executed. The platform image smoke test therefore has local evidence but no hosted image-scan result yet.

## Security properties demonstrated

- Destructive jobs enter `awaiting_approval`; the requester cannot approve its own job.
- Approval is bound to the exact action digest, expires, is consumed once, and cannot replay.
- Cross-tenant job and source access is rejected.
- Telemetry signatures and monotonic sequences reject tampering and replay; only a SHA-256 reference is audited.
- Unknown agent capabilities and remediation capabilities on collection sources are rejected.
- Egress defaults to deny and requires exact host, scheme, and port allowlisting.
- Missing control-plane authentication fails closed.
- `/readyz` fails closed when persistent storage, authentication, audit-chain integrity, or required production encryption is missing.
- Signed update verification rejects unknown keys, bad signatures, altered artifacts, bad sizes, and stale manifests.
- The container runs as a non-root user with dropped capabilities, `no-new-privileges`, read-only root filesystem, and an internal Docker network.

## Expected versus observed limitations

- **Expected:** the current executor is dry-run only. **Observed:** no customer-side remediation was performed.
- **Expected:** SQLite/WAL is single-node persistence. **Observed:** restart recovery passed; Postgres/HA is not implemented yet.
- **Expected:** PostgreSQL adapter is an optional code path until a customer database is available. **Observed:** portable schema/upserts and production readiness checks were added; no live PostgreSQL integration or HA failover test was performed.
- **Expected:** bootstrap HMAC tokens are not production human identity. **Observed:** the API rejects missing tokens; Keycloak/OIDC integration is still required.
- **Expected:** no model runtime is bundled. **Observed:** requests fail closed without a registered local backend.
- **Expected:** the local line connector is a bounded adapter, not a complete enterprise integration. **Observed:** a gzip fixture was read from an allowlisted root, one digest-only signed envelope was verified, and a path escape was rejected; no customer source was used.
- **Expected:** output screening is a narrow leak guard, not prompt-injection detection. **Observed:** a credential-shaped synthetic output was rejected; semantic prompt-injection evaluation and human review remain open.
- **Expected:** local derived keys are only a development adapter. **Observed:** encrypted state passed locally; customer KMS/HSM integration remains open.

## Risk and residual risk

The increment reduces approval replay, cross-tenant access, accidental credential
logging, unsigned updates, and implicit network egress. Residual risk remains
high for production use because the model runtime, connector sandbox, managed
key integration, HA, external identity integration, backup/restore, independent
review, and deployment hardening are incomplete.

## Indicative framework mapping

This is an engineering mapping, not a compliance claim:

- **NIST CSF 2.0:** PR.AA (identity and access), PR.DS (data security), DE.CM (continuous monitoring), RS.MI (incident containment), and GV.PO (policy enforcement).
- **NIST AI RMF:** GOVERN (roles and approvals), MAP (deployment boundary), MEASURE (adversarial and replay tests), and MANAGE (controlled execution and rollback path).
- **ISO/IEC 42001:2023:** evidence supports early governance, operational control, information security, and documented risk treatment work; applicability and certification decisions remain pending human review.

## Reproducibility and next gate

Run the platform tests from `projects/sovereign-security-platform` with the
command above. The next engineering gate is signed agent enrollment plus
read-only adapters, followed by a real local model runtime and sandboxed tool
execution. No external pilot or production claim is authorized by this record.

