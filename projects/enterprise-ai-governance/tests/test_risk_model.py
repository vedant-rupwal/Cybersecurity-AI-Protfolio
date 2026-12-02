import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from risk_model import Control, select_controls, simulate_annual_loss


class RiskModelTests(unittest.TestCase):
    def test_simulation_is_reproducible(self):
        self.assertEqual(simulate_annual_loss(0.5, 1, 2, 3, 100, seed=4), simulate_annual_loss(0.5, 1, 2, 3, 100, seed=4))

    def test_zero_probability_has_zero_loss(self):
        self.assertEqual(simulate_annual_loss(0, 1, 2, 3, 10), [0.0] * 10)

    def test_respects_budget(self):
        controls = [Control("a", 100, 0.5), Control("b", 100, 0.5)]
        result = select_controls(controls, 100, 0.5, 1000)
        self.assertLessEqual(result["annual_cost"], 100)
        self.assertEqual(len(result["controls"]), 1)

    def test_rejects_invalid_reduction(self):
        with self.assertRaises(ValueError):
            select_controls([Control("bad", 10, 1.2)], 100, 0.1, 1000)


if __name__ == "__main__":
    unittest.main()
