import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from regression_gate import check_regression


class RegressionGateTests(unittest.TestCase):
    def test_equal_baseline_passes(self):
        self.assertTrue(check_regression({"pass_rate": 1.0}, {"pass_rate": 1.0})["passed"])

    def test_regression_fails_closed(self):
        self.assertFalse(check_regression({"pass_rate": 0.9}, {"pass_rate": 1.0})["passed"])


if __name__ == "__main__":
    unittest.main()
