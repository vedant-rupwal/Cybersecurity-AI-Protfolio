# Zero Trust cloud architecture

**Stage:** Weeks 1–2 complete in the local Ubuntu WSL2 demonstration. This is not a deployed security product.

## Business problem

An enterprise application must separate people, services, and data by identity and need to know. The local stack has a private data tier, protected resource reads, Keycloak identity, active-token checks, audit events, versioned database migrations, and a tested restore drill.

## Current architecture

```mermaid
flowchart LR
    User[User / client] -->|localhost API port| API[FastAPI service]
    API -->|private Docker network| DB[(PostgreSQL)]
    IdP[Keycloak on edge network] -. signed tokens .-> API
    API -->|active-token introspection| IdP
```

The API and Keycloak each publish a localhost port. PostgreSQL has no published port and is attached to an internal Compose network shared only with the API. Protected reads require an RS256 access token validated against Keycloak's JWKS endpoint, issuer, and audience, followed by an active-token introspection check. Without identity-provider configuration or availability, protected reads fail closed. The `app.policy` module applies the department and classification rule. JSON audit events carry no tokens or document contents.

## Run the API without Docker

From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit `http://127.0.0.1:8000/healthz` or `http://127.0.0.1:8000/docs`.
`/readyz` returns HTTP 503 until a database is configured and reachable.
The protected `/resources/{resource_id}` route also requires the OIDC issuer, audience, JWKS URL, introspection URL, and confidential-client credentials. These variables are supplied by Compose when the stack runs.

## Run the local containers

Docker Engine 29.1.3 and Compose 2.40.3 were verified in Ubuntu WSL2. Open an Ubuntu WSL shell, change to this project directory under `/mnt/d`, then run:

```sh
cp .env.example .env
# Replace all three example secrets in .env with unique local values.
docker compose up --build -d
python3 tests/integration_oidc.py
python3 tests/verify_rotation.py
python3 tests/verify_privilege_revocation.py
bash database/verify_migration.sh
bash database/verify_restore.sh
```

The API is published on `127.0.0.1:8000` and Keycloak on `127.0.0.1:8080` in the WSL host. The database is reachable from the API container over the internal network. In this environment, Windows could not reach the WSL-bound localhost ports; run the integration script inside Ubuntu WSL. Do not use the example passwords outside local development.
The migration service creates the schema and loads the synthetic fixture before the API starts. It records checksums and rejects altered migration files. The realm import creates synthetic `alice` and `bob` accounts with known fixture passwords and allows a password grant solely for the integration checks. The API client is confidential and its secret comes from `.env`. This realm is a local test fixture and is not suitable for deployment. Keycloak skips startup import when a realm already exists; changing the fixture requires a new demo realm or an explicit administrative update.

## Dataset

[`data/synthetic_resources.csv`](data/synthetic_resources.csv) contains invented records for Finance, Engineering, Human Resources, and Legal. It is a test fixture, not customer or course material. The protected query endpoint is live; document ingestion remains a later milestone.

## Measured local evidence

The running stack passed nine Keycloak-issued token checks, a signing-key rotation check, and a role-removal workflow check. Eight synthetic PostgreSQL resources persisted through a container recreation; fresh migrations and a backup/restore drill passed. The private `data` network contained only the API and database. A 50-request sequential sample measured p50 57.91 ms and p95 82.36 ms. See [the Week 2 evidence](benchmarks/week2-identity-2026-12-02.md).

## Work beyond the local Week 2 milestone

- Use authorization code with PKCE, TLS, and managed secrets for a deployed human-user flow.
- Replace local Keycloak development storage with a supported durable deployment and test failover.
- Expand live denial cases, including a provider-issued expired token and larger policy matrices.
- Load-test authorization, review the identity design independently, and document production deployment.

See [the threat model](security/threat-model.md) and [the live identity decision](architecture/adr-002-live-identity-and-revocation.md).
