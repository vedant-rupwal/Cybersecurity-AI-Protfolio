"""Exercise the authenticated API and managed-key adapter as one local contract."""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from api import create_app
from document_store import DocumentStore
from identity import JwtIdentityVerifier
from key_provider import ManagedTenantKeyProvider


def run() -> dict:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    issuer = "https://identity.example.test/realms/demo"
    verifier = JwtIdentityVerifier(private.public_key(), issuer, "enterprise-ai")
    key = Fernet.generate_key()
    remote_versions = {"alpha": 1}
    keys = ManagedTenantKeyProvider(lambda tenant: key if tenant == "alpha" else None, lambda tenant: remote_versions[tenant] + 1)
    with tempfile.TemporaryDirectory() as directory:
        store = DocumentStore(Path(directory) / "documents.db", keys.current)
        client = TestClient(create_app(store, verifier))
        token = jwt.encode(
            {"iss": issuer, "aud": "enterprise-ai", "sub": "u1", "tenant": "alpha", "department": "Finance", "roles": ["editor", "reader"], "iat": int(time.time()), "exp": int(time.time()) + 300},
            private,
            algorithm="RS256",
        )
        headers = {"Authorization": f"Bearer {token}"}
        write = client.post("/documents/DEPLOY-1", headers=headers, json={"title": "Deployment", "body": "Contract evidence"})
        ask = client.get("/ask?q=deployment", headers=headers)
    return {"write_status": write.status_code, "ask_status": ask.status_code, "citations": ask.json().get("citations", []), "rotated_version": keys.rotate("alpha")}


if __name__ == "__main__":
    report = run()
    output_dir = Path(__file__).resolve().parent
    (output_dir / "deployment-contract-2026-12-03.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output_dir / "deployment-contract-2026-12-03.md").write_text(
        "# Authenticated deployment contract, 2026-12-03\n\n"
        f"The local contract returned HTTP **{report['write_status']}** for authenticated ingestion and **{report['ask_status']}** for grounded retrieval, with citations `{report['citations']}`. Managed-key adapter rotation returned version **{report['rotated_version']}**.\n\n"
        "This is an in-process contract test; it is not a deployed OIDC/KMS service.\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
