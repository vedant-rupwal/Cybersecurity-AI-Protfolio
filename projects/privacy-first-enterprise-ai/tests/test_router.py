import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from router import ModelProfile, route


PROFILES = [
    ModelProfile("local-small", 0.82, 0.05, 180),
    ModelProfile("local-large", 0.94, 0.40, 620),
]


class RouterTests(unittest.TestCase):
    def test_short_query_uses_lower_cost_profile(self):
        self.assertEqual(route("budget", PROFILES)["model"], "local-small")

    def test_complex_query_uses_quality_profile(self):
        decision = route("compare budget controls across finance engineering legal and HR with citations", PROFILES)
        self.assertEqual(decision["model"], "local-large")
        self.assertEqual(decision["reason"], "complexity_quality")

    def test_budget_filters_large_model(self):
        self.assertEqual(route("complex question with many details", PROFILES, max_cost=0.1)["model"], "local-small")

    def test_invalid_route_is_rejected(self):
        with self.assertRaises(ValueError):
            route("", PROFILES)
        with self.assertRaises(ValueError):
            route("question", PROFILES, max_cost=0.01)


if __name__ == "__main__":
    unittest.main()
