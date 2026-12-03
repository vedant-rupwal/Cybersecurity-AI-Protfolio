"""Rotate a temporary Keycloak signing key and verify API acceptance.

Run from Ubuntu WSL while the local Compose stack is up. The temporary key
provider is removed when the check finishes.
"""

import base64
import json
import time
import urllib.parse
import urllib.request
import uuid

from integration_oidc import local_setting, status, token_for, wait_for_services


BASE = "http://127.0.0.1:8080"


def admin_token() -> str:
    form = urllib.parse.urlencode(
        {
            "grant_type": "password",
            "client_id": "admin-cli",
            "username": local_setting("KEYCLOAK_ADMIN_USER"),
            "password": local_setting("KEYCLOAK_ADMIN_PASSWORD"),
        }
    ).encode()
    request = urllib.request.Request(f"{BASE}/realms/master/protocol/openid-connect/token", data=form)
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)["access_token"]


def jwt_kid(token: str) -> str:
    header = token.partition(".")[0]
    return json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))["kid"]


def main() -> None:
    wait_for_services()
    admin = admin_token()
    headers = {"Authorization": f"Bearer {admin}", "Content-Type": "application/json"}
    realm_url = f"{BASE}/admin/realms/portfolio"
    with urllib.request.urlopen(urllib.request.Request(realm_url, headers=headers), timeout=5) as response:
        realm_id = json.load(response)["id"]

    old_token = token_for("bob", "local-demo-bob-change-me")
    old_kid = jwt_kid(old_token)
    if status("/resources/HR-002", old_token) != 200:
        raise AssertionError("Existing signing key was not accepted before rotation")

    component = {
        "name": f"rotation-test-{uuid.uuid4().hex[:8]}",
        "providerId": "rsa-generated",
        "providerType": "org.keycloak.keys.KeyProvider",
        "parentId": realm_id,
        "config": {
            "priority": ["1000"],
            "enabled": ["true"],
            "active": ["true"],
            "keySize": ["2048"],
            "algorithm": ["RS256"],
        },
    }
    components_url = f"{BASE}/admin/realms/portfolio/components"
    request = urllib.request.Request(components_url, data=json.dumps(component).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=10) as response:
        if response.status != 201:
            raise AssertionError(f"Unexpected key-provider response: {response.status}")
        location = response.headers.get("Location", "")
    component_path = urllib.parse.urlparse(location).path
    if not component_path.startswith("/admin/realms/portfolio/components/"):
        raise AssertionError("Key provider was created without a valid component location")

    try:
        new_token = None
        for _ in range(10):
            candidate = token_for("bob", "local-demo-bob-change-me")
            if jwt_kid(candidate) != old_kid:
                new_token = candidate
                break
            time.sleep(1)
        if new_token is None:
            raise AssertionError("Keycloak did not issue a token with a new signing key")
        old_status = status("/resources/HR-002", old_token)
        new_status = status("/resources/HR-002", new_token)
        print(f"Old-key token: {old_status}; new-key token: {new_status}; key IDs differ: {jwt_kid(new_token) != old_kid}")
        if old_status != 200 or new_status != 200:
            raise AssertionError("API did not accept both signing keys during rotation")
    finally:
        delete = urllib.request.Request(f"{BASE}{component_path}", headers=headers, method="DELETE")
        with urllib.request.urlopen(delete, timeout=10) as response:
            if response.status != 204:
                raise AssertionError(f"Temporary key-provider cleanup failed: {response.status}")
    print("Signing-key rotation verification passed")


if __name__ == "__main__":
    main()
