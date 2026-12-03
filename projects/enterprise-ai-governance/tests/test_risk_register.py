import json
import sys
import unittest
from pathlib import Path

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / "src"))
from risk_register import evaluate_risk_register


class RiskRegisterTests(unittest.TestCase):
    def test_portfolio_register_has_owned_evidence(self):
        records = json.loads((project / "benchmarks" / "risk-register.json").read_text(encoding="utf-8"))
        result = evaluate_risk_register(records, project.parent.parent)
        self.assertEqual(len(result), 5)
        self.assertTrue(all(item["status"] == "ready_for_review" for item in result))

    def test_score_must_match_probability_and_impact(self):
        bad = {"risk_id": "R", "title": "bad", "owner": "owner", "likelihood": "high", "impact": "high", "inherent_score": 1, "controls": ["c"], "evidence": ["README.md"], "treatment": "mitigate", "residual": "low", "review_due": "2027-01-01", "status": "open"}
        with self.assertRaises(ValueError):
            evaluate_risk_register([bad], project.parent.parent)


if __name__ == "__main__":
    unittest.main()
