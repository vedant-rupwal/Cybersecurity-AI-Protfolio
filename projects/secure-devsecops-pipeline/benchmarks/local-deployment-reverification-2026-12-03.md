# Local deployment re-verification

**Verified at:** `2026-12-03 13:46:24 -06:00`

This is a bounded re-verification of the local WSL2 demonstration stack. It is not production deployment evidence and does not authorize an external pilot.

## Environment and commands

The WSL session was kept alive temporarily with:

```powershell
wsl -d Ubuntu -- sleep 300
```

Commands executed from Windows PowerShell:

```powershell
wsl --version
wsl -l -v
wsl -d Ubuntu -- docker compose version
wsl -d Ubuntu -- docker ps -a
curl.exe -sS --max-time 8 -o $env:TEMP\api-stable.txt -w '%{http_code}' http://127.0.0.1:8000/healthz
curl.exe -sS --max-time 8 -o $env:TEMP\oidc-stable.txt -w '%{http_code}' http://127.0.0.1:8080/realms/portfolio/.well-known/openid-configuration
```

Observed versions:

- WSL `3.0.5.0`; kernel `6.18.5.8.1-1`; Windows `10.0.26200.9974`.
- Ubuntu distribution: WSL version 2, running.
- Docker Compose `2.40.3+ds1-0ubuntu1`.

## Results

| Check | Expected | Observed |
| --- | --- | --- |
| API container | Running and published on port 8000 | Running; `0.0.0.0:8000->8000/tcp` |
| PostgreSQL container | Running and healthy; host port not published | Running `(healthy)`; only container-network exposure shown |
| Keycloak container | Running and published on port 8080 | Running; `0.0.0.0:8080->8080/tcp` |
| Windows API health | HTTP 200 and `{"status":"ok"}` | HTTP 200; body `{"status":"ok"}` |
| Windows OIDC discovery | HTTP 200 and non-empty JSON | HTTP 200; 6,582 response bytes |

## Interpretation and limitations

The local demonstration path passed while the WSL session was held open. Earlier checks showed that when the distro has no active client, WSL can stop and the Windows localhost listeners disappear. That persistence limitation remains B-006. This record therefore supports local demonstration verification only; it is not evidence of a production deployment, external consent, production authorization, or production outcomes.

