# Sovereign Security Platform threat model

This model covers the local appliance slice and the planned connector/agent
runtime. It is an engineering control baseline, not a certification or a
claim that the platform is safe for production deployment.

## Protected assets

- Customer source code, architecture, credentials, telemetry, findings, model
  prompts/context, model artifacts, approval records, and audit evidence.
- Connector identities, agent capabilities, update signing keys, encryption
  keys, and tenant boundaries.
- Availability and integrity of the local control plane and its evidence store.

## Trust boundaries

```text
customer systems -> signed local collector -> control plane -> local model/tool sandbox
                                      |              |
                                      +-> evidence store
                                      +-> signed update admission
```

The customer environment, collector process, control plane, model runtime,
sandbox runtime, and update media are separate trust zones. Air-gapped
deployment removes a network path; it does not make media, operators, models,
or connectors trusted automatically.

## Threats and controls

| Threat | Current control | Required next control |
| --- | --- | --- |
| Prompt injection in source code, logs, or documents | Agents receive capability-scoped jobs; model gateway requires pinned local model, bounded context references, and credential-shaped output rejection | Context taint labels, instruction/data separation, adversarial regression suite, semantic output policy |
| Malicious or compromised connector | Read-only connector contract, declared capability, tenant-bound source identity, signed telemetry, monotonic sequence; local file adapter is restricted to an explicit root and emits digests only | Signed connector packages, admission review, isolated connector worker, revocation list |
| Agent privilege escalation | Known capability registry; remediation capability is separate; tools generate no-network sandbox plans | Runtime admission, per-tool seccomp/AppArmor profile, OCI signature verification, short-lived service identity |
| Unauthorized remediation | Separate approver, exact action digest, expiry, one-time consumption, replay rejection, dry-run default | Durable approval service, rollback transaction, two-person approval policy by risk tier |
| Telemetry or evidence tampering | Ed25519 source signatures, SHA-256 payload references, structured audit events | Append-only/WORM evidence store, hash chain, independent time source |
| Model/update supply-chain compromise | Ed25519 update verification, trusted key IDs, digest/size/freshness checks | Key rotation/revocation, SBOM/provenance admission, staged rollback and offline verification ceremony |
| Data exfiltration | Deny-by-default exact-host/port egress policy; local inference boundary; digest-only collection path | Network policy enforcement outside the process, egress canary tests, proxy audit, DLP checks |
| Cross-tenant disclosure | Tenant-bound actors, agents, sources, jobs, and audit queries | Postgres row-level security, tenant isolation tests at scale, encrypted per-tenant keys |
| Denial of service | Bounded payloads, batch sizes, cursors, line sizes, timeouts, process limits in sandbox plans; `/readyz` fails closed when durable prerequisites are missing | Queue quotas, backpressure, HA workers, resource exhaustion tests |
| Insider or operator misuse | Audit events and approval separation | Immutable audit export, break-glass workflow, independent review and alerting |

## Admission rules for future implementations

An adapter, model, or tool may not be enabled for a customer deployment unless
it has:

1. A signed identity and explicit tenant/capability declaration.
2. A bounded input/output schema with credential rejection tests.
3. A defined egress, retention, deletion, and rollback policy.
4. Reproducible tests for tampering, replay, cross-tenant access, and failure.
5. SBOM/provenance evidence and an owner for residual risk.

No agent may receive unrestricted shell, network, credential, or remediation
authority. The deterministic policy layer remains authoritative over model
recommendations.

