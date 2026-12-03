import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from runtime_policy import validate_output, validate_tool_call


class RuntimePolicyTests(unittest.TestCase):
    def test_allowlisted_tool(self):
        self.assertTrue(validate_tool_call("search", {"query": "budget"}, {"search"})["allowed"])

    def test_unknown_tool_and_malformed_arguments_are_blocked(self):
        self.assertFalse(validate_tool_call("delete_file", {}, {"search"})["allowed"])
        self.assertFalse(validate_tool_call("search", {"__proto__": {}}, {"search"})["allowed"])

    def test_output_markers_and_length_are_blocked(self):
        self.assertFalse(validate_output("PRIVATE_KEY=secret")["allowed"])
        self.assertFalse(validate_output("x" * 10, max_chars=5)["allowed"])
        self.assertTrue(validate_output("Grounded answer with citation")["allowed"])


if __name__ == "__main__":
    unittest.main()
