# ADR 001: Establish trust boundaries before data endpoints

**Status:** Accepted for the Week 1 scaffold.

ADR 002 records the later identity and revocation design that implements this scaffold.

## Context

The project needs an API, a database, and department-specific synthetic resources. An API that trusts a caller-supplied role or department header would undermine the access-control demonstration.

## Decision

Start with health-only API endpoints. Place PostgreSQL on an internal container network with no host port. Add resource ingestion and query endpoints only after the API can verify identity tokens and enforce server-side policy.

## Consequences

This first increment demonstrates process startup and a network boundary, but it does not yet demonstrate Zero Trust authorization. A later decision must specify the identity provider, token validation rules, policy model, audit behavior, and revocation strategy.
