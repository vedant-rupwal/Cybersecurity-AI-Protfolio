import sys
import time
import unittest
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from identity import JwtIdentityVerifier
from key_provider import ManagedTenantKeyProvider, TenantKeyProvider
from cryptography.fernet import Fernet
from retrieve import VerifiedPrincipal


class IdentityAndKeyTests(unittest.TestCase):
    def setUp(self):
        self.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.issuer = "https://identity.example.test/realms/demo"
        self.verifier = JwtIdentityVerifier(self.private.public_key(), self.issuer, "enterprise-ai")

    def token(self, **changes):
        claims = {
            "iss": self.issuer,
            "aud": "enterprise-ai",
            "sub": "user-1",
            "tenant": "alpha",
            "department": "Finance",
            "roles": ["reader"],
            "iat": int(time.time()),
            "exp": int(time.time()) + 300,
        }
        claims.update(changes)
        return jwt.encode(claims, self.private, algorithm="RS256")

    def test_signed_token_produces_bounded_principal(self):
        principal = self.verifier.authenticate(self.token())
        self.assertEqual((principal.tenant, principal.department), ("alpha", "Finance"))
        self.assertIsInstance(principal, VerifiedPrincipal)

    def test_verified_principal_cannot_be_constructed_without_verifier_proof(self):
        with self.assertRaises(ValueError):
            VerifiedPrincipal("alpha", "Finance", frozenset({"reader"}), self.issuer, "user-1")

    def test_wrong_key_and_missing_claim_are_rejected(self):
        attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with self.assertRaises(HTTPException):
            self.verifier.authenticate(jwt.encode({"iss": self.issuer}, attacker, algorithm="RS256"))
        with self.assertRaises(HTTPException):
            self.verifier.authenticate(self.token(tenant=""))

    def test_tenant_key_rotation_is_versioned(self):
        provider = TenantKeyProvider({"alpha": Fernet.generate_key()})
        self.assertEqual(provider.versions("alpha"), (1,))
        first = provider.current("alpha")
        self.assertEqual(provider.rotate("alpha"), 2)
        self.assertEqual(provider.versions("alpha"), (1, 2))
        self.assertNotEqual(first, provider.current("alpha"))

    def test_managed_key_adapter_rejects_invalid_provider_output(self):
        key = Fernet.generate_key()
        versions = []
        provider = ManagedTenantKeyProvider(lambda tenant: key, lambda tenant: versions.append(2) or 2)
        self.assertEqual(provider.current("alpha"), key)
        self.assertEqual(provider.rotate("alpha"), 2)
        self.assertEqual(versions, [2])
        with self.assertRaises(KeyError):
            ManagedTenantKeyProvider(lambda tenant: None, lambda tenant: 2).current("alpha")


if __name__ == "__main__":
    unittest.main()
