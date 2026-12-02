import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from retrieve import Principal
from semantic import search_semantic


class FakeVectors:
    def __init__(self, values):
        self.values = values

    def __getitem__(self, item):
        if isinstance(item, slice):
            return self
        return self.values[item]

    def __matmul__(self, _other):
        return [1.0] * (len(self.values) - 1)


class FakeModel:
    def __init__(self):
        self.inputs = None

    def encode(self, values, normalize_embeddings):
        self.inputs = values
        assert normalize_embeddings is True
        return FakeVectors(values)


class SemanticSecurityTests(unittest.TestCase):
    def test_filters_before_embedding(self):
        documents = [
            {"id": "F1", "tenant": "demo", "department": "Finance", "title": "Budget", "body": "allowed"},
            {"id": "H1", "tenant": "demo", "department": "Human Resources", "title": "Secret", "body": "forbidden"},
            {"id": "O1", "tenant": "other", "department": "Finance", "title": "Private", "body": "forbidden"},
        ]
        model = FakeModel()
        result = search_semantic("budget", Principal("demo", "Finance", frozenset({"reader"})), documents, model)
        self.assertEqual([item["id"] for item in result], ["F1"])
        self.assertEqual(model.inputs, ["budget", "Budget. allowed"])

    def test_no_role_skips_model(self):
        model = FakeModel()
        result = search_semantic("budget", Principal("demo", "Finance", frozenset()), [], model)
        self.assertEqual(result, [])
        self.assertIsNone(model.inputs)


if __name__ == "__main__":
    unittest.main()
