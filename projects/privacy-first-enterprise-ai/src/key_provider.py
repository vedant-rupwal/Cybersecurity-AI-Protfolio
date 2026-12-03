"""Versioned tenant-key provider boundary for managed-key integration."""

from __future__ import annotations

from cryptography.fernet import Fernet


class TenantKeyProvider:
    """Minimal versioned provider; production wiring should delegate to a KMS."""

    def __init__(self, initial: dict[str, bytes]):
        self._keys = {tenant: [(1, key)] for tenant, key in initial.items()}

    def current(self, tenant: str) -> bytes:
        try:
            return self._keys[tenant][-1][1]
        except (KeyError, IndexError) as exc:
            raise KeyError(f"unknown tenant: {tenant}") from exc

    def rotate(self, tenant: str) -> int:
        if tenant not in self._keys:
            raise KeyError(f"unknown tenant: {tenant}")
        version = self._keys[tenant][-1][0] + 1
        self._keys[tenant].append((version, Fernet.generate_key()))
        return version

    def versions(self, tenant: str) -> tuple[int, ...]:
        if tenant not in self._keys:
            raise KeyError(f"unknown tenant: {tenant}")
        return tuple(version for version, _ in self._keys[tenant])


class ManagedTenantKeyProvider:
    """Adapter contract for a KMS/secret-manager-backed tenant key service."""

    def __init__(self, fetch_current, rotate_remote):
        self._fetch_current = fetch_current
        self._rotate_remote = rotate_remote

    def current(self, tenant: str) -> bytes:
        key = self._fetch_current(tenant)
        if not isinstance(key, bytes) or not key:
            raise KeyError(f"managed key unavailable: {tenant}")
        return key

    def rotate(self, tenant: str) -> int:
        version = self._rotate_remote(tenant)
        if not isinstance(version, int) or version < 1:
            raise ValueError("managed rotation returned an invalid version")
        return version
