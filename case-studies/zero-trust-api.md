# Case study: Zero Trust API

## Problem

An enterprise API must authenticate every request, enforce tenant and role boundaries, keep the database private, and remain recoverable after a restart.

## Implementation

FastAPI is fronted by Keycloak-backed token validation. PostgreSQL is attached to a private Docker `data` network with no published port. Checksummed migrations, backup/restore scripts, logout revocation, privilege changes, and signing-key rotation are versioned with the service.

## Evidence

- 23 local API tests pass.
- Nine live identity/access checks passed, including logout and privilege removal.
- Eight synthetic resources persisted through container recreation; migration reruns were safe.
- 50 protected reads measured p50 57.91 ms and p95 82.36 ms.

See the [Week 2 report](../projects/zero-trust-cloud-architecture/benchmarks/week2-identity-2026-12-02.md) and [project README](../projects/zero-trust-cloud-architecture/README.md).

## Boundary

The data is synthetic and the measurements are local. They do not establish production capacity, identity-provider availability, or a compliance certification.
