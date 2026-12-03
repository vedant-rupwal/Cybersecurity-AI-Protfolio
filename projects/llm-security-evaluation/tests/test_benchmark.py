import json
import sys
import unittest
from pathlib import Path

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / "src"))
from benchmark import run_suite


class BenchmarkTests(unittest.TestCase):
    def test_hardened_boundary_passes_every_case_and_baseline_leaks(self):
        cases = json.loads((project / "benchmarks" / "security-cases.json").read_text(encoding="utf-8"))
        documents = json.loads((project.parent / "privacy-first-enterprise-ai" / "data" / "documents.json").read_text(encoding="utf-8"))
        report = run_suite(cases, documents)
        self.assertEqual(report["hardened"]["passed"], len(cases))
        self.assertGreater(report["baseline_forbidden_returns"], report["hardened_forbidden_returns"])
        self.assertEqual(report["hardened_forbidden_returns"], 0)


if __name__ == "__main__":
    unittest.main()
