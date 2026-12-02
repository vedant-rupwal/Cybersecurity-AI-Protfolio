import json
import sys
import unittest
from pathlib import Path

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / "src"))
from retrieve import Principal, search

documents = json.loads((project / "data" / "documents.json").read_text(encoding="utf-8"))


class RetrievalTests(unittest.TestCase):
    def test_returns_relevant_authorized_document(self):
        result = search("budget security", Principal("demo-company", "Finance", frozenset({"reader"})), documents)
        self.assertEqual([item["id"] for item in result], ["FIN-001"])

    def test_does_not_rank_cross_department_documents(self):
        result = search("maintenance", Principal("demo-company", "Finance", frozenset({"reader"})), documents)
        self.assertEqual(result, [])

    def test_does_not_rank_cross_tenant_documents(self):
        result = search("other company budget", Principal("demo-company", "Finance", frozenset({"reader"})), documents)
        self.assertNotIn("OTHER-001", [item["id"] for item in result])

    def test_denies_missing_reader_role(self):
        result = search("budget", Principal("demo-company", "Finance", frozenset()), documents)
        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
