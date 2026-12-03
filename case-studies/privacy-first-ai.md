# Case study: Privacy-first enterprise AI

## Problem

Departmental AI retrieval must prevent cross-tenant leakage, ground answers in authorized documents, and avoid unexpected network egress.

## Implementation

Encrypted, versioned document storage is protected by tenant, department, and role checks. An authenticated FastAPI boundary exposes citation-first `/ask` answers. A strict RS256 identity contract validates issuer, audience, expiry, and claims; a versioned key-provider contract supports rotation.

## Evidence

- 23 privacy-project tests pass.
- A 100-case labeled evaluation measured 85/100 top-1 source recall and zero unauthorized returns.
- The cached semantic model loaded with offline flags and a socket guard observed zero network attempts.
- The authenticated deployment contract returned 201 for ingestion, 200 for a grounded answer with citation `DEPLOY-1`, and rotated the adapter to key version 2.

See the [privacy project README](../projects/privacy-first-enterprise-ai/README.md) and [Week 5–6 evidence](../projects/privacy-first-enterprise-ai/benchmarks/week5-6-evidence-2026-12-03.md).

## Boundary

Production OIDC/JWKS and KMS services are represented by integration contracts, not connected services. The corpus and answer labels are synthetic.
