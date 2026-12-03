"""Exercise the running Compose stack with tokens issued by local Keycloak.

This uses only synthetic accounts from identity/portfolio-realm.json. It is not
part of the fast unit suite; run it after `docker compose up --build -d`.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


TOKEN_URL = "http://127.0.0.1:8080/realms/portfolio/protocol/openid-connect/token"
API_URL = "http://127.0.0.1:8000"


def local_setting(name: str) -> str:
    if os.getenv(name):
        return os.environ[name]
    local_env = Path(__file__).resolve().parents[1] / ".env"
    for line in local_env.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{name}="):
            return line.partition("=")[2]
    raise RuntimeError(f"{name} is missing from the environment and .env")


def token_for(username: str, password: str) -> str:
    body = urllib.parse.urlencode(
        {"grant_type": "password", "client_id": "zero-trust-api", "client_secret": local_setting("OIDC_CLIENT_SECRET"), "username": username, "password": password}
    ).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=body), timeout=5) as response:
        return json.load(response)["access_token"]


def status(path: str, token: str | None = None) -> int:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    request = urllib.request.Request(f"{API_URL}{path}", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def wait_for_services() -> None:
    for _ in range(30):
        try:
            if status("/readyz") == 200:
                with urllib.request.urlopen(TOKEN_URL.replace("/token", "/certs"), timeout=5):
                    return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(2)
    raise RuntimeError("API, database, or identity provider did not become ready")


def end_sessions(username: str) -> None:
    admin_body = urllib.parse.urlencode(
        {
            "grant_type": "password",
            "client_id": "admin-cli",
            "username": local_setting("KEYCLOAK_ADMIN_USER"),
            "password": local_setting("KEYCLOAK_ADMIN_PASSWORD"),
        }
    ).encode()
    admin_url = "http://127.0.0.1:8080/realms/master/protocol/openid-connect/token"
    with urllib.request.urlopen(urllib.request.Request(admin_url, data=admin_body), timeout=5) as response:
        admin_token = json.load(response)["access_token"]
    users_url = "http://127.0.0.1:8080/admin/realms/portfolio/users?" + urllib.parse.urlencode({"username": username, "exact": "true"})
    headers = {"Authorization": f"Bearer {admin_token}"}
    with urllib.request.urlopen(urllib.request.Request(users_url, headers=headers), timeout=5) as response:
        users = json.load(response)
    if len(users) != 1:
        raise AssertionError(f"Expected one synthetic user named {username}")
    logout_url = f"http://127.0.0.1:8080/admin/realms/portfolio/users/{users[0]['id']}/logout"
    with urllib.request.urlopen(urllib.request.Request(logout_url, data=b"", headers=headers, method="POST"), timeout=5) as response:
        if response.status != 204:
            raise AssertionError(f"Unexpected logout response: {response.status}")


def main() -> None:
    wait_for_services()
    alice = token_for("alice", "local-demo-alice-change-me")
    bob = token_for("bob", "local-demo-bob-change-me")
    token_parts = alice.split(".")
    token_parts[1] = ("A" if token_parts[1][0] != "A" else "B") + token_parts[1][1:]
    tampered = ".".join(token_parts)
    cases = [
        ("missing token", "/resources/FIN-001", None, 401),
        ("invalid token", "/resources/FIN-001", "invalid", 401),
        ("tampered token", "/resources/FIN-001", tampered, 401),
        ("finance internal allowed", "/resources/FIN-001", alice, 200),
        ("finance confidential denied", "/resources/FIN-002", alice, 404),
        ("cross department denied", "/resources/HR-001", alice, 404),
        ("HR confidential allowed", "/resources/HR-002", bob, 200),
        ("HR to finance denied", "/resources/FIN-001", bob, 404),
    ]
    for name, path, token, expected in cases:
        actual = status(path, token)
        print(f"{name}: {actual} (expected {expected})")
        if actual != expected:
            raise AssertionError(f"{name}: expected {expected}, got {actual}")
    end_sessions("alice")
    revoked_status = status("/resources/FIN-001", alice)
    print(f"logged-out token: {revoked_status} (expected 401)")
    if revoked_status != 401:
        raise AssertionError(f"Logged-out token remained active: {revoked_status}")
    print(f"Passed {len(cases) + 1} live identity and authorization checks")


if __name__ == "__main__":
    main()
