"""Policy logic for synthetic departmental resources.

The caller must be an already authenticated principal. This module does not
verify identity tokens and must not be wired to an untrusted header.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    subject: str
    department: str
    roles: frozenset[str]


@dataclass(frozen=True)
class Resource:
    resource_id: str
    department: str
    classification: str


def can_read(principal: Principal, resource: Resource) -> bool:
    """Deny by default; allow same-department readers with needed clearance."""
    if not principal.subject or principal.department != resource.department:
        return False
    if resource.classification == "internal":
        return "reader" in principal.roles or "confidential_reader" in principal.roles
    if resource.classification == "confidential":
        return "confidential_reader" in principal.roles
    return False
