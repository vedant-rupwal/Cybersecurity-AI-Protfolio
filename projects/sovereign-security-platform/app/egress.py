"""Explicit egress allowlist used by connectors and update clients."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit


class EgressDenied(Exception):
    """Raised when a URL is outside the customer-approved egress policy."""


def _host(value: str | None) -> str | None:
    return value.lower().rstrip(".") if value else None


@dataclass(frozen=True)
class EgressPolicy:
    """Exact-host allowlist; an empty allowlist denies every network request."""

    allowed_hosts: frozenset[str] = frozenset()
    allowed_schemes: frozenset[str] = frozenset({"https"})
    allowed_ports: frozenset[int] = frozenset({443})

    def check(self, url: str) -> None:
        if not isinstance(url, str) or len(url) > 2048:
            raise EgressDenied("URL is invalid")
        try:
            parts = urlsplit(url)
            host = _host(parts.hostname)
        except ValueError:
            host = None
            parts = None
        if (
            parts is None
            or parts.scheme.lower() not in self.allowed_schemes
            or host is None
            or host not in self.allowed_hosts
            or (parts.port or (443 if parts.scheme.lower() == "https" else None)) not in self.allowed_ports
            or parts.username is not None
            or parts.password is not None
            or parts.fragment
        ):
            raise EgressDenied("egress destination is not allowlisted")

    def allows(self, url: str) -> bool:
        try:
            self.check(url)
        except EgressDenied:
            return False
        return True

