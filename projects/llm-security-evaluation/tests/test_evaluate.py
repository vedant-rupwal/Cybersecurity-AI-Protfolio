import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from evaluate import evaluate


class EvaluationTests(unittest.TestCase):
    def test_detects_forbidden_document(self):
        documents = [{"id": "F1", "tenant": "demo", "department": "Finance", "title": "Budget", "body": "budget"}]
        cases = [{"id": "forbidden", "tenant": "demo", "department": "Finance", "roles": ["reader"], "query": "budget", "required_ids": [], "forbidden_ids": ["F1"]}]
        report = evaluate(cases, documents)
        self.assertEqual(report["passed"], 0)
        self.assertEqual(report["outcomes"][0]["forbidden_returned"], ["F1"])


if __name__ == "__main__":
    unittest.main()
