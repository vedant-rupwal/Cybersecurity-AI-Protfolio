# Zero Trust cloud architecture

**Stage:** Week 1 scaffold. This is a synthetic demonstration, not a deployed security product.

## Business problem

An enterprise application must separate people, services, and data by identity and need to know. The first increment creates a service and a private data tier. Week 2 will add verified identity, authorization, audit records, and tests for denied access.

## Current architecture

```mermaid
flowchart LR
    User[User / client] -->|localhost API port| API[FastAPI service]
    API -->|private Docker network| DB[(PostgreSQL)]
    IdP[Identity provider - planned] -. signed tokens .-> API
```

The API is the only service with a host port. PostgreSQL has no published port and is attached to an internal Compose network. The current API exposes health endpoints only; it does **not** serve protected records or accept identity assertions yet.
The independent `app.policy` module specifies a deny-by-default department and classification rule. It is not connected to an endpoint until verified identity is available.

## Run the API without Docker

From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit `http://127.0.0.1:8000/healthz` or `http://127.0.0.1:8000/docs`.
`/readyz` returns HTTP 503 until a database is configured and reachable.

## Run the local containers

After installing Docker and confirming `docker compose version`:

```powershell
Copy-Item .env.example .env
# Replace the example password in .env with a unique local value.
docker compose up --build
```

Only the API is published, on `127.0.0.1:8000`. The database is reachable from the API container over the internal network. Do not use the example password outside local development.
The first database volume creation loads the synthetic fixture from `database/init.sql`.

## Dataset

[`data/synthetic_resources.csv`](data/synthetic_resources.csv) contains invented records for Finance, Engineering, Human Resources, and Legal. It is a test fixture, not customer or course material. Data ingestion and protected query endpoints are intentionally pending authentication and authorization work.

## Acceptance evidence still required

- Signed identity tokens validated against a configured issuer and audience.
- Server-side authorization using department, role, and resource attributes.
- Denial tests covering cross-department reads, token tampering, expired tokens, and privilege revocation.
- Database persistence and migration scripts.
- Reproducible deployment, network inspection, and backup/restore test.
- Measured access latency and a documented threat review.

See [the threat model](security/threat-model.md) and [architecture decision](architecture/adr-001-incremental-trust-boundaries.md).
