import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from evaluate_findings import blocked_findings


class PolicyTests(unittest.TestCase):
    def test_blocks_critical_finding(self):
        report = {"SchemaVersion": 2, "Results": [{"Vulnerabilities": [{"VulnerabilityID": "TEST-1", "Severity": "CRITICAL"}]}]}
        self.assertEqual(blocked_findings(report), ["TEST-1"])

    def test_allows_low_finding(self):
        report = {"SchemaVersion": 2, "Results": [{"Vulnerabilities": [{"VulnerabilityID": "TEST-2", "Severity": "LOW"}]}]}
        self.assertEqual(blocked_findings(report), [])

    def test_allows_clean_trivy_report(self):
        self.assertEqual(blocked_findings({"SchemaVersion": 2, "Results": []}), [])
        self.assertEqual(blocked_findings({"SchemaVersion": 2, "Results": None}), [])
        self.assertEqual(
            blocked_findings({"SchemaVersion": 2, "Results": [{"Target": "requirements.txt", "Vulnerabilities": None}]}),
            [],
        )

    def test_missing_results_is_error(self):
        with self.assertRaises(ValueError):
            blocked_findings({"SchemaVersion": 2})

    def test_incomplete_finding_is_error(self):
        with self.assertRaises(ValueError):
            blocked_findings({"SchemaVersion": 2, "Results": [{"Vulnerabilities": [{"Severity": "HIGH"}]}]})

    def test_unknown_severity_is_error(self):
        with self.assertRaises(ValueError):
            blocked_findings({"SchemaVersion": 2, "Results": [{"Vulnerabilities": [{"VulnerabilityID": "TEST-3", "Severity": "UNKNOWN"}]}]})


if __name__ == "__main__":
    unittest.main()
