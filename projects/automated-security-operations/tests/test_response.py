import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from response import timing


class ResponseTimingTests(unittest.TestCase):
    def test_timing_has_explicit_phases(self):
        result = timing("2026-01-01T10:00:00+00:00", "2026-01-01T10:00:05+00:00", "2026-01-01T10:01:05+00:00", "2026-01-01T10:01:08+00:00")
        self.assertEqual(result["detection_latency_seconds"], 5.0)
        self.assertEqual(result["approval_latency_seconds"], 60.0)
        self.assertEqual(result["total_latency_seconds"], 68.0)

    def test_time_cannot_run_backward(self):
        with self.assertRaises(ValueError):
            timing("2026-01-01T10:00:00+00:00", "2026-01-01T09:59:00+00:00", "2026-01-01T10:01:00+00:00", "2026-01-01T10:02:00+00:00")


if __name__ == "__main__":
    unittest.main()
