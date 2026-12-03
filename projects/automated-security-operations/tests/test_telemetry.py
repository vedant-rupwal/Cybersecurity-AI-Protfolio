import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from telemetry import TelemetryIngestor


def event(event_id="i1", source="identity", time="2026-01-01T10:00:00+00:00"):
    return {"id": event_id, "time": time, "actor": "alice", "source": source, "type": "login_failed", "payload": {"ip": "192.0.2.1"}}


class TelemetryTests(unittest.TestCase):
    def test_normalizes_and_preserves_payload(self):
        collector = TelemetryIngestor()
        self.assertTrue(collector.ingest(event()))
        self.assertEqual(collector.events[0]["payload"]["ip"], "192.0.2.1")
        self.assertEqual(collector.correlation_events()[0]["type"], "login_failed")

    def test_rejects_duplicate_and_unknown_source(self):
        collector = TelemetryIngestor()
        self.assertTrue(collector.ingest(event()))
        self.assertFalse(collector.ingest(event()))
        self.assertFalse(collector.ingest(event("i2", source="unknown")))
        self.assertEqual(len(collector.events), 1)
        self.assertEqual(len(collector.rejections), 2)

    def test_rejects_naive_timestamp_and_missing_field(self):
        collector = TelemetryIngestor()
        naive = event("i2", time="2026-01-01T10:00:00")
        missing = event("i3")
        del missing["actor"]
        self.assertFalse(collector.ingest(naive))
        self.assertFalse(collector.ingest(missing))
        self.assertEqual(len(collector.rejections), 2)


if __name__ == "__main__":
    unittest.main()
