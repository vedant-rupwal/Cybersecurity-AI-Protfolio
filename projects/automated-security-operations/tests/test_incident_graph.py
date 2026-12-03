import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from incident_graph import build_incident_graph


def event(event_id, actor, kind, offset, source):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return {"id": event_id, "actor": actor, "type": kind, "source": source, "time": (start + timedelta(minutes=offset)).isoformat()}


class IncidentGraphTests(unittest.TestCase):
    def test_graph_groups_four_sources_by_actor(self):
        incidents = build_incident_graph([
            event("i1", "alice", "login_failed", 0, "identity"),
            event("i2", "alice", "privilege_changed", 2, "identity"),
            event("i3", "alice", "ai_request", 3, "model"),
            event("i4", "alice", "db_access", 4, "database"),
            event("i5", "bob", "db_access", 4, "database"),
        ])
        self.assertEqual(len(incidents), 1)
        self.assertEqual(incidents[0]["node_ids"], ["i1", "i2", "i3", "i4"])
        self.assertEqual(incidents[0]["edge_count"], 6)

    def test_out_of_window_actor_is_not_connected(self):
        self.assertEqual(build_incident_graph([
            event("i1", "alice", "login_failed", 0, "identity"),
            event("i2", "alice", "privilege_changed", 16, "identity"),
        ]), [])


if __name__ == "__main__":
    unittest.main()
