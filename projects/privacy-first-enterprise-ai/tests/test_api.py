import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from api import create_app
from document_store import DocumentStore
from retrieve import Principal, VerifiedPrincipal


class FakeVerifier:
    def __init__(self, principals):
        self.principals = principals

    def authenticate(self, token):
        if token not in self.principals:
            raise ValueError("unknown token")
        return self.principals[token]


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = DocumentStore(Path(self.temp.name) / "documents.db", {"alpha": Fernet.generate_key()}.__getitem__)
        self.editor = VerifiedPrincipal.from_verified_claims(
            tenant="alpha", department="Finance", roles=frozenset({"editor", "reader"}),
            issuer="https://identity.example.test/realms/demo", subject="editor",
        )
        self.reader = VerifiedPrincipal.from_verified_claims(
            tenant="alpha", department="Finance", roles=frozenset({"reader"}),
            issuer="https://identity.example.test/realms/demo", subject="reader",
        )
        self.engineer = VerifiedPrincipal.from_verified_claims(
            tenant="alpha", department="Engineering", roles=frozenset({"reader"}),
            issuer="https://identity.example.test/realms/demo", subject="engineer",
        )
        self.verifier = FakeVerifier({"editor-token": self.editor, "reader-token": self.reader, "engineer-token": self.engineer})
        self.client = TestClient(create_app(self.store, self.verifier))

    def test_health_is_public_but_documents_require_bearer(self):
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        self.assertEqual(self.client.get("/documents").status_code, 401)
        self.assertEqual(self.client.get("/documents", headers={"Authorization": "Bearer no"}).status_code, 401)

    def test_api_rejects_unverified_principal_from_injected_verifier(self):
        forged = Principal("alpha", "Finance", frozenset({"reader"}))
        client = TestClient(create_app(self.store, FakeVerifier({"forged-token": forged})))
        response = client.get("/documents", headers={"Authorization": "Bearer forged-token"})
        self.assertEqual(response.status_code, 401)

    def test_authenticated_reader_sees_only_authorized_documents(self):
        self.store.put(self.editor, "FIN-1", "Budget", "Finance-only budget")
        response = self.client.get("/documents", headers={"Authorization": "Bearer reader-token"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.json()["documents"]], ["FIN-1"])
        self.assertEqual(self.client.get("/documents", headers={"Authorization": "Bearer engineer-token"}).json()["documents"], [])

    def test_editor_ingests_through_authenticated_api_and_search_returns_source(self):
        response = self.client.post(
            "/documents/FIN-2",
            headers={"Authorization": "Bearer editor-token"},
            json={"title": "Quarterly budget", "body": "Synthetic finance plan"},
        )
        self.assertEqual(response.status_code, 201)
        search_response = self.client.get("/documents/search?q=budget", headers={"Authorization": "Bearer reader-token"})
        self.assertEqual([item["id"] for item in search_response.json()["sources"]], ["FIN-2"])
        answer_response = self.client.get("/ask?q=budget", headers={"Authorization": "Bearer reader-token"})
        self.assertEqual(answer_response.status_code, 200)
        self.assertEqual(answer_response.json()["citations"], ["FIN-2"])
        self.assertNotIn("other-company", answer_response.text)

    def test_reader_cannot_ingest(self):
        response = self.client.post(
            "/documents/FIN-3",
            headers={"Authorization": "Bearer reader-token"},
            json={"title": "Budget", "body": "Not allowed"},
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
