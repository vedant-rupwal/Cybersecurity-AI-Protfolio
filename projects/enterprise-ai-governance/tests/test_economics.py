import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from economics import productivity_case, risk_reduction_case, scenarios


class EconomicsTests(unittest.TestCase):
    def test_zero_trust_arithmetic(self):
        case = scenarios()["zero_trust"]
        self.assertEqual(case["gross_value"], 60000)
        self.assertEqual(case["net_value"], 40000)
        self.assertEqual(case["roi_percent"], 200)

    def test_ai_security_expected_loss(self):
        case = scenarios()["ai_security"]
        self.assertEqual(case["gross_risk_reduction"], 45000)
        self.assertEqual(case["net_value"], 15000)

    def test_governance_respects_budget(self):
        case = scenarios()["governance_optimization"]
        self.assertEqual(case["controls"], ["Identity hardening", "Monitoring"])
        self.assertLessEqual(case["annual_cost"], 20000)

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            productivity_case(100, 50, 0)
        with self.assertRaises(ValueError):
            risk_reduction_case(0.05, 0.10, 100000, 10000)


if __name__ == "__main__":
    unittest.main()
