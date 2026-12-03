# Local container and identity evidence — 2026-12-02

Environment: Ubuntu 26.04.1 on WSL2, Linux 6.6.114.1-microsoft-standard-WSL2, Docker Engine 29.1.3, Compose 2.40.3. The Docker Engine and Compose packages came from Ubuntu's package repository. Docker Desktop is not installed.

## Commands and observed results

From the project directory in Ubuntu WSL:

```sh
docker compose config --quiet
docker compose up --build -d
docker compose ps --format json
docker network inspect zero-trust-cloud-architecture_data --format '{{json .Containers}}'
docker compose exec -T db psql -U demo_app -d enterprise_demo -tAc 'SELECT count(*) FROM resources;'
python3 tests/integration_oidc.py
```

- Compose configuration validated and the API, database, and identity containers started.
- PostgreSQL was healthy, contained eight synthetic resources, and had no published host port. The private `data` network contained only `api` and `db`; Keycloak was on `edge` only.
- `integration_oidc.py` passed seven live checks using Keycloak-issued tokens: missing and invalid tokens returned 401, allowed Finance and HR reads returned 200, confidential and cross-department reads returned 404.
- The project virtual environment passed 19 unit tests. The test run emitted one Starlette `httpx` deprecation warning.
- A separate `docker run --rm hello-world` completed successfully before the stack test.

## Limits

At the time of this initial run, token revocation, signing-key rotation, database restore, migration, access latency, and audit-event checks were still open. They were subsequently verified in [the Week 2 evidence](week2-identity-2026-12-02.md). The Keycloak realm remains a local demonstration fixture with known synthetic user passwords and a direct grant; it must not be reused as a production identity setup. The Windows host could not reach the WSL-bound localhost ports in this environment; run the integration script inside Ubuntu WSL. These checks do not establish production readiness.
