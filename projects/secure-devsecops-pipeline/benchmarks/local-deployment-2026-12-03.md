# Local WSL deployment verification

Verified: `2026-12-03T11:28:07-06:00`

Ubuntu WSL2 (WSL `3.0.5.0`, distribution version 2) and Docker Compose `2.40.3+ds1-0ubuntu1` were running on Windows build `10.0.26200.9974`. The Compose configuration validated successfully. API, PostgreSQL, and Keycloak containers were running; PostgreSQL was healthy and had no published host port.

Windows-host verification passed:

- `curl.exe -i http://127.0.0.1:8000/healthz` returned HTTP 200 with `{"status":"ok"}`.
- `curl.exe -i http://127.0.0.1:8080/realms/portfolio/.well-known/openid-configuration` returned HTTP 200.

This verifies the local demonstration deployment and Windows host forwarding. It does not establish production deployment, production traffic outcomes, external identity-provider availability, or a persistent service after WSL is shut down. The WSL distribution must remain running while the local Docker services are used.
