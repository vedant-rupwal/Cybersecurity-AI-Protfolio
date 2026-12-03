import json
import sys
import unittest
from pathlib import Path

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / "src"))
from compliance import evaluate_controls


class ComplianceTests(unittest.TestCase):
    def test_crosswalk_reports_present_and_missing_evidence(self):
        controls = [{"control_id": "A", "framework": "Test", "title": "Present", "evidence": ["README.md"]}, {"control_id": "B", "framework": "Test", "title": "Missing", "evidence": ["missing-file.md"]}]
        result = evaluate_controls(controls, project.parent.parent)
        self.assertEqual(result[0]["status"], "evidence_present")
        self.assertEqual(result[1]["status"], "evidence_gap")
        self.assertIn("not a compliance certification", result[0]["claim"])

    def test_portfolio_crosswalk_is_loaded(self):
        controls = json.loads((project / "benchmarks" / "control-crosswalk.json").read_text(encoding="utf-8"))
        result = evaluate_controls(controls, project.parent.parent)
        self.assertEqual(len(result), 5)
        self.assertTrue(all(item["evidence_count"] > 0 for item in result))


if __name__ == "__main__":
    unittest.main()
