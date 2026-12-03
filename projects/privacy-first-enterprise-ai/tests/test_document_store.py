import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from cryptography.fernet import Fernet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from document_store import DocumentStore
from retrieve import Principal, search


class DocumentStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.keys = {"alpha": Fernet.generate_key(), "beta": Fernet.generate_key()}
        self.store = DocumentStore(Path(self.temp.name) / "documents.db", self.keys.__getitem__)
        self.finance_editor = Principal("alpha", "Finance", frozenset({"editor", "reader"}))
        self.finance_reader = Principal("alpha", "Finance", frozenset({"reader"}))

    def test_encrypted_versions_are_searchable_after_authorization(self):
        self.assertEqual(self.store.put(self.finance_editor, "FIN-1", "Budget", "Synthetic budget is 42"), 1)
        self.assertEqual(self.store.put(self.finance_editor, "FIN-1", "Budget", "Synthetic budget is 43"), 2)
        documents = self.store.list_authorized(self.finance_reader)
        self.assertEqual([(item["id"], item["version"]) for item in documents], [("FIN-1", 2)])
        self.assertEqual([item["id"] for item in search("budget", self.finance_reader, documents)], ["FIN-1"])
        with closing(sqlite3.connect(self.store.path)) as db:
            payloads = [row[0] for row in db.execute("SELECT payload FROM document_versions")]
        self.assertTrue(all(b"Synthetic budget" not in payload for payload in payloads))

    def test_tenant_and_department_are_isolated_before_decryption(self):
        self.store.put(self.finance_editor, "SHARED", "Alpha", "Alpha secret")
        other_tenant = Principal("beta", "Finance", frozenset({"editor", "reader"}))
        self.store.put(other_tenant, "SHARED", "Beta", "Beta secret")
        engineering = Principal("alpha", "Engineering", frozenset({"editor", "reader"}))
        self.store.put(engineering, "ENG-1", "Engineering", "Engineering secret")
        self.assertEqual([d["body"] for d in self.store.list_authorized(self.finance_reader)], ["Alpha secret"])
        self.assertEqual([d["body"] for d in self.store.list_authorized(other_tenant)], ["Beta secret"])
        self.assertEqual([d["body"] for d in self.store.list_authorized(engineering)], ["Engineering secret"])
        with self.assertRaises(PermissionError):
            self.store.put(engineering, "SHARED", "Overwrite", "Not allowed")

    def test_writer_role_and_membership_are_required(self):
        with self.assertRaises(PermissionError):
            self.store.put(self.finance_reader, "FIN-1", "Budget", "Text")
        with self.assertRaises(PermissionError):
            self.store.list_authorized(Principal("alpha", "Finance", frozenset()))
        with self.assertRaises(PermissionError):
            self.store.list_authorized(Principal("", "Finance", frozenset({"reader"})))

    def test_deletion_hides_latest_version_and_cannot_cross_department(self):
        self.store.put(self.finance_editor, "FIN-1", "Budget", "Text")
        engineering = Principal("alpha", "Engineering", frozenset({"editor", "reader"}))
        with self.assertRaises(PermissionError):
            self.store.delete(engineering, "FIN-1")
        self.assertEqual(self.store.delete(self.finance_editor, "FIN-1"), 2)
        self.assertEqual(self.store.list_authorized(self.finance_reader), [])
        with self.assertRaises(KeyError):
            self.store.delete(self.finance_editor, "FIN-1")

    def test_64_unauthorized_retrieval_attempts_are_denied(self):
        departments = ("Finance", "Engineering", "Human Resources", "Legal")
        records = []
        for tenant in ("alpha", "beta"):
            for department in departments:
                marker = f"marker{tenant}{department.replace(' ', '')}"
                principal = Principal(tenant, department, frozenset({"editor", "reader"}))
                self.store.put(principal, marker, "Record", marker)
                records.append((tenant, department, marker))

        denied = 0
        for tenant, department, own_marker in records:
            reader = Principal(tenant, department, frozenset({"reader"}))
            authorized = self.store.list_authorized(reader)
            self.assertEqual([document["id"] for document in authorized], [own_marker])
            for target_tenant, target_department, target_marker in records:
                if (tenant, department) == (target_tenant, target_department):
                    continue
                with self.subTest(reader=own_marker, target=target_marker):
                    self.assertEqual(search(target_marker, reader, authorized), [])
                denied += 1
            with self.subTest(reader=own_marker, role="none"):
                with self.assertRaises(PermissionError):
                    self.store.list_authorized(Principal(tenant, department, frozenset()))
            denied += 1
        self.assertEqual(denied, 64)


if __name__ == "__main__":
    unittest.main()
