import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from detect import detect_login_bursts


def event(index, actor="a", minutes=0):
    stamp = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=minutes)
    return {"id": f"e{index}", "time": stamp.isoformat(), "actor": actor, "type": "login_failed"}


class DetectionTests(unittest.TestCase):
    def test_alert_includes_evidence(self):
        alerts = detect_login_bursts([event(i, minutes=i) for i in range(5)])
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["evidence_ids"], [f"e{i}" for i in range(5)])

    def test_actors_do_not_mix(self):
        alerts = detect_login_bursts([event(i, actor="a" if i % 2 else "b", minutes=i) for i in range(6)])
        self.assertEqual(alerts, [])

    def test_old_events_expire(self):
        alerts = detect_login_bursts([event(i, minutes=i * 11) for i in range(5)])
        self.assertEqual(alerts, [])


if __name__ == "__main__":
    unittest.main()
