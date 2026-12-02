import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app.auth import verify_token


@pytest.fixture(scope="module")
def keys():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private, private.public_key()


def claims(**changes):
    value = {
        "iss": "https://identity.example.test/realms/demo",
        "aud": "zero-trust-api",
        "sub": "synthetic-user",
        "iat": int(time.time()),
        "exp": int(time.time()) + 300,
        "department": "Finance",
        "realm_access": {"roles": ["reader"]},
    }
    value.update(changes)
    return value


def test_valid_signed_token_returns_principal(keys):
    private, public = keys
    token = jwt.encode(claims(), private, algorithm="RS256")
    principal = verify_token(token, public, "https://identity.example.test/realms/demo", "zero-trust-api")
    assert principal.subject == "synthetic-user"
    assert principal.department == "Finance"
    assert principal.roles == frozenset({"reader"})


@pytest.mark.parametrize("changes", [
    {"exp": int(time.time()) - 10},
    {"aud": "different-api"},
    {"iss": "https://attacker.example.test"},
])
def test_rejects_invalid_standard_claims(keys, changes):
    private, public = keys
    token = jwt.encode(claims(**changes), private, algorithm="RS256")
    with pytest.raises(HTTPException) as error:
        verify_token(token, public, "https://identity.example.test/realms/demo", "zero-trust-api")
    assert error.value.status_code == 401


def test_rejects_token_signed_by_other_key(keys):
    _, public = keys
    attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = jwt.encode(claims(), attacker, algorithm="RS256")
    with pytest.raises(HTTPException) as error:
        verify_token(token, public, "https://identity.example.test/realms/demo", "zero-trust-api")
    assert error.value.status_code == 401


def test_rejects_hmac_algorithm(keys):
    _, public = keys
    token = jwt.encode(claims(), "attacker-secret-that-is-long-enough-for-test", algorithm="HS256")
    with pytest.raises(HTTPException) as error:
        verify_token(token, public, "https://identity.example.test/realms/demo", "zero-trust-api")
    assert error.value.status_code == 401


def test_rejects_missing_department(keys):
    private, public = keys
    value = claims()
    del value["department"]
    token = jwt.encode(value, private, algorithm="RS256")
    with pytest.raises(HTTPException) as error:
        verify_token(token, public, "https://identity.example.test/realms/demo", "zero-trust-api")
    assert error.value.status_code == 401
