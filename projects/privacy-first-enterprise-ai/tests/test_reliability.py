import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from reliability import AuthorizedIndex, SnapshotIntegrityError


class ReliabilityTests(unittest.TestCase):
    def test_snapshot_round_trip(self):
        index = AuthorizedIndex([{"id": "d1", "tenant": "t", "department": "D", "title": "Budget", "body": "policy"}])
        self.assertEqual(AuthorizedIndex.restore(index.snapshot()).documents, index.documents)

    def test_modified_snapshot_is_rejected(self):
        index = AuthorizedIndex([{"id": "d1"}])
        snapshot = bytearray(index.snapshot())
        snapshot[-2] = ord("x")
        with self.assertRaises(SnapshotIntegrityError):
            AuthorizedIndex.restore(bytes(snapshot))


if __name__ == "__main__":
    unittest.main()
