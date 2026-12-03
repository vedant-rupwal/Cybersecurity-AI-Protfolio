# Sovereign Security Platform

This project is the first deployable slice of a customer-controlled,
single-tenant cybersecurity platform. It is designed for on-premises, private
cloud, and eventually air-gapped deployment. The control plane is local by
default: it does not call an external model, collector, or update service.

## What is implemented

- Capability-scoped agents and explicit tenant boundaries.
- A persisted local control-plane state store (SQLite with WAL for the single-node appliance slice).
- A queued analysis path and a separate remediation path.
- Cryptographically bounded bootstrap authentication for local service access.
- Remediation jobs that require a different approver from the requester.
- Approval digests, expiration, one-time consumption, and replay rejection.
- Structured tenant-scoped audit events that reject credential-like fields.
- Tamper-evident audit chaining that detects modified persisted evidence.
- AES-GCM encrypted persisted job state with tenant-scoped derived keys and a KMS/HSM provider boundary.
- Exact-host, exact-port egress allowlisting with deny-by-default behavior.
- Ed25519 verification of signed software, model, and threat-intelligence bundles.
- Ed25519-signed telemetry envelopes with monotonic sequence checks and digest-only storage.
- Tenant-scoped collector freshness status with last accepted sequence, last-seen timestamp, and bounded stale thresholds.
- A local inference gateway that requires a pinned model artifact and rejects missing backends.
- A deterministic credential-shaped output filter before model results leave the inference boundary.
- A read-only connector registry with declared source types, batch limits, cursor bounds, and egress policy checks.
- A local plain/gzip line connector that reads within an explicit path boundary, hashes records, signs metadata, and never stores the source line.
- A tool catalog that emits no-network OCI sandbox plans with read-only filesystems, dropped capabilities, and resource limits.
- Safe dry-run execution; no customer-side remediation connector is enabled yet.

The current execution path is deliberately conservative: an agent can analyze
or propose a remediation, but an external action is never executed unless a
future connector is explicitly registered behind the same capability and
approval checks.

## Local run

From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PLATFORM_AUTH_SECRET = "replace-with-at-least-32-random-bytes"
$env:PLATFORM_STATE_KEY_B64 = "base64-encoded-32-byte-customer-key"
$env:PLATFORM_STATE_DB = "state/control-plane.sqlite3"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

`GET /healthz` is unauthenticated and only reports process health. `GET
/readyz` is the deployment gate: it returns HTTP 503 until durable storage,
authentication, audit-chain integrity, and (in staging/production) customer-key
encryption plus a PostgreSQL backend are configured. All control-plane routes fail closed unless
authentication is configured. The default
bootstrap HMAC token helper is for this local slice only. Set
`PLATFORM_AUTH_MODE=oidc` and configure the trusted issuer, JWKS, audience,
introspection endpoint, client credentials, and tenant claim for a deployed
customer; production/staging mode requires HTTPS endpoints and
`PLATFORM_STATE_KEY_B64`. The development fixture may omit the state key, but
staging and production fail closed without one. Set `PLATFORM_STATE_DB` to a
customer-owned `postgresql://...` URI and install `requirements-postgres.txt`
for the multi-worker persistence adapter. Production should replace the local
derived-key adapter with a customer KMS/HSM implementation.

Run tests with:

```powershell
python -m pytest -q tests
```

## Hardened local container

`compose.yaml` builds a non-root container on an internal Docker network, drops
Linux capabilities, enables `no-new-privileges`, keeps state in a named volume,
and publishes only the control-plane port. The compose file requires a secret
through the environment and does not contain credentials.

## Architecture boundary

```text
customer sources
  -> local collectors/connectors
  -> capability-scoped control-plane jobs
  -> policy + approval + audit
  -> local model/analysis agent
  -> customer-owned encrypted state
```

Future collectors must be outbound-only from the customer environment, use
tenant-bound service identities, and send bounded references/digests to the
control plane. Customer source code, credentials, prompts, model context, and
findings must not cross the deployment boundary.

### Monitoring a customer environment

An appliance operator provisions a source identity, points a read-only
connector at a customer-owned export or log spool, and grants the connector a
tenant-scoped `telemetry.read` capability. The local connector reads a bounded
batch, computes a SHA-256 digest for each record, signs the envelope with a
customer-held Ed25519 key, and submits only the envelope to the local control
plane. Sequence numbers prevent replay, the source path is restricted to an
explicit allowlisted root, and the raw line remains in the customer's source
system. `GET /v1/sources/status` reports last accepted sequence and bounded
staleness per tenant so a silent collector is visible. Production adapters
should replace the fixture line connector with native endpoint, cloud, EDR,
identity, DNS, network, and code integrations using the same contract.

See the [threat model](security/threat-model.md) for the trust boundaries,
admission rules, current controls, and residual risks.

## Differentiation strategy

The design uses leading self-hosted and security-operations products as a
baseline, but targets a different constraint set:

- Wazuh's agent/server/indexer/dashboard model is a strong collection and
  detection baseline. This platform adds a portable policy-and-approval kernel
  for AI agents rather than coupling agent execution to one manager.
- Elastic Security demonstrates AI-assisted investigation, custom agents, and
  workflows. This platform treats local inference and zero egress as the
  default, with signed model bundles for offline sites.
- Cortex XSOAR demonstrates integration playbooks and work plans. This
  platform binds every potentially destructive action to a capability,
  tenant, exact action digest, expiry, independent approver, and one-time
  authorization.
- Microsoft Security Copilot demonstrates tenant-scoped AI security workflows.
  This platform is designed for the customer to own the tenant boundary,
  storage, inference runtime, update trust roots, and evidence archive.

The differentiator is therefore not “another chatbot.” It is an evidence-first
agent operating system for security work: portable connectors, deterministic
policy, cryptographic approvals, local models, and reproducible evidence that
can work in connected, restricted, or air-gapped environments.

The comparison baseline was checked against the vendors' current documentation:

- Wazuh architecture: <https://documentation.wazuh.com/current/getting-started/architecture.html>
- Elastic Security AI and Agent Builder: <https://www.elastic.co/docs/solutions/security/ai>
- Cortex XSOAR playbooks and work plans: <https://docs.paloaltonetworks.com/iot/integration/get-started-with-iot-security-integrations/check-xsoar-integration-activity>
- Microsoft Security Copilot tenant boundary: <https://learn.microsoft.com/en-us/copilot/security/responsible-ai-overview-security-copilot>

## Build roadmap

1. **Control-plane kernel (current):** jobs, capabilities, approvals, audit,
   persistence, egress, signed update verification, connector contracts, and
   sandbox planning.
2. **Read-only collection:** signed agent enrollment plus production adapters for
   identity, endpoint, cloud, code, DNS, network, and vulnerability sources.
3. **Local inference:** model registry, prompt/context policy, inference audit,
   model evaluation, and offline model updates.
4. **Sandboxed execution:** isolated tools, typed inputs/outputs, dry-run,
   rollback, and connector-specific stop conditions.
5. **Resilience and operations:** Postgres/HA deployment validation,
   backup/restore, key management, retention/deletion, metrics, tracing, and
   air-gapped installer.
6. **Authorized pilot:** independent review, customer-specific consent,
   production deployment verification, and measured outcomes.

This project is not production-ready or compliance-certified. The repository's
fictional demo remains synthetic and must not be represented as a real customer
deployment.
