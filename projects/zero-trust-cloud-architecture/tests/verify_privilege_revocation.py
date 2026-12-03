"""Verify the operational role-removal and session-logout workflow.

The test restores Bob's synthetic role in a finally block. Keycloak does not
rewrite already issued JWT claims when a role changes; ending sessions is the
required companion action for immediate revocation in this local design.
"""

import json
import urllib.parse
import urllib.request

from integration_oidc import end_sessions, status, token_for, wait_for_services
from verify_rotation import admin_token


BASE = "http://127.0.0.1:8080/admin/realms/portfolio"


def main() -> None:
    wait_for_services()
    admin = admin_token()
    headers = {"Authorization": f"Bearer {admin}", "Content-Type": "application/json"}
    users_url = f"{BASE}/users?" + urllib.parse.urlencode({"username": "bob", "exact": "true"})
    with urllib.request.urlopen(urllib.request.Request(users_url, headers=headers), timeout=5) as response:
        users = json.load(response)
    if len(users) != 1:
        raise AssertionError("Expected exactly one synthetic Bob account")
    role_url = f"{BASE}/users/{users[0]['id']}/role-mappings/realm"
    with urllib.request.urlopen(urllib.request.Request(role_url, headers=headers), timeout=5) as response:
        roles = json.load(response)
    matching = [role for role in roles if role["name"] == "confidential_reader"]
    if len(matching) != 1:
        raise AssertionError("Bob's confidential_reader role is missing")
    role_body = json.dumps(matching).encode()

    old_token = token_for("bob", "local-demo-bob-change-me")
    if status("/resources/HR-002", old_token) != 200:
        raise AssertionError("Bob was not allowed before role removal")
    role_removed = False
    try:
        remove = urllib.request.Request(role_url, data=role_body, headers=headers, method="DELETE")
        with urllib.request.urlopen(remove, timeout=5) as response:
            if response.status != 204:
                raise AssertionError(f"Role removal returned {response.status}")
        role_removed = True
        end_sessions("bob")
        old_status = status("/resources/HR-002", old_token)
        new_token = token_for("bob", "local-demo-bob-change-me")
        new_status = status("/resources/HR-002", new_token)
        print(f"Old token after logout: {old_status}; new token after role removal: {new_status}")
        if old_status != 401 or new_status not in (401, 403):
            raise AssertionError("Privilege removal was not enforced")
    finally:
        if role_removed:
            restore = urllib.request.Request(role_url, data=role_body, headers=headers, method="POST")
            with urllib.request.urlopen(restore, timeout=5) as response:
                if response.status != 204:
                    raise AssertionError(f"Role restoration returned {response.status}")
            end_sessions("bob")
    restored_token = token_for("bob", "local-demo-bob-change-me")
    restored_status = status("/resources/HR-002", restored_token)
    print(f"Restored role: {restored_status}")
    if restored_status != 200:
        raise AssertionError("Synthetic role was not restored")
    print("Privilege-revocation workflow verification passed")


if __name__ == "__main__":
    main()
