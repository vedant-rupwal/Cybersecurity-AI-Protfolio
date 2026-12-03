"""Customer-controlled envelope encryption for local control-plane state."""

from __future__ import annotations

import base64
import binascii
import json
import secrets
from dataclasses import dataclass
from typing import Any, Protocol

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

from app.models import canonical_json


class EncryptionError(Exception):
    """Raised when protected state cannot be encrypted or authenticated."""


class KeyProvider(Protocol):
    def key_for(self, *, tenant_id: str, key_id: str) -> bytes:
        """Return a 256-bit key from a customer KMS/HSM-backed provider."""


@dataclass(frozen=True)
class LocalDerivedKeyProvider:
    """Development adapter; production should implement KeyProvider with a KMS/HSM."""

    master_key: bytes

    def key_for(self, *, tenant_id: str, key_id: str) -> bytes:
        if len(self.master_key) < 32 or not tenant_id or not key_id:
            raise EncryptionError("invalid local key configuration")
        return HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=key_id.encode("utf-8"),
            info=("sovereign-platform/" + tenant_id).encode("utf-8"),
        ).derive(self.master_key)


class EnvelopeCipher:
    """AES-256-GCM with tenant/key identifiers bound as associated data."""

    prefix = "enc:v1"

    def __init__(self, provider: KeyProvider, *, key_id: str = "state-2026") -> None:
        if not key_id or len(key_id) > 128:
            raise ValueError("key identifier is invalid")
        self._provider = provider
        self._key_id = key_id

    def encrypt_bytes(self, *, tenant_id: str, plaintext: bytes) -> str:
        if not tenant_id or not isinstance(plaintext, bytes) or len(plaintext) > 1_000_000:
            raise EncryptionError("protected value is invalid")
        key = self._provider.key_for(tenant_id=tenant_id, key_id=self._key_id)
        if len(key) != 32:
            raise EncryptionError("key provider did not return a 256-bit key")
        nonce = secrets.token_bytes(12)
        aad = (self.prefix + ":" + self._key_id + ":" + tenant_id).encode("utf-8")
        ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad)
        return ":".join((self.prefix, self._key_id, _b64(nonce), _b64(ciphertext)))

    def decrypt_bytes(self, *, tenant_id: str, value: str) -> bytes:
        try:
            prefix, version, key_id, nonce_b64, ciphertext_b64 = value.split(":", 4)
            if prefix + ":" + version != self.prefix or key_id != self._key_id:
                raise EncryptionError("protected value key version is not accepted")
            nonce = _unb64(nonce_b64)
            ciphertext = _unb64(ciphertext_b64)
            key = self._provider.key_for(tenant_id=tenant_id, key_id=key_id)
            aad = (self.prefix + ":" + key_id + ":" + tenant_id).encode("utf-8")
            return AESGCM(key).decrypt(nonce, ciphertext, aad)
        except (ValueError, TypeError, binascii.Error, InvalidTag):
            raise EncryptionError("protected value failed authentication") from None

    def encrypt_json(self, *, tenant_id: str, value: Any) -> str:
        return self.encrypt_bytes(tenant_id=tenant_id, plaintext=canonical_json(value))

    def decrypt_json(self, *, tenant_id: str, value: str) -> Any:
        try:
            return json.loads(self.decrypt_bytes(tenant_id=tenant_id, value=value))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise EncryptionError("protected JSON is invalid") from None


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

