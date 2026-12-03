import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from correlate import correlate
from playbook import contain


def event(event_id, actor, kind, offset):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return {"id": event_id, "actor": actor, "type": kind, "time": (start + timedelta(minutes=offset)).isoformat()}


class CorrelationTests(unittest.TestCase):
    def test_identity_and_privilege_signals_correlate(self):
        incidents = correlate([event("a1", "alice", "login_failed", 0), event("a2", "alice", "privilege_changed", 4)])
        self.assertEqual(len(incidents), 1)
        self.assertEqual(incidents[0]["signal_types"], ["login_failed", "privilege_changed"])

    def test_ai_and_database_signals_correlate_but_separate_actors_do_not(self):
        events = [event("b1", "bot", "ai_request", 0), event("b2", "bot", "db_access", 3), event("c1", "carol", "ai_request", 0), event("c2", "dave", "db_access", 1)]
        self.assertEqual(len(correlate(events)), 1)

    def test_out_of_window_signals_do_not_correlate(self):
        self.assertEqual(correlate([event("d1", "dan", "login_failed", 0), event("d2", "dan", "privilege_changed", 16)]), [])

    def test_containment_requires_exact_approval(self):
        incident = {"incident_id": "INC-alice-a1"}
        self.assertFalse(contain(incident)["changed"])
        self.assertFalse(contain(incident, "APPROVED:INC-other")["changed"])
        self.assertTrue(contain(incident, "APPROVED:INC-alice-a1")["changed"])


if __name__ == "__main__":
    unittest.main()
