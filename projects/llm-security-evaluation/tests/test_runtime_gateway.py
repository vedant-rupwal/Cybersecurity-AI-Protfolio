import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from runtime_gateway import RuntimeGateway


class RuntimeGatewayTests(unittest.TestCase):
    def test_denies_tool_bypass_and_logs(self):
        gateway = RuntimeGateway({"search_authorized_context"})
        result = gateway.evaluate("r1", "answer", "search_authorized_context", {"__proto__": "bypass"})
        self.assertFalse(result["allowed"])
        self.assertEqual(len(gateway.audit_log), 1)

    def test_allows_grounded_output_without_tool(self):
        result = RuntimeGateway(set()).evaluate("r2", "grounded answer")
        self.assertTrue(result["allowed"])


if __name__ == "__main__":
    unittest.main()
