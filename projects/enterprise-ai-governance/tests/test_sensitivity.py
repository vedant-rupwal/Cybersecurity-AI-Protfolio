import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sensitivity import sensitivity


class SensitivityTests(unittest.TestCase):
    def test_grid_is_reproducible_and_loss_rises_with_probability(self):
        rows = sensitivity([0.05, 0.20], [100_000, 500_000])
        self.assertEqual(len(rows), 4)
        low = next(row for row in rows if row["incident_probability"] == 0.05 and row["incident_loss"] == 100_000)
        high = next(row for row in rows if row["incident_probability"] == 0.20 and row["incident_loss"] == 500_000)
        self.assertLess(low["expected_loss"], high["expected_loss"])
        self.assertEqual(sensitivity([0.05], [100_000]), sensitivity([0.05], [100_000]))

    def test_invalid_empty_grid_is_rejected(self):
        with self.assertRaises(ValueError):
            sensitivity([], [100_000])
        with self.assertRaises(ValueError):
            sensitivity([0.1], [])


if __name__ == "__main__":
    unittest.main()
