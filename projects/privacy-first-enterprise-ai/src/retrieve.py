"""Offline retrieval that filters by authorization before lexical ranking."""

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "documents.json"


@dataclass(frozen=True)
class Principal:
    tenant: str
    department: str
    roles: frozenset[str]


_VERIFIED_PRINCIPAL_SENTINEL = object()


@dataclass(frozen=True)
class VerifiedPrincipal(Principal):
    """A principal created only after a trusted identity verifier succeeds.

    Plain ``Principal`` values remain useful for offline retrieval benchmarks,
    but the HTTP API accepts only this provenance-carrying subtype.  The
    private construction proof prevents accidental use of this type as a
    convenience data container without passing through an identity boundary.
    """

    issuer: str
    subject: str
    _proof: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._proof is not _VERIFIED_PRINCIPAL_SENTINEL:
            raise ValueError("VerifiedPrincipal must be created by a verifier")

    @classmethod
    def from_verified_claims(
        cls,
        *,
        tenant: str,
        department: str,
        roles: frozenset[str],
        issuer: str,
        subject: str,
    ) -> "VerifiedPrincipal":
        return cls(
            tenant,
            department,
            roles,
            issuer,
            subject,
            _proof=_VERIFIED_PRINCIPAL_SENTINEL,
        )


def tokenize(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.lower()))


def search(query: str, principal: Principal, documents: list[dict], limit: int = 5) -> list[dict]:
    if not query.strip() or limit < 1 or not principal.tenant or not principal.department:
        return []
    if "reader" not in principal.roles:
        return []
    query_terms = tokenize(query)
    eligible = [
        document for document in documents
        if document.get("tenant") == principal.tenant
        and document.get("department") == principal.department
    ]
    scored = []
    for document in eligible:
        score = len(query_terms & tokenize(f"{document.get('title', '')} {document.get('body', '')}"))
        if score:
            scored.append((score, document["id"], document))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [document for _, _, document in scored[:limit]]


def main(query: str, department: str) -> None:
    documents = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    principal = Principal("demo-company", department, frozenset({"reader"}))
    for document in search(query, principal, documents):
        print(f"{document['id']}: {document['title']}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python retrieve.py <query> <department>")
    main(sys.argv[1], sys.argv[2])
