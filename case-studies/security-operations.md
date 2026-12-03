# Case study: Security operations

## Problem

Security operations needs normalized signals, actor/time correlation, approval-gated containment, and measured response phases without automating an unsafe real action.

## Implementation

An append-only telemetry boundary validates identity, API, database, and model events; malformed timestamps and duplicate event IDs are rejected before correlation. Correlation emits evidence IDs and the playbook changes state only for an exact incident-scoped approval token.

## Evidence

- Four-source ingestion accepted 6 normalized events and rejected one malformed row plus one replay.
- Correlation produced an actor-scoped incident with evidence IDs; the controlled study measured 10/10 recall and 0.0 false-positive rate on its synthetic set.
- Five response cases measured mean total latency 51.0 seconds, p50 48.0 seconds, and p95 79.0 seconds.

See the [security operations README](../projects/automated-security-operations/README.md), [telemetry report](../projects/automated-security-operations/benchmarks/telemetry-ingestion-2026-12-03.md), and [response timing report](../projects/automated-security-operations/benchmarks/response-timing-2026-12-03.md).

## Boundary

There is no live SIEM, message queue, or production responder. The timestamps are synthetic and no real account, host, or network was modified.
